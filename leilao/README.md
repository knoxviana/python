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
- A **primeira conta criada é a do administrador** (só ele vê "Atualizar dados" e "Importar lista da Caixa").
- Para convidar alguém: defina `CODIGO_CONVITE` no servidor e mande o link
  `https://SEU-ENDERECO/login?convite=CODIGO` (o código já vem preenchido).
- Sem `CODIGO_CONVITE` definido, só a primeira conta pode ser criada.

## Publicar (Railway)

O repositório já tem `railway.json` e `leilao/Dockerfile`.

1. Crie uma conta em railway.com (entre com o GitHub) e escolha um plano (o Hobby custa US$ 5/mês).
2. **New Project → Deploy from GitHub repo →** escolha este repositório e a branch.
3. No serviço criado: **Settings → Volumes → Add Volume** com o caminho `/data`
   (é onde ficam o banco de dados e a chave das notificações; sem volume, tudo se perde a cada atualização).
4. **Variables:**
   - `CODIGO_CONVITE` = um código só seu (ex.: `familia-2026`)
   - `CONTATO_PUSH` = `mailto:seu-email` (exigido pelos serviços de push)
5. **Settings → Networking → Generate Domain.** Abra o endereço, crie a sua conta (vira administrador)
   e clique em **Atualizar dados**. Depois os dados se atualizam sozinhos 1x por dia.

Qualquer outro serviço que rode Docker com um disco persistente em `/data` também serve.

## O que ele faz

1. **Bradesco:** baixa todos os imóveis da Vitrine Bradesco (todos os leiloeiros parceiros:
   Zuk, Mega Leilões, Pestana, Freitas...). A ocupação, as dívidas e as ações judiciais
   vêm da descrição do anúncio. O Bradesco não informa o valor de avaliação, então não há % de desconto.
   **Caixa:** baixa a lista pública de cada estado (preço, avaliação, desconto, modalidade).
2. Para os imóveis da Caixa nas **suas regiões**, abre a página de cada um e lê:
   ocupado/desocupado, quem paga condomínio e IPTU atrasados, se aceita financiamento/FGTS
   e se há ação judicial. Até 300 imóveis por rodada, 1 por segundo; reanalisa a cada 7 dias.
3. Mostra tudo no painel, com filtros que podem ser salvos.

O que não foi possível identificar aparece como **"verificar"** (amarelo): não é eliminado,
para você não perder oportunidade, a menos que marque "Só os já analisados".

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

- **Itaú** ainda não: o site do Itaú bloqueia acesso automatizado. Próximo passo é coletar
  dos leiloeiros que fazem os leilões do Itaú (Biasi, Zuk, Frazão, Mega Leilões).
- **Santander** e outros bancos ainda não.
- A leitura do edital é por palavras-chave na página do imóvel; o PDF do edital ainda não é lido.
- Não substitui a conferência do edital e da matrícula antes de dar lance.

## Testes

```
python -m unittest leilao.tests.test_scanner
```
O arquivo `tests/fixtures/Lista_imoveis_EXEMPLO.csv` é fictício, só para teste.
