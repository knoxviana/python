# Scanner de Leilões de Imóveis (validação interna)

Painel web que junta os imóveis de leilão e venda direta, filtra pelas suas regiões e
esconde os que têm problema no edital. Só precisa de **Python 3.10+**, sem instalar mais nada.

![tela](tela-exemplo.png)

## Rodar no seu computador (Windows)

Na pasta que contém `leilao` (a raiz deste repositório):

```powershell
python -m leilao
```

O navegador abre em http://127.0.0.1:8000. Crie a sua conta (a primeira é a do administrador)
e clique em **Atualizar dados**. Para notificações push no computador: `pip install pywebpush`.
Depois disso o painel se atualiza sozinho uma vez por dia enquanto estiver aberto.

Só atualizar os dados, sem abrir o painel: `python -m leilao coletar` (ou `python -m leilao coletar SC RJ`).

## Instalar como app

Com o painel aberto no Chrome ou no Edge, clique no ícone de instalar na barra de endereço
(ou menu ⋮ → "Instalar Scanner de Leilões"). Ele vira um app com ícone próprio e janela própria.

## Alertas

- Em **Salvar**, marque **"Me avisar quando entrar imóvel novo"**. Dá para ter vários filtros
  com alerta (ex.: "Floripa até 400 mil", "Búzios casa desocupada"). Os que têm alerta aparecem com 🔔.
- Depois de cada atualização dos dados (automática, 1x por dia, ou pelo botão), os imóveis
  **novos** são comparados com cada filtro com alerta. Se algum bater: notificação do sistema
  ("Acabou de entrar um imóvel que você está buscando") e o item vai para o 🔔 no topo do app.
- Clique em **Ativar** no 🔔 para permitir as notificações.
- Na primeira coleta não há alerta (tudo seria "novo").

Com o servidor publicado na internet (ver "Publicar"), o alerta chega por **notificação push**:
no celular, mesmo com o app fechado. Rodando só no seu computador, chega enquanto o app estiver aberto.

**iPhone:** notificação só funciona com o app instalado: no Safari, Compartilhar →
"Adicionar à Tela de Início", abrir pelo ícone e tocar em 🔔 → Ativar (iOS 16.4 ou mais novo).
**Android:** Chrome → menu ⋮ → "Instalar app", depois 🔔 → Ativar.

## Contas e convites

- Cada pessoa entra com e-mail e senha e tem seus próprios filtros e alertas.
- A **primeira conta criada é a do administrador**, com o código mestre `CODIGO_CONVITE` do servidor.
  Na VPS ele fica em /opt/leiloes/segredos/app.env. Depois disso, o código mestre não abre mais contas.
- **Link de administrador de uso único** (vale 30 minutos): a publicação mostra um no final, e dá para gerar outro na VPS com
  `cd /opt/leiloes/app && DADOS_DIR=/opt/leiloes/dados /opt/leiloes/venv/bin/python -m leilao ativar https://leiloes.zillon.com.br`.
  Sem conta ainda, ele abre a criação da conta do administrador; depois, entra direto como administrador (serve se esquecer a senha).
- Para convidar alguém, o administrador toca em **Convites**, põe o nome e o WhatsApp ou e-mail e toca em
  "Gerar convite". Depois envia pelo botão "Enviar no WhatsApp" ou "Enviar por e-mail" (a mensagem já vai pronta com o link).
- Cada convite é de uma pessoa só: vale uma vez, por 14 dias, e pode ser cancelado enquanto não for usado.
- **Clientes** (mesmo botão, só o administrador): para cada cliente, pagamento (pendente, pago ou isento), "pago até",
  telefone e observação. Ao marcar "pago" sem data, o "pago até" fica em 1 mês. Pagamento com "pago até" no passado aparece
  como **vencido**, mas o acesso continua: o corte é manual, em "Bloquear acesso".
- **Bloquear acesso** tira a pessoa do app na hora (derruba as sessões abertas), impede novo login e corta os alertas.
  "Desbloquear" devolve tudo como estava. O administrador não pode ser bloqueado.
- Quando entrar o pagamento, o link de pagamento vai gerar o convite sozinho (`contas.criar_convite`).

## Publicar na VPS (igual ao vigia)

Mesmo esquema do vigia: serviço systemd no host, atrás do Caddy que já existe. Não usa Docker e não toca no vigia nem no Cidrall.

1. Na .185, no Git Bash, a partir da raiz deste repositório:
   `VPS=root@IP-DA-VPS sh leilao/deploy/vps/publicar.sh`
   - Usa a chave `~/.ssh/aura_vps_ed25519`. Para usar outra, passe `CHAVE=...`.
   - Instala em /opt/leiloes, cria o serviço `leiloes-app` em 172.18.0.1:8796 e mostra o código de convite.
2. Só na primeira vez: acrescente o bloco de `leilao/deploy/vps/Caddyfile.bloco` ao Caddyfile, troque DOMINIO pelo endereço, valide e recarregue o Caddy.
3. Abra `https://DOMINIO/login?convite=CODIGO` e crie a sua conta. A primeira conta é a de administrador.

Para atualizar, rode o passo 1 de novo. Os dados ficam em /opt/leiloes/dados e o código de convite em /opt/leiloes/segredos/app.env.
Se a nova versão não subir, a anterior fica guardada em /opt/leiloes/app/leilao.antes.

## Publicar na VPS (Docker)

Pré-requisitos: Docker com Compose e um domínio/subdomínio apontando para o IP da VPS
(HTTPS é obrigatório para instalar no celular e para as notificações).

```bash
git clone <seu repositório> && cd <repositório>/leilao      # ou git pull, se já tiver
cp deploy/env.exemplo .env && nano .env                     # CODIGO_CONVITE, CONTATO_PUSH, DOMINIO
```

**A) VPS sem proxy reverso** (portas 80 e 443 livres). O Caddy emite o certificado sozinho:
```bash
docker compose --profile caddy up -d --build
```

**B) VPS que já tem Nginx/Traefik/etc.** O app fica só em `127.0.0.1:8000`:
```bash
docker compose up -d --build
```
e aponte o seu proxy para `http://127.0.0.1:8000`, repassando `X-Forwarded-Proto: https`
(exemplo pronto em `deploy/nginx.conf.exemplo`).

Depois: abra `https://SEU-DOMINIO`, crie a sua conta (vira administrador) e clique em **Atualizar dados**.

Comandos úteis:
```bash
docker compose logs -f app        # acompanhar (coleta, erros)
git pull && docker compose up -d --build    # atualizar para a versão nova
docker compose exec app python -m leilao coletar    # forçar uma coleta pelo terminal
```
Os dados ficam no volume Docker `dados` (sobrevive a atualizações). Backup:
`docker compose cp app:/data ./backup-$(date +%F)`.

## O que ele faz

1. **Bradesco:** baixa todos os imóveis da Vitrine Bradesco (todos os leiloeiros parceiros:
   Zuk, Mega Leilões, Pestana, Freitas...). A ocupação, as dívidas e as ações judiciais
   vêm da descrição do anúncio. O Bradesco não informa o valor de avaliação, então não há % de desconto.
   **Itaú:** imóveis do Itaú nas três leiloeiras dele: Mega Leilões, Portal Zuk e Frazão Leilões
   (cerca de 390 no total, sem repetição entre elas). A ocupação e as ações
   judiciais vêm da página de cada imóvel, analisada para as regiões dos alertas. Pelo edital do Itaú,
   não aceita FGTS nem financiamento (só à vista).
   **Caixa:** baixa a lista pública de cada estado (preço, avaliação, desconto, modalidade).
2. Para os imóveis da Caixa e do Itaú nas regiões dos alertas, abre a página de cada um e lê:
   ocupado/desocupado, quem paga condomínio e IPTU atrasados, se aceita financiamento/FGTS
   e se há ação judicial. Até 300 imóveis por rodada, 1 por segundo; reanalisa a cada 7 dias.
3. Mostra tudo no painel, com filtros que podem ser salvos.

O que não foi possível identificar aparece como **"verificar"** (amarelo): não é eliminado,
para você não perder oportunidade, a menos que marque "Só os já analisados".

## Tela principal: por região e perto de mim

- Acima da lista aparecem os **estados** com a quantidade de imóveis que o filtro trouxe. Toque num estado para ver só ele
  e abrir as **cidades**; toque numa cidade para ver só ela. Isso não muda o filtro salvo.
- **Perto de mim**: o app pede a sua localização e mostra os imóveis num raio (5 a 500 km), do mais perto para o mais longe.
  Arraste a barra para aumentar ou diminuir o raio. A distância é até o centro da cidade do imóvel (base pública do IBGE,
  em `municipios.csv`), então é aproximada. O ✕ volta para as regiões do filtro.

## Alertas

No sino ficam **Meus alertas**: cada um é um filtro com aviso. Dá para ter quantos quiser.
- **+ Criar alerta**: nome, onde (regiões escolhidas, um raio a partir de onde você está agora, ou todo o Brasil),
  tipo, preço máximo e "só sem problemas". Os outros critérios vêm do filtro aberto na tela.
- 🔔/🔕 liga e desliga o aviso, **Ver** abre os imóveis do alerta na tela principal e ✕ apaga.
- O aviso chega quando entra um imóvel novo que bate com o alerta (os que já estavam lá quando ele foi criado não avisam).

## Filtros

- **Filtro padrão "Minhas regiões — sem problemas"**: SC inteiro, Rio (Zona Sul e Barra),
  Região dos Lagos e Serra fluminense; esconde ocupados, com ação judicial e com
  condomínio atrasado todo por conta do comprador.
- **Ver todo o Brasil** ignora as regiões.
- **Salvar** guarda o filtro atual com um nome (e pode virar o padrão).
- As regiões ficam em `regioes.py`: adicione cidades e bairros ali.

## Caixa: importar a planilha

A Caixa tem proteção contra robôs e costuma bloquear o download automático. Nesse caso:
baixe a planilha no site da Caixa (Imóveis à venda → escolha o estado → "Baixar lista de imóveis")
e clique em **Importar lista da Caixa** no painel. Também funciona colocar o arquivo em
`leilao/dados/entrada/Lista_imoveis_SC.csv` (mesmo nome do arquivo baixado).

## Limitações do protótipo

- **Itaú no Zuk:** o site mostra 30 lotes por leilão sem clicar em "Carregar mais"; um leilão com mais de 30 lotes
  fica com o excedente de fora (hoje, 1 lote de 90).
- **Santander** e outros bancos ainda não.
- A leitura do edital é por palavras-chave na página do imóvel; o PDF do edital ainda não é lido.
- Não substitui a conferência do edital e da matrícula antes de dar lance.

## Testes

```
python -m unittest leilao.tests.test_scanner
```
O arquivo `tests/fixtures/Lista_imoveis_EXEMPLO.csv` é fictício, só para teste.

## Caixa automática pelo PC (opcional)

A VPS não consegue baixar a lista da Caixa (o site recusa servidores). `deploy/pc/baixar-caixa.ps1` roda num PC Windows que fica ligado:
baixa as planilhas do jeito normal e manda para a VPS, que importa com `python -m leilao importar arquivos.csv`.
Se a Caixa recusar também o download automático do PC, o script só registra no log e para; aí continua valendo o botão do painel.

    $env:LEILOES_VPS = "root@IP-DA-VPS"
    powershell -ExecutionPolicy Bypass -File leilao\deploy\pc\baixar-caixa.ps1     # teste
    powershell -ExecutionPolicy Bypass -File leilao\deploy\pc\agendar-caixa.ps1    # todo dia 07:10
