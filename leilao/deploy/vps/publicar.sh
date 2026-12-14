#!/bin/sh
# Envia o app de leiloes para a VPS e instala. Rodar na .185, no Git Bash, a partir da raiz do repositorio:
#   VPS=root@IP-DA-VPS sh leilao/deploy/vps/publicar.sh
# Usa a mesma chave do vigia. Reinicia so o servico leiloes-app (nao toca no Caddy, no vigia nem no Cidrall).
set -eu
cd "$(dirname "$0")/../../.."
: "${VPS:?defina VPS=root@IP-DA-VPS}"
CHAVE="${CHAVE:-$HOME/.ssh/aura_vps_ed25519}"
TMP=$(mktemp -d)
mkdir -p "$TMP/leiloes-pacote"
tar -cf - --exclude=dados --exclude=tests --exclude=__pycache__ --exclude=.env --exclude='*.png' leilao | tar -xf - -C "$TMP/leiloes-pacote"
cp leilao/static/*.png "$TMP/leiloes-pacote/leilao/static/"
cp leilao/deploy/vps/instalar.sh leilao/deploy/vps/leiloes-app.service "$TMP/leiloes-pacote/"
# no Windows o git pode trazer os .sh com CRLF, que quebra o sh da VPS
sed -i 's/\r$//' "$TMP/leiloes-pacote/instalar.sh" "$TMP/leiloes-pacote/leiloes-app.service"
tar -C "$TMP" -czf "$TMP/pacote.tgz" leiloes-pacote
ssh -i "$CHAVE" -o BatchMode=yes "$VPS" "rm -rf /tmp/leiloes-pacote && tar -xzf - -C /tmp" < "$TMP/pacote.tgz"
ssh -i "$CHAVE" -o BatchMode=yes "$VPS" "sh /tmp/leiloes-pacote/instalar.sh"
rm -rf "$TMP"
