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
        import os
        import time
        from leilao import contas
        c = banco.conectar(Path(tempfile.mkdtemp()) / "a.db")
        os.environ.pop("CODIGO_CONVITE", None)
        uid = contas.cadastrar(c, "a@teste.com", "A", "senha-forte", "")
        banco.preparar_usuario(c, uid)  # ganha o filtro padrão com alerta
        itens = caixa.ler_lista(FIX.read_text("utf-8"))
        sc = [i for i in itens if i["uf"] == "SC"]
        banco.salvar_lista(c, "caixa", "SC", sc)
        banco.salvar_filtro(c, uid, "Só Rio", dict(banco.FILTRO_PADRAO, regioes=["rio_zona_sul"]), False, True)
        time.sleep(0.01)
        inicio = time.time()
        novo = dict(sc[0], numero="1000000000099", bairro="CENTRO", preco=150000.0)
        banco.salvar_lista(c, "caixa", "SC", sc + [novo])
        novos = banco.gerar_alertas(c, inicio)
        self.assertEqual({k: [i["numero"] for i in v] for k, v in novos.items()}, {uid: ["1000000000099"]})
        self.assertEqual(banco.gerar_alertas(c, inicio), {})  # não repete
        r = banco.listar_alertas(c, uid)
        self.assertEqual(r["nao_lidas"], 1)
        self.assertEqual(r["itens"][0]["filtro"], banco.NOME_FILTRO_PADRAO)
        banco.marcar_lidos(c, uid)
        self.assertEqual(banco.listar_alertas(c, uid)["nao_lidas"], 0)


class TestesContas(unittest.TestCase):
    def setUp(self):
        import os
        from leilao import contas
        self.contas = contas
        self.c = banco.conectar(Path(tempfile.mkdtemp()) / "u.db")
        os.environ.pop("CODIGO_CONVITE", None)

    def test_primeiro_vira_admin_e_depois_fecha(self):
        uid = self.contas.cadastrar(self.c, "Admin@Teste.com", "Admin", "senha-forte", "")
        self.assertTrue(self.c.execute("SELECT admin FROM usuarios WHERE id=?", (uid,)).fetchone()[0])
        with self.assertRaises(self.contas.ErroConta):
            self.contas.cadastrar(self.c, "b@teste.com", "B", "senha-forte", "")

    def test_convite_senha_e_sessao(self):
        import os
        os.environ["CODIGO_CONVITE"] = "familia2026"
        try:
            with self.assertRaises(self.contas.ErroConta):
                self.contas.cadastrar(self.c, "b@teste.com", "B", "senha-forte", "errado")
            with self.assertRaises(self.contas.ErroConta):
                self.contas.cadastrar(self.c, "b@teste.com", "B", "curta", "familia2026")
            self.contas.cadastrar(self.c, "b@teste.com", "B", "senha-forte", "familia2026")
        finally:
            os.environ.pop("CODIGO_CONVITE")
        with self.assertRaises(self.contas.ErroConta):
            self.contas.entrar(self.c, "b@teste.com", "senha-errada")
        token = self.contas.entrar(self.c, "B@teste.com", "senha-forte")
        self.assertEqual(self.contas.usuario_da_sessao(self.c, token)["email"], "b@teste.com")
        self.contas.sair(self.c, token)
        self.assertIsNone(self.contas.usuario_da_sessao(self.c, token))
        senha = self.c.execute("SELECT senha FROM usuarios").fetchone()[0]
        self.assertNotIn("senha-forte", senha)


class TestesServidor(unittest.TestCase):
    """Sobe o servidor de verdade numa porta livre e conversa com ele por HTTP."""

    @classmethod
    def setUpClass(cls):
        import os
        import threading
        from http.server import ThreadingHTTPServer
        from leilao import servidor
        os.environ["CODIGO_CONVITE"] = "convite-teste"
        pasta = Path(tempfile.mkdtemp())
        banco.CAMINHO = pasta / "s.db"
        cls.c = banco.conectar(banco.CAMINHO)
        itens = caixa.ler_lista(FIX.read_text("utf-8"))
        for uf in {i["uf"] for i in itens}:
            banco.salvar_lista(cls.c, "caixa", uf, [i for i in itens if i["uf"] == uf])
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), servidor.criar(cls.c))
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        import os
        cls.srv.shutdown()
        os.environ.pop("CODIGO_CONVITE", None)

    def pedir(self, caminho, corpo=None, cookie=None, metodo=None, x_app=True):
        import json
        import urllib.error
        import urllib.request
        h = {"Content-Type": "application/json"}
        if x_app:
            h["X-App"] = "1"
        if cookie:
            h["Cookie"] = cookie
        req = urllib.request.Request(self.url + caminho, data=json.dumps(corpo).encode() if corpo is not None else None,
                                     headers=h, method=metodo or ("POST" if corpo is not None else "GET"))

        class SemRedirecionar(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        try:
            r = urllib.request.build_opener(SemRedirecionar).open(req)
        except urllib.error.HTTPError as e:
            r = e
        corpo_r = r.read()
        try:
            dados = json.loads(corpo_r)
        except ValueError:
            dados = corpo_r
        return r.status, dados, r.headers

    def cadastrar(self, email):
        st, d, h = self.pedir("/api/cadastrar", {"email": email, "nome": "X", "senha": "senha-forte", "convite": "convite-teste"})
        self.assertEqual(st, 200, d)
        return h["Set-Cookie"].split(";")[0]

    def test_fluxo_completo(self):
        # sem login: página redireciona, API recusa
        self.assertEqual(self.pedir("/")[0], 302)
        self.assertEqual(self.pedir("/api/meta")[0], 401)
        self.assertEqual(self.pedir("/login")[0], 200)
        # convite errado
        st, d, _ = self.pedir("/api/cadastrar", {"email": "z@t.com", "senha": "senha-forte", "convite": "x"})
        self.assertEqual(st, 400)
        # pedido sem o cabeçalho de proteção é recusado
        self.assertEqual(self.pedir("/api/entrar", {"email": "a", "senha": "b"}, x_app=False)[0], 403)

        ck_a = self.cadastrar("ana@t.com")
        ck_b = self.cadastrar("bia@t.com")
        self.assertEqual(self.pedir("/", cookie=ck_a)[0], 200)
        eu = self.pedir("/api/eu", cookie=ck_a)[1]
        self.assertTrue(eu["admin"])  # primeira conta
        self.assertFalse(self.pedir("/api/eu", cookie=ck_b)[1]["admin"])

        # cada usuário tem seus filtros
        self.pedir("/api/filtros", {"nome": "Floripa", "filtro": {"regioes": ["grande_floripa"]}, "alertar": True}, cookie=ck_a)
        nomes_a = [f["nome"] for f in self.pedir("/api/filtros", cookie=ck_a)[1]]
        nomes_b = [f["nome"] for f in self.pedir("/api/filtros", cookie=ck_b)[1]]
        self.assertIn("Floripa", nomes_a)
        self.assertNotIn("Floripa", nomes_b)
        self.assertEqual(self.pedir("/api/filtros/Floripa", cookie=ck_b, metodo="DELETE")[0], 200)
        self.assertIn("Floripa", [f["nome"] for f in self.pedir("/api/filtros", cookie=ck_a)[1]])  # B não apaga o de A

        # busca funciona logado
        r = self.pedir("/api/buscar", {"filtro": banco.FILTRO_PADRAO}, cookie=ck_b)[1]
        self.assertEqual(r["total"], 3)
        # só admin coleta
        self.assertEqual(self.pedir("/api/coletar", {}, cookie=ck_b)[0], 403)
        # push: chave pública disponível e inscrição aceita
        meta = self.pedir("/api/meta", cookie=ck_b)[1]
        if meta["push"]:
            self.assertEqual(len(meta["push"]), 87)
            st, _, _ = self.pedir("/api/push/inscrever", {"endpoint": "https://push.exemplo.invalido/abc",
                                                          "keys": {"p256dh": "x", "auth": "y"}}, cookie=ck_b)
            self.assertEqual(st, 200)
        # sair invalida a sessão
        self.pedir("/api/sair", {}, cookie=ck_b)
        self.assertEqual(self.pedir("/api/meta", cookie=ck_b)[0], 401)


class TestesItau(unittest.TestCase):
    CARD = """<div class="summary">Página <b>1</b> de <b>2</b>.</div>
<div class="col-sm-6 col-md-4 col-lg-3" data-key="132004"> <div class="card open">
<a class="card-image lazyload" href="https://www.megaleiloes.com.br/imoveis/casas/sc/cacador/casa-162-m2-x132004?utm=1" data-bg="https://cdn/x.jpg"></a>
<div class="card-bank"><img src="https://cdn1.megaleiloes.com.br/bank_icons/leilao-banco-itau.png"></div>
<div class="card-price">R$ 258.300,00</div>
<a class="card-title" href="https://www.megaleiloes.com.br/imoveis/casas/sc/cacador/casa-162-m2-x132004?utm=1">Casa 162 m² - Santa Catarina - Caçador - SC</a>
<a class="card-locality" href="#">Caçador, SC</a>
<div class="instance active"><span class="card-first-instance-date"><b>Data:</b> 14/12/2099 às 10:00</span> <span class="card-instance-value">R$ 258.300,00</span></div>
</div></div>
<div class="col-sm-6 col-md-4 col-lg-3" data-key="130627"> <div class="card open">
<a class="card-title" href="https://www.megaleiloes.com.br/imoveis/casas/sp/sao-paulo/x-j130627">Casa - Jardim - São Paulo - SP</a>
<a class="card-locality" href="#">São Paulo, SP</a></div></div>"""

    def test_cards(self):
        from leilao import mega
        itens, total = mega.ler_cards(self.CARD)
        self.assertEqual(total, 2)
        self.assertEqual(len(itens), 1)  # o judicial (sem logo do Itaú) fica de fora
        i = itens[0]
        self.assertEqual((i["numero"], i["uf"], i["cidade"], i["bairro"], i["tipo"], i["preco"], i["data_leilao"]),
                         ("mega-132004", "SC", "Caçador", "Santa Catarina", "Casa", 258300.0, "2099-12-14"))
        self.assertEqual((i["financiamento"], i["fgts"]), ("nao", "nao"))  # regra do edital do Itaú
        self.assertNotIn("utm", i["link"])

    def test_descricao_so_do_lote(self):
        from leilao import mega
        pagina = ('<div id="tab-description" class="tab-pane active"><div class="content"> LOTE 01 – CASA – IMÓVEL OCUPADO '
                  '<br/> Cabe ao interessado a consulta de eventuais ações judiciais.</div></div>'
                  '<div id="tab-payment-condition" class="tab-pane">LOTE 02 – APTO – IMÓVEL DESOCUPADO. Consta Ação Anulatória</div>')
        ana, _, desc = mega.analisar_detalhe(pagina)
        self.assertEqual(ana["ocupacao"], "ocupado")
        self.assertIsNone(ana["acao_judicial"])  # texto padrão "eventuais ações judiciais" não conta
        self.assertNotIn("LOTE 02", desc)
