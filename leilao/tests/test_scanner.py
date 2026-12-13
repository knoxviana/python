import tempfile
import unittest
from pathlib import Path

from leilao import banco, caixa
from leilao.analise import analisar

FIX = Path(__file__).parent / "fixtures" / "Lista_imoveis_EXEMPLO.csv"

DETALHE = """<html><body><p>Descrição: Imóvel desocupado.</p>
<p>FORMAS DE PAGAMENTO ACEITAS: Recursos próprios. Permite utilização de FGTS. Permite financiamento - somente SBPE.</p>
<p>Regras para pagamento das despesas (caso existam): Condomínio: Sob responsabilidade do comprador, até o limite de 10% em
relação ao valor de avaliação do imóvel. Tributos: Sob responsabilidade do comprador.</p>
<a href="/editais/matricula/SC/1000000000001.pdf">Baixar edital</a></body></html>"""


class Testes(unittest.TestCase):
    def setUp(self):
        self.c = banco.conectar(Path(tempfile.mkdtemp()) / "t.db")
        itens = caixa.ler_lista(FIX.read_bytes().decode("utf-8").encode("latin-1"))
        for uf in {i["uf"] for i in itens}:
            banco.salvar_lista(self.c, "caixa", uf, [i for i in itens if i["uf"] == uf])

    def test_leitura_csv(self):
        itens = caixa.ler_lista(FIX.read_text("utf-8"))
        self.assertEqual(len(itens), 6)
        a = itens[0]
        self.assertEqual((a["preco"], a["avaliacao"], a["desconto"]), (180000.0, 300000.0, 40.0))
        self.assertEqual((a["tipo"], a["quartos"], a["vagas"], a["area_privativa"]), ("Apartamento", 2, 1, 55.0))
        self.assertEqual(itens[1]["financiamento"], "nao")
        self.assertEqual(itens[2]["ocupacao"], "ocupado")

    def test_filtro_padrao(self):
        r = banco.buscar(self.c, banco.FILTRO_PADRAO)
        cidades = {(i["cidade"], i["bairro"]) for i in r["itens"]}
        # Copacabana sai (ocupado), Campo Grande e Salvador saem (fora das regiões)
        self.assertEqual(cidades, {("PALHOCA", "PEDRA BRANCA"), ("PORTO BELO", "CENTRO"),
                                   ("ARMACAO DOS BUZIOS", "MANGUINHOS")})

    def test_todo_brasil_e_desconto(self):
        r = banco.buscar(self.c, {"todo_brasil": True, "excluir_ocupado": False, "desconto_min": 30})
        self.assertEqual(r["total"], 5)

    def test_detalhe(self):
        ana, edital = caixa.analisar_detalhe(DETALHE)
        self.assertEqual(ana["ocupacao"], "desocupado")
        self.assertEqual(ana["condominio"], "comprador_limitado")
        self.assertEqual(ana["tributos"], "comprador")
        self.assertEqual((ana["financiamento"], ana["fgts"]), ("sim", "sim"))
        self.assertTrue(edital.endswith("1000000000001.pdf"))
        banco.salvar_analise(self.c, "caixa:1000000000001", ana, "ok", edital)
        r = banco.buscar(self.c, dict(banco.FILTRO_PADRAO, excluir_tributos_comprador=True))
        self.assertNotIn("PALHOCA", {i["cidade"] for i in r["itens"]})

    def test_regras(self):
        self.assertEqual(analisar("Caso o imóvel esteja ocupado, a desocupação é do comprador")["ocupacao"], None)
        self.assertEqual(analisar("Não há ação judicial")["acao_judicial"], 0)
        self.assertEqual(analisar("Imóvel com ação judicial em andamento")["acao_judicial"], 1)
        self.assertEqual(analisar("Condomínio: sob responsabilidade da CAIXA")["condominio"], "banco")


if __name__ == "__main__":
    unittest.main()


class TestesBradesco(unittest.TestCase):
    def test_textos_reais(self):
        a = analisar("regularização de eventual desocupação do terreno; (ii) Débitos de IPTU de aprox. R$ 1.000,00, "
                     "deverão ser apurados e pagos pelo arrematante, sem direito a reembolso; (iii) Desocupado (AF).")
        self.assertEqual((a["ocupacao"], a["tributos"]), ("desocupado", "comprador"))
        a = analisar("Consta ação nº 1001518-14.2022, o Vendedor responde pelo resultado da ação. Ocupada.")
        self.assertEqual((a["ocupacao"], a["acao_judicial"]), ("ocupado", 1))
        self.assertEqual(analisar("POSSÍVEIS DÉBITOS DE IPTU POR CONTA DO ARREMATANTE.")["tributos"], "comprador")

    def test_conversao(self):
        from leilao import bradesco
        it = bradesco.converter({"guid": "g1", "slug": "casa-x", "state": "sc", "city": "Palhoça",
                                 "neighborhood": "Centro", "price": 100000, "category": "Casa",
                                 "description": "<span>Casa.</span> Desocupado.", "auction_date": "2026-12-20T10:00:00Z",
                                 "auctioneer": {"name": "Zuk"}})
        self.assertEqual((it["uf"], it["tipo"], it["ocupacao"], it["data_leilao"]), ("SC", "Casa", "desocupado", "2026-12-20"))
        self.assertEqual(it["descricao"], "Casa. Desocupado.")
        self.assertIn("vitrinebradesco.com.br/auctions/casa-x", it["link"])


class TestesAlertas(unittest.TestCase):
    def test_alerta_para_imovel_novo(self):
        import json
        import time
        c = banco.conectar(Path(tempfile.mkdtemp()) / "a.db")
        itens = caixa.ler_lista(FIX.read_text("utf-8"))
        sc = [i for i in itens if i["uf"] == "SC"]
        banco.salvar_lista(c, "caixa", "SC", sc)
        # filtro padrão já vem com alerta ligado; cria outro só para RJ (não deve disparar)
        c.execute("INSERT INTO filtros (nome, json, padrao, alertar) VALUES (?,?,0,1)",
                  ("Só Rio", json.dumps(dict(banco.FILTRO_PADRAO, regioes=["rio_zona_sul"]))))
        time.sleep(0.01)
        inicio = time.time()
        novo = dict(sc[0], numero="1000000000099", bairro="CENTRO", preco=150000.0)
        banco.salvar_lista(c, "caixa", "SC", sc + [novo])
        self.assertEqual(banco.gerar_alertas(c, inicio), 1)
        self.assertEqual(banco.gerar_alertas(c, inicio), 0)  # não repete
        r = banco.listar_alertas(c)
        self.assertEqual(r["nao_lidas"], 1)
        self.assertEqual((r["itens"][0]["filtro"], r["itens"][0]["numero"]),
                         ("Minhas regiões — sem problemas", "1000000000099"))
