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
            # depois do administrador, o código mestre não abre mais contas
            with self.assertRaises(self.contas.ErroConta):
                self.contas.cadastrar(self.c, "c@teste.com", "C", "senha-forte", "familia2026")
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

    def test_link_de_administrador(self):
        import os
        os.environ["CODIGO_CONVITE"] = "mestre"
        try:
            t = self.contas.criar_ativacao(self.c)
            self.assertEqual(self.contas.usar_ativacao(self.c, t), ("cadastrar", None))  # sem conta: abre o cadastro
            uid = self.contas.cadastrar(self.c, "adm@teste.com", "Adm", "senha-forte", t)  # o link vale como código
        finally:
            os.environ.pop("CODIGO_CONVITE")
        self.assertTrue(self.c.execute("SELECT admin FROM usuarios WHERE id=?", (uid,)).fetchone()[0])
        with self.assertRaises(self.contas.ErroConta):  # já usado
            self.contas.usar_ativacao(self.c, t)
        t2 = self.contas.criar_ativacao(self.c)
        acao, sessao = self.contas.usar_ativacao(self.c, t2)  # com conta: entra direto como administrador
        self.assertEqual((acao, self.contas.usuario_da_sessao(self.c, sessao)["email"]), ("entrar", "adm@teste.com"))
        with self.assertRaises(self.contas.ErroConta):
            self.contas.usar_ativacao(self.c, t2)
        t3 = self.contas.criar_ativacao(self.c)
        self.c.execute("UPDATE ativacoes SET expira=0")
        with self.assertRaises(self.contas.ErroConta):  # vencido
            self.contas.usar_ativacao(self.c, t3)

    def test_pagamento_e_bloqueio(self):
        admin = self.contas.cadastrar(self.c, "adm@teste.com", "Adm", "senha-forte", "")
        uid = self.contas.cadastrar(self.c, "cli@teste.com", "Cli", "senha-forte",
                                    self.contas.criar_convite(self.c, admin, "Cli", "(48) 99999-0000"))
        cli = {u["email"]: u for u in self.contas.listar_clientes(self.c)}
        self.assertEqual((cli["adm@teste.com"]["pagamento"], cli["cli@teste.com"]["pagamento"]), ("isento", "pendente"))
        self.assertEqual(cli["cli@teste.com"]["telefone"], "(48) 99999-0000")  # veio do convite
        self.contas.atualizar_cliente(self.c, uid, {"pagamento": "pago", "pago_ate": "2000-01-31", "obs": "Pix"})
        u = {u["email"]: u for u in self.contas.listar_clientes(self.c)}["cli@teste.com"]
        self.assertEqual((u["pagamento"], u["obs"], u["vencido"]), ("pago", "Pix", True))
        for ruim in ({"pagamento": "talvez"}, {"pago_ate": "31/01/2000"}):
            with self.assertRaises(self.contas.ErroConta):
                self.contas.atualizar_cliente(self.c, uid, ruim)
        # bloquear: derruba a sessão aberta, impede novo login e corta os alertas
        banco.preparar_usuario(self.c, uid)
        sessao = self.contas.entrar(self.c, "cli@teste.com", "senha-forte")
        self.contas.atualizar_cliente(self.c, uid, {"bloqueado": True})
        self.assertIsNone(self.contas.usuario_da_sessao(self.c, sessao))
        with self.assertRaises(self.contas.ErroConta):
            self.contas.entrar(self.c, "cli@teste.com", "senha-forte")
        usuarios_com_filtro_alerta = {r[0] for r in self.c.execute(
            "SELECT usuario_id FROM filtros WHERE alertar=1 AND usuario_id IN (SELECT id FROM usuarios WHERE bloqueado=0)")}
        self.assertNotIn(uid, usuarios_com_filtro_alerta)
        with self.assertRaises(self.contas.ErroConta):  # o administrador não pode ser bloqueado
            self.contas.atualizar_cliente(self.c, admin, {"bloqueado": True})
        self.contas.atualizar_cliente(self.c, uid, {"bloqueado": False})
        self.assertTrue(self.contas.entrar(self.c, "cli@teste.com", "senha-forte"))

    def test_convite_individual(self):
        admin = self.contas.cadastrar(self.c, "adm@teste.com", "Adm", "senha-forte", "")
        codigo = self.contas.criar_convite(self.c, admin, "João", "48 99999-0000")
        self.assertEqual(self.contas.listar_convites(self.c)[0]["situacao"], "aguardando")
        uid = self.contas.cadastrar(self.c, "joao@teste.com", "João", "senha-forte", codigo)
        self.assertFalse(self.c.execute("SELECT admin FROM usuarios WHERE id=?", (uid,)).fetchone()[0])
        v = self.contas.listar_convites(self.c)[0]
        self.assertEqual((v["situacao"], v["usado_email"]), ("usado", "joao@teste.com"))
        with self.assertRaises(self.contas.ErroConta):  # uso único
            self.contas.cadastrar(self.c, "outro@teste.com", "O", "senha-forte", codigo)
        vencido = self.contas.criar_convite(self.c, admin)
        self.c.execute("UPDATE convites SET expira=0 WHERE codigo=?", (vencido,))
        with self.assertRaises(self.contas.ErroConta):
            self.contas.cadastrar(self.c, "outro@teste.com", "O", "senha-forte", vencido)
        cancelado = self.contas.criar_convite(self.c, admin)
        self.contas.cancelar_convite(self.c, cancelado)
        with self.assertRaises(self.contas.ErroConta):
            self.contas.cadastrar(self.c, "outro@teste.com", "O", "senha-forte", cancelado)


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

    def cadastrar(self, email, convite="convite-teste"):
        st, d, h = self.pedir("/api/cadastrar", {"email": email, "nome": "X", "senha": "senha-forte", "convite": convite})
        self.assertEqual(st, 200, d)
        return h["Set-Cookie"].split(";")[0]

    def test_limite_de_login_nao_se_dribla_com_x_forwarded_for(self):
        import json
        import urllib.error
        import urllib.request
        codigos = []
        for n in range(12):
            req = urllib.request.Request(self.url + "/api/entrar", data=json.dumps({"email": "x@t.com", "senha": "errada"}).encode(),
                                         headers={"Content-Type": "application/json", "X-App": "1",
                                                  "X-Forwarded-For": f"10.0.0.{n}, 203.0.113.9"}, method="POST")
            try:
                codigos.append(urllib.request.urlopen(req).status)
            except urllib.error.HTTPError as e:
                codigos.append(e.code)
        self.assertEqual(codigos[-1], 429)  # o IP que conta é o último (o que o proxy anexou)

    def test_fluxo_completo(self):
        # sem login: página redireciona, API recusa
        self.assertEqual(self.pedir("/")[0], 302)
        self.assertEqual(self.pedir("/api/meta")[0], 401)
        self.assertEqual(self.pedir("/login")[0], 200)
        # convite errado
        st, d, _ = self.pedir("/api/cadastrar", {"email": "z@t.com", "senha": "senha-forte", "convite": "x"})
        self.assertEqual(st, 400)
        # cabeçalho de segurança
        self.assertIn("frame-ancestors 'none'", self.pedir("/login")[2]["Content-Security-Policy"])
        # pedido sem o cabeçalho de proteção é recusado
        self.assertEqual(self.pedir("/api/entrar", {"email": "a", "senha": "b"}, x_app=False)[0], 403)

        ck_a = self.cadastrar("ana@t.com")
        # depois do administrador, só com convite individual (gerado por ele)
        self.assertEqual(self.pedir("/api/cadastrar", {"email": "bia@t.com", "senha": "senha-forte", "convite": "convite-teste"})[0], 400)
        st, conv, _ = self.pedir("/api/convites", {"nome": "Bia", "contato": "bia@t.com"}, cookie=ck_a)
        self.assertEqual(st, 200)
        self.assertTrue(conv["link"].endswith("/login?convite=" + conv["codigo"]))
        ck_b = self.cadastrar("bia@t.com", conv["codigo"])
        self.assertEqual(self.pedir("/api/convites", cookie=ck_b)[0], 403)  # só o admin vê e cria convites
        self.assertEqual(self.pedir("/api/convites", {"nome": "x"}, cookie=ck_b)[0], 403)
        self.assertEqual(self.pedir("/api/convites", cookie=ck_a)[1]["convites"][0]["situacao"], "usado")
        # clientes: só o administrador vê e muda
        self.assertEqual(self.pedir("/api/clientes", cookie=ck_b)[0], 403)
        bia = next(x for x in self.pedir("/api/clientes", cookie=ck_a)[1] if x["email"] == "bia@t.com")
        self.assertEqual(self.pedir(f"/api/clientes/{bia['id']}", {"pagamento": "pago"}, cookie=ck_b)[0], 403)
        self.assertEqual(self.pedir(f"/api/clientes/{bia['id']}", {"pagamento": "pago", "pago_ate": "2099-01-01"}, cookie=ck_a)[0], 200)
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
        # link de administrador de uso único: entra como admin; na segunda vez, recusa
        from leilao import contas
        t = contas.criar_ativacao(self.c)
        st, _, h = self.pedir(f"/ativar?t={t}")
        self.assertEqual((st, h["Location"]), (302, "/"))
        self.assertTrue(self.pedir("/api/eu", cookie=h["Set-Cookie"].split(";")[0])[1]["admin"])
        self.assertEqual(self.pedir(f"/ativar?t={t}")[0], 400)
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


class TestesItauOutrasLeiloeiras(unittest.TestCase):
    ZUK = """<a href='https://www.portalzuk.com.br/leilao-de-imoveis/v/banco-itau/38383'>x</a>
<div class="card-property card_lotes_div" data-parceiro="0"  >
 <div class="card-property-image-wrapper">
  <a   href="https://www.portalzuk.com.br/imovel/sc/palhoca/centro/rua-a-279/38383-241161"      target="_blank"
       title="Apartamento em leilão - Rua A, 279 - Palhoça/SC - Itaú Unibanco S/A  | Z38237"
       title.="LOTE011">
   <img src="https://imagens.portalzuk.com.br/mini/x.jpg" alt="">
  </a></div>
 <ul class="card-property-prices"><li class="card-property-price"><span class="card-property-price-lote">Lote 011 | Apartamento</span></li>
 <li><address class="card-property-address"><i data-feather="home"></i>
  <span style="font-weight: 600;"><a href='x'>Palhoça / SC</a> - Centro</span>
  <span style="flex-basis: 100%;">Rua A,  279</span></address></li></ul>
 <ul class="card-property-infos"><li class="card-property-info"><svg class="card-property-info-icon">
  <use xlink:href="#icon-area"></use>
 </svg>
 <span class="card-property-info-label">67,57m² útil</span></li></ul>
 <ul class="card-property-prices">
  <li class="card-property-price" data-pracas="2"><span class="card-property-price-label">1º leilão</span>
   <span class="card-property-price-value">R$ 934.619,47 </span><span class="card-property-price-data">04/01/2020 às 14:10</span></li>
  <li class="card-property-price"><span class="card-property-price-label">2º leilão</span>
   <span class="card-property-price-value">R$ 467.309,75<span class="card-property-price-percent"><i data-feather="arrow-down"></i>50<i data-feather="percent"></i></span></span><span class="card-property-price-data">11/01/2099 às 14:10</li>
 </ul></div>
<div class="card-property card_lotes_div"><a href="https://www.portalzuk.com.br/imovel/sp/sp/x/1-2" title="Casa - Rua B - São Paulo/SP - Banco Santander | Z1"></a></div>"""

    FRAZAO = """<div id="leilao-lista-lote" index="0" total="2" limit="100">
<div class="col-lg-3" id="card-lote">
 <a href="/lote/44585-casa-em-sao-sebastiao-palhoca-sc" class="item-photo visualizar_lote" data-lote-id="44585"
    url=""
    data-tipo="Casa"
    data-addr="Rua C, 10"><img loading="lazy" src="https://cdn.frazaoleiloes.com.br/images/lot/1.jpg" /></a>
 <b title="Casa de condom&#237;nio em S&#227;o Sebasti&#227;o, Palho&#231;a SC">x</b>
 <div class="col-11 pl-0" title="&#193;rea Total: 271,28 m²"><span>271,28 m²</span></div>
 <div style="text-decoration: line-through;"> 1º Leilão: 07/12/2020 às 16h00<br />
   <span class="price-line" style="text-decoration:line-through;"> R$ 400.000,00 </span></div>
 <div class="label-green border-top-praca"> 2º Leilão: 21/12/2099 às 16h00<br />
   <span class="price-line">R$ 260.320,00</span> <span class="label-green"> <i class="fa fa-arrow-down"></i> <span> <b> -35%</b> </span> </span></div>
 <span class="label-md status-green">LIBERADO PARA LANCE</span>
</div>
<div class="col-lg-3" id="card-lote">
 <a href="/lote/1-x" class="item-photo" data-lote-id="1" url="" data-tipo="Casa" data-addr="Rua D"></a>
 <b title="Casa no Centro, Santos SP">x</b>
 <div> Leilão: 07/12/2099 às 16h00<br /><span class="price-line"> R$ 100,00 </span></div>
 <span class="label-md status-red">LOTE SUSTADO</span>
</div></div>"""

    def test_zuk(self):
        from leilao import zuk
        itens = zuk.ler_cards(self.ZUK)
        self.assertEqual(len(itens), 1)  # o lote de outro banco fica de fora
        i = itens[0]
        self.assertEqual((i["numero"], i["uf"], i["cidade"], i["bairro"], i["endereco"], i["tipo"]),
                         ("zuk-241161", "SC", "Palhoça", "Centro", "Rua A, 279", "Apartamento"))
        self.assertEqual((i["preco"], i["desconto"], i["data_leilao"], i["area_privativa"]),
                         (467309.75, 50, "2099-01-11", 67.57))
        self.assertEqual((i["financiamento"], i["fgts"]), ("nao", "nao"))
        self.assertEqual(zuk.leiloes_da_pagina(self.ZUK), ["https://www.portalzuk.com.br/leilao-de-imoveis/v/banco-itau/38383"])
        pagina = ('<div class="property-status property-status-occupied"><span class="property-status-title">Imóvel ocupado</span></div>'
                  '<h3 class="property-info-title">Descrição do imóvel</h3><div><p class="property-hide-show">Apartamento 103. '
                  'Consulta de eventuais ações judiciais. Ocupado.</p></div>'
                  '<a href=" https://documentacao.portalzuk.com.br/2026/12/Edital.pdf?Expires=1&amp;Signature=x">Edital</a>')
        ana, edital, _ = zuk.analisar_detalhe(pagina)
        self.assertEqual(ana["ocupacao"], "ocupado")
        self.assertIsNone(ana["acao_judicial"])
        self.assertEqual(edital, "https://documentacao.portalzuk.com.br/2026/12/Edital.pdf?Expires=1&Signature=x")

    def test_frazao(self):
        from leilao import frazao
        itens, total = frazao.ler_cards(self.FRAZAO)
        self.assertEqual((total, len(itens)), (2, 1))  # o lote sustado fica de fora
        i = itens[0]
        self.assertEqual((i["numero"], i["uf"], i["cidade"], i["bairro"], i["tipo"], i["link"]),
                         ("frazao-44585", "SC", "Palhoça", "São Sebastião", "Casa",
                          "https://www.frazaoleiloes.com.br/lote/44585-casa-em-sao-sebastiao-palhoca-sc"))
        self.assertEqual((i["preco"], i["avaliacao"], i["desconto"], i["data_leilao"], i["area_total"]),
                         (260320.0, 400000.0, 35, "2099-12-21", 271.28))
        pagina = ('<p class="label-destaque">Informações sobre o Lote</p><div class="row"><div class="col-lg-8">'
                  '<div class="card p-3"><p>PALHOÇA/SC - CASA - IMÓVEL DESOCUPADO</p><p>Condição de pagamento - somente à vista.</p>'
                  '</div>\n</div>\n<div class="col-lg-4"><p>Outro lote: imóvel ocupado</p></div></div>')
        ana, _, desc = frazao.analisar_detalhe(pagina)
        self.assertEqual(ana["ocupacao"], "desocupado")
        self.assertNotIn("Outro lote", desc)

    def test_cada_leiloeira_so_desativa_os_seus(self):
        c = banco.conectar(Path(tempfile.mkdtemp()) / "t.db")
        base = {"uf": "SC", "cidade": "Palhoça", "preco": 1.0}
        banco.salvar_lista(c, "itau", None, [dict(base, numero="mega-1")], prefixo="mega-")
        banco.salvar_lista(c, "itau", None, [dict(base, numero="zuk-1")], prefixo="zuk-")
        banco.salvar_lista(c, "itau", None, [dict(base, numero="zuk-2")], prefixo="zuk-")
        ativos = {r[0] for r in c.execute("SELECT id FROM imoveis WHERE ativo=1")}
        self.assertEqual(ativos, {"itau:mega-1", "itau:zuk-2"})


class TestesGeo(unittest.TestCase):
    def test_distancia_e_cidades(self):
        from leilao import geo
        self.assertIsNotNone(geo.coordenadas("SC", "PALHOCA"))
        self.assertIsNotNone(geo.coordenadas("GO", "CALDAS NOVAS-GO"))  # sufixo da UF
        self.assertIsNotNone(geo.coordenadas("DF", "CEILANDIA"))  # região de Brasília
        self.assertIsNone(geo.coordenadas("SC", "CIDADE QUE NAO EXISTE"))
        d = geo.distancia("SC", "SAO JOSE", *geo.coordenadas("SC", "PALHOCA"))
        self.assertTrue(2 < d < 15, d)

    def test_perto_de_mim_e_resumo(self):
        from leilao import geo
        c = banco.conectar(Path(tempfile.mkdtemp()) / "g.db")
        base = {"preco": 100.0, "tipo": "Casa"}
        banco.salvar_lista(c, "bradesco", None, [
            dict(base, numero="1", uf="SC", cidade="Palhoça"), dict(base, numero="2", uf="SC", cidade="São José"),
            dict(base, numero="3", uf="SC", cidade="Palhoça"), dict(base, numero="4", uf="RJ", cidade="Rio de Janeiro")])
        lat, lon = geo.coordenadas("SC", "PALHOCA")
        f = dict(banco.FILTRO_PADRAO, perto={"lat": lat, "lon": lon, "km": 30}, ordem="distancia")
        r = banco.buscar(c, f)
        self.assertEqual([i["numero"] for i in r["itens"]][-1], "2")  # São José é o mais longe dos três
        self.assertEqual(r["total"], 3)  # o Rio fica fora do raio
        self.assertEqual(banco.buscar(c, dict(f, perto=dict(f["perto"], km=2000)))["total"], 4)
        todos = dict(banco.FILTRO_PADRAO, todo_brasil=True)
        res = banco.resumo(c, todos)
        self.assertEqual([(e["uf"], e["total"]) for e in res], [("SC", 3), ("RJ", 1)])
        self.assertEqual([(x["cidade"], x["total"]) for x in res[0]["cidades"]], [("Palhoça", 2), ("São José", 1)])
        self.assertEqual(banco.buscar(c, dict(todos, so_uf="SC", so_cidade="PALHOCA"))["total"], 2)
        self.assertEqual(banco.resumo(c, dict(todos, so_uf="RJ"))[0]["uf"], "SC")  # o resumo ignora a seleção

    def test_alerta_por_raio(self):
        import os
        import time
        from leilao import contas, geo
        c = banco.conectar(Path(tempfile.mkdtemp()) / "r.db")
        os.environ.pop("CODIGO_CONVITE", None)
        uid = contas.cadastrar(c, "r@teste.com", "R", "senha-forte", "")
        base = {"preco": 100.0, "tipo": "Casa"}
        banco.salvar_lista(c, "bradesco", None, [dict(base, numero="1", uf="SC", cidade="Palhoça")])
        lat, lon = geo.coordenadas("SC", "PALHOCA")
        banco.salvar_filtro(c, uid, "Perto de casa", dict(banco.FILTRO_PADRAO, excluir_ocupado=False,
                                                          perto={"lat": lat, "lon": lon, "km": 50}), False, True)
        time.sleep(0.01)
        inicio = time.time()
        banco.salvar_lista(c, "bradesco", None, [dict(base, numero="1", uf="SC", cidade="Palhoça"),
                                                 dict(base, numero="2", uf="SC", cidade="São José"),
                                                 dict(base, numero="3", uf="RJ", cidade="Rio de Janeiro")])
        novos = banco.gerar_alertas(c, inicio)
        self.assertEqual([i["numero"] for i in novos[uid]], ["2"])  # só o novo dentro do raio


class TestesReservaBradesco(unittest.TestCase):
    def test_vitrine_recusa_e_entra_o_zuk(self):
        import urllib.error
        from unittest import mock
        from leilao import bradesco, coleta, zuk
        c = banco.conectar(Path(tempfile.mkdtemp()) / "b.db")

        def recusa(*a, **k):
            raise urllib.error.HTTPError("x", 403, "Forbidden", {}, None)
        lote = {"numero": "zuk-1", "uf": "SC", "cidade": "Joinville", "preco": 1.0, "tipo": "Casa",
                "link": "https://www.portalzuk.com.br/imovel/sc/joinville/x/1-1"}
        with mock.patch.object(bradesco, "baixar_lista", recusa), mock.patch.object(zuk, "baixar_lista", lambda *a, **k: [lote]), \
             mock.patch.object(coleta, "ITAU", []), mock.patch.object(coleta, "UFS", []):
            coleta.coletar(c, ufs=[], detalhes="nenhum")
        self.assertEqual([r[0] for r in c.execute("SELECT id FROM imoveis WHERE ativo=1")], ["bradesco:zuk-1"])
        self.assertTrue(any("Portal Zuk" in e for e in coleta.ESTADO["erros"]))
