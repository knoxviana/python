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

## O que ele faz

1. Baixa a lista pública da **Caixa** de cada estado (preço, avaliação, desconto, modalidade).
2. Para os imóveis das **suas regiões**, abre a página de cada um e lê:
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

## Se a Caixa bloquear o download

Baixe a lista pelo site da Caixa (Imóveis à venda → "Baixar lista de imóveis" do estado) e
coloque o arquivo em `leilao/dados/entrada/Lista_imoveis_SC.csv` (mesmo nome do arquivo).
A próxima atualização usa o arquivo local.

## Limitações do protótipo

- Só **Caixa** por enquanto. Itaú, Bradesco e Santander vendem por leiloeiros
  (Zukerman, Mega Leilões, Sold, Frazão etc.): cada um precisa de um coletor próprio.
- A leitura do edital é por palavras-chave na página do imóvel; o PDF do edital ainda não é lido.
- Não substitui a conferência do edital e da matrícula antes de dar lance.

## Testes

```
python -m unittest leilao.tests.test_scanner
```
O arquivo `tests/fixtures/Lista_imoveis_EXEMPLO.csv` é fictício, só para teste.
