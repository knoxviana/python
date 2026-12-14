"""Servidor web: páginas, API JSON, login por cookie e push."""
import json
import os
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from . import banco, caixa, coleta, contas, push
from .regioes import REGIOES, TIPOS, UFS

ESTATICO = Path(__file__).parent / "static"
PUBLICOS = {"/login", "/login.html", "/manifest.webmanifest", "/sw.js", "/icone-192.png", "/icone-512.png"}
TIPOS_ARQ = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
             ".png": "image/png", ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}
LIMITE_CORPO = 30 * 1024 * 1024
limitador = contas.Limitador()


def criar(c):
    class H(BaseHTTPRequestHandler):
        server_version = "Leiloes"
        sys_version = ""

        def log_message(self, *a):
            pass

        # ---------- utilidades ----------
        def _https(self):
            return self.headers.get("X-Forwarded-Proto") == "https" or os.environ.get("FORCAR_HTTPS") == "1"

        def _base(self):
            if os.environ.get("URL_PUBLICA"):
                return os.environ["URL_PUBLICA"].rstrip("/")
            host = (self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or "localhost").split(",")[0].strip()
            return f"{'https' if self._https() else 'http'}://{host}"

        def _ip(self):
            # o último valor do X-Forwarded-For é o que o Caddy anexou (o IP real); os primeiros o cliente pode forjar
            xff = self.headers.get("X-Forwarded-For")
            return xff.split(",")[-1].strip() if xff else self.client_address[0]

        def _token(self):
            ck = SimpleCookie(self.headers.get("Cookie") or "")
            return ck["sessao"].value if "sessao" in ck else None

        def _usuario(self):
            return contas.usuario_da_sessao(c, self._token())

        def _enviar(self, status, corpo: bytes, tipo, extras=()):
            self.send_response(status)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header("X-Frame-Options", "DENY")
            # fotos dos imóveis vêm dos sites dos bancos e leiloeiras (https); o resto só do próprio app
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data: https:; "
                             "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; "
                             "frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
            for k, v in extras:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(corpo)

        def _json(self, obj, status=200, extras=()):
            self._enviar(status, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8", extras)

        def _cookie(self, token, max_age):
            seg = "; Secure" if self._https() else ""
            return ("Set-Cookie", f"sessao={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={max_age}{seg}")

        def _bruto(self) -> bytes:
            n = int(self.headers.get("Content-Length") or 0)
            if n > LIMITE_CORPO:
                raise ValueError("arquivo grande demais")
            return self.rfile.read(n)

        def _corpo(self):
            return json.loads(self._bruto() or b"{}")

        def _arquivo(self, nome):
            arq = (ESTATICO / nome).resolve()
            if arq.parent != ESTATICO.resolve() or not arq.is_file():
                return self._json({"erro": "não encontrado"}, 404)
            extras = [("Cache-Control", "no-cache")] if arq.suffix in (".html", ".js", ".webmanifest") else []
            if nome == "sw.js":
                extras.append(("Service-Worker-Allowed", "/"))
            self._enviar(200, arq.read_bytes(), TIPOS_ARQ.get(arq.suffix, "application/octet-stream"), extras)

        # ---------- GET ----------
        def do_GET(self):
            with banco.TRAVA:
                self._get()

        def do_POST(self):
            with banco.TRAVA:
                self._post()

        def do_DELETE(self):
            with banco.TRAVA:
                self._delete()

        def _ativar(self):
            """Link de administrador de uso único, gerado na VPS com: python -m leilao ativar."""
            from urllib.parse import parse_qs, quote, urlsplit
            token = (parse_qs(urlsplit(self.path).query).get("t") or [""])[0]
            ip = self._ip()
            if not limitador.permitido(ip):
                return self._enviar(429, "Muitas tentativas. Tente de novo em 15 minutos.".encode(), "text/plain; charset=utf-8")
            try:
                acao, sessao = contas.usar_ativacao(c, token)
            except contas.ErroConta as e:
                limitador.registrar(ip)
                return self._enviar(400, str(e).encode(), "text/plain; charset=utf-8")
            if acao == "cadastrar":
                return self._enviar(302, b"", "text/plain", [("Location", "/login?convite=" + quote(token))])
            return self._enviar(302, b"", "text/plain", [("Location", "/"), self._cookie(sessao, contas.DURACAO_SESSAO)])

        def _get(self):
            p = self.path.split("?")[0]
            if p == "/ativar":
                return self._ativar()
            if p in PUBLICOS:
                return self._arquivo("login.html" if p == "/login" else p.lstrip("/"))
            u = self._usuario()
            if not p.startswith("/api/"):
                if not u:
                    return self._enviar(302, b"", "text/plain", [("Location", "/login")])
                return self._arquivo("index.html" if p == "/" else p.lstrip("/"))
            if not u:
                return self._json({"erro": "faça login"}, 401)
            if p == "/api/eu":
                return self._json({"email": u["email"], "nome": u["nome"], "admin": bool(u["admin"])})
            if p == "/api/meta":
                return self._json({
                    "regioes": {k: v["nome"] for k, v in REGIOES.items()}, "ufs": UFS, "tipos": TIPOS,
                    "total": c.execute("SELECT COUNT(*) FROM imoveis WHERE ativo=1").fetchone()[0],
                    "ultima_coleta": c.execute("SELECT MAX(em) FROM coletas").fetchone()[0],
                    # quando cada banco trouxe imóveis pela última vez (Caixa: última planilha importada)
                    "atualizacao": {r[0]: r[1] for r in c.execute(
                        "SELECT fonte, MAX(em) FROM coletas WHERE total > 0 GROUP BY fonte")},
                    "agora": time.time(), "push": push.iniciar()})
            if p == "/api/filtros":
                return self._json(banco.listar_filtros(c, u["id"]))
            if p == "/api/alertas":
                return self._json(banco.listar_alertas(c, u["id"]))
            if p == "/api/convites":
                if not u["admin"]:
                    return self._json({"erro": "só o administrador pode fazer isso"}, 403)
                return self._json({"convites": contas.listar_convites(c), "base": self._base()})
            if p == "/api/clientes":
                if not u["admin"]:
                    return self._json({"erro": "só o administrador pode fazer isso"}, 403)
                return self._json(contas.listar_clientes(c))
            if p == "/api/status":
                return self._json(coleta.ESTADO)
            self._json({"erro": "não encontrado"}, 404)

        # ---------- POST / DELETE ----------
        def _protegido(self):
            # Pedidos de outros sites não conseguem mandar este cabeçalho sem pré-autorização (proteção CSRF).
            if self.headers.get("X-App") != "1":
                self._json({"erro": "pedido recusado"}, 403)
                return False
            return True

        def _post(self):
            if not self._protegido():
                return
            p = self.path.split("?")[0]
            try:
                if p == "/api/entrar":
                    ip = self._ip()
                    if not limitador.permitido(ip):
                        return self._json({"erro": "Muitas tentativas. Tente de novo em 15 minutos."}, 429)
                    d = self._corpo()
                    try:
                        token = contas.entrar(c, d.get("email", ""), d.get("senha", ""))
                    except contas.ErroConta as e:
                        limitador.registrar(ip)
                        return self._json({"erro": str(e)}, 400)
                    return self._json({"ok": True}, extras=[self._cookie(token, contas.DURACAO_SESSAO)])
                if p == "/api/cadastrar":
                    ip = self._ip()
                    if not limitador.permitido(ip):
                        return self._json({"erro": "Muitas tentativas. Tente de novo em 15 minutos."}, 429)
                    d = self._corpo()
                    try:
                        uid = contas.cadastrar(c, d.get("email", ""), d.get("nome", ""), d.get("senha", ""), d.get("convite", ""))
                    except contas.ErroConta as e:
                        limitador.registrar(ip)
                        return self._json({"erro": str(e)}, 400)
                    banco.preparar_usuario(c, uid)
                    token = contas.entrar(c, d["email"], d["senha"])
                    return self._json({"ok": True}, extras=[self._cookie(token, contas.DURACAO_SESSAO)])
                if p == "/api/sair":
                    contas.sair(c, self._token())
                    return self._json({"ok": True}, extras=[self._cookie("", 0)])

                u = self._usuario()
                if not u:
                    return self._json({"erro": "faça login"}, 401)
                if p == "/api/buscar":
                    d = self._corpo()
                    return self._json(banco.buscar(c, d.get("filtro"), min(int(d.get("limite", 60)), 200),
                                                   int(d.get("deslocamento", 0))))
                if p == "/api/resumo":
                    return self._json(banco.resumo(c, self._corpo().get("filtro")))
                if p == "/api/filtros":
                    d = self._corpo()
                    if not (d.get("nome") or "").strip():
                        return self._json({"erro": "dê um nome ao filtro"}, 400)
                    banco.salvar_filtro(c, u["id"], d["nome"], d.get("filtro") or {}, bool(d.get("padrao")), bool(d.get("alertar")))
                    return self._json({"ok": True})
                if p == "/api/alertas/lidas":
                    banco.marcar_lidos(c, u["id"])
                    return self._json({"ok": True})
                if p == "/api/push/inscrever":
                    push.inscrever(c, u["id"], self._corpo())
                    return self._json({"ok": True})
                if p == "/api/push/testar":
                    n = push.enviar(c, u["id"], "Notificações ativadas",
                                    "Você será avisado quando entrar um imóvel nos seus filtros.")
                    return self._json({"enviados": n})

                if not u["admin"]:
                    return self._json({"erro": "só o administrador pode fazer isso"}, 403)
                if p == "/api/importar":
                    try:
                        itens = caixa.ler_lista(self._bruto())
                    except ValueError as e:
                        return self._json({"erro": str(e)}, 400)
                    ufs = sorted({i["uf"] for i in itens})
                    inicio = time.time()
                    # primeira planilha de um estado não dispara alerta (tudo seria "novo")
                    ja_tinha = c.execute(f"SELECT 1 FROM imoveis WHERE fonte='caixa' AND uf IN ({','.join('?' * len(ufs))}) LIMIT 1",
                                         ufs).fetchone() if ufs else None
                    for uf in ufs:
                        banco.salvar_lista(c, "caixa", uf, [i for i in itens if i["uf"] == uf])
                    novos = banco.gerar_alertas(c, inicio) if ja_tinha else {}
                    push.avisar_novos(c, novos)
                    return self._json({"importados": len(itens), "ufs": ufs,
                                       "novos_alertas": sum(len(v) for v in novos.values())})
                if p == "/api/coletar":
                    return self._json({"iniciou": coleta.em_segundo_plano(c)})
                if p.startswith("/api/clientes/"):
                    try:
                        contas.atualizar_cliente(c, int(p.rsplit("/", 1)[1]), self._corpo())
                    except contas.ErroConta as e:
                        return self._json({"erro": str(e)}, 400)
                    return self._json({"ok": True})
                if p == "/api/convites":
                    d = self._corpo()
                    codigo = contas.criar_convite(c, u["id"], d.get("nome") or "", d.get("contato") or "")
                    return self._json({"codigo": codigo, "link": f"{self._base()}/login?convite={codigo}"})
            except (ValueError, json.JSONDecodeError) as e:
                return self._json({"erro": f"pedido inválido: {e}"}, 400)
            self._json({"erro": "não encontrado"}, 404)

        def _delete(self):
            if not self._protegido():
                return
            u = self._usuario()
            if not u:
                return self._json({"erro": "faça login"}, 401)
            if self.path.startswith("/api/convites/") and u["admin"]:
                contas.cancelar_convite(c, unquote(self.path[len("/api/convites/"):]))
                return self._json({"ok": True})
            if self.path.startswith("/api/filtros/"):
                banco.apagar_filtro(c, u["id"], unquote(self.path[len("/api/filtros/"):]))
                return self._json({"ok": True})
            self._json({"erro": "não encontrado"}, 404)

    return H


def servir(c, host=None, porta=None):
    host = host or os.environ.get("HOST", "127.0.0.1")
    porta = int(porta or os.environ.get("PORT", 8000))
    push.iniciar()
    srv = ThreadingHTTPServer((host, porta), criar(c))
    print(f"Painel em http://{'127.0.0.1' if host == '0.0.0.0' else host}:{porta}  (Ctrl+C para sair)", flush=True)
    srv.serve_forever()
