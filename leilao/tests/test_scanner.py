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
