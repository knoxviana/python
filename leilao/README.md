# Scanner de Leilões de Imóveis (protótipo)

Painel web que junta os imóveis de leilão e venda direta, filtra pelas suas regiões e
esconde os que têm problema no edital. Só precisa de **Python 3.10+**, sem instalar mais nada.

![tela](tela-exemplo.png)

## Como usar (Windows)

Na pasta que contém `leilao` (a raiz deste repositório):

```powershell
python -m leilao
```

O navegador abre em http://127.0.0.1:8000. Na primeira vez, clique em **Atualizar dados**.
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

**Limite atual:** o servidor roda no seu computador, então o alerta chega enquanto o computador
estiver ligado com o app aberto (pode estar minimizado). Para receber no celular com o app fechado,
o servidor precisa ficar hospedado na internet e usar notificação push. Esse é o próximo passo.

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
