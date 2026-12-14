#!/bin/sh
# Instala/atualiza o app de leiloes na VPS a partir de /tmp/leiloes-pacote (enviado pelo publicar.sh).
# Nao mexe no Caddy nem em outros servicos. Pode rodar quantas vezes quiser.
set -eu
P=/tmp/leiloes-pacote
install -d -m 755 /opt/leiloes/app
install -d -m 700 /opt/leiloes/dados /opt/leiloes/segredos
[ -x /opt/leiloes/venv/bin/python ] || python3 -m venv /opt/leiloes/venv
/opt/leiloes/venv/bin/python -c "import pywebpush" 2>/dev/null || /opt/leiloes/venv/bin/pip install -q -r "$P/leilao/requirements.txt"
rm -rf /opt/leiloes/app/leilao.novo
cp -r "$P/leilao" /opt/leiloes/app/leilao.novo
rm -rf /opt/leiloes/app/leilao.antes
[ -d /opt/leiloes/app/leilao ] && mv /opt/leiloes/app/leilao /opt/leiloes/app/leilao.antes
mv /opt/leiloes/app/leilao.novo /opt/leiloes/app/leilao
if [ ! -f /opt/leiloes/segredos/app.env ]; then
  umask 077
  printf 'CODIGO_CONVITE=%s\nCONTATO_PUSH=mailto:contato@zillon.com.br\n' "$(head -c 9 /dev/urandom | od -An -tx1 | tr -d ' \n')" > /opt/leiloes/segredos/app.env
fi
# o Caddy roda no Docker: a rede dele (172.18.0.0/16) precisa alcançar a porta do app (sem isto, 502)
if command -v ufw >/dev/null 2>&1 && ufw status | grep -q "Status: active"; then
  ufw allow from 172.18.0.0/16 to any port 8796 proto tcp >/dev/null
fi
cp "$P/leiloes-app.service" /etc/systemd/system/leiloes-app.service
systemctl daemon-reload
systemctl enable -q leiloes-app
systemctl restart leiloes-app
for i in 1 2 3 4 5 6 7 8 9 10; do
  curl -fsS -o /dev/null http://172.18.0.1:8796/login && break
  sleep 2
done
curl -fsS -o /dev/null http://172.18.0.1:8796/login && echo "leiloes-app no ar (172.18.0.1:8796)" || { journalctl -u leiloes-app -n 30 --no-pager; exit 1; }
echo "Link de administrador (uso unico, 30 minutos):"
cd /opt/leiloes/app && DADOS_DIR=/opt/leiloes/dados /opt/leiloes/venv/bin/python -m leilao ativar "${URL_PUBLICA:-https://leiloes.zillon.com.br}" | head -1
echo "Para gerar outro depois: cd /opt/leiloes/app && DADOS_DIR=/opt/leiloes/dados /opt/leiloes/venv/bin/python -m leilao ativar https://leiloes.zillon.com.br"
