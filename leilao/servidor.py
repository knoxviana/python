"""Servidor web (só biblioteca padrão do Python)."""
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from . import banco, caixa, coleta
from .regioes import REGIOES, TIPOS, UFS

ESTATICO = Path(__file__).parent / "static"


def criar(c):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _json(self, obj, status=200):
            b = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def _corpo(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}")

        def do_GET(self):
            p = self.path.split("?")[0]
            if p == "/api/meta":
                ult = c.execute("SELECT MAX(em) FROM coletas").fetchone()[0]
                return self._json({
                    "regioes": {k: v["nome"] for k, v in REGIOES.items()}, "ufs": UFS, "tipos": TIPOS,
                    "total": c.execute("SELECT COUNT(*) FROM imoveis WHERE ativo=1").fetchone()[0],
                    "ultima_coleta": ult, "agora": time.time()})
            if p == "/api/filtros":
                return self._json([{"nome": r["nome"], "filtro": json.loads(r["json"]), "padrao": bool(r["padrao"]),
                                    "alertar": bool(r["alertar"])}
                                   for r in c.execute("SELECT * FROM filtros ORDER BY padrao DESC, nome")])
            if p == "/api/alertas":
                return self._json(banco.listar_alertas(c))
            if p == "/api/status":
                return self._json(coleta.ESTADO)
            arq = ESTATICO / ("index.html" if p == "/" else p.lstrip("/"))
            if arq.resolve().parent == ESTATICO.resolve() and arq.is_file():
                tipo = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".png": "image/png",
                        ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}.get(arq.suffix, "text/plain")
                b = arq.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", tipo + ("" if arq.suffix == ".png" else "; charset=utf-8"))
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                return self.wfile.write(b)
            self._json({"erro": "não encontrado"}, 404)

        def do_POST(self):
            p = self.path
            if p == "/api/buscar":
                d = self._corpo()
                return self._json(banco.buscar(c, d.get("filtro"), d.get("limite", 60), d.get("deslocamento", 0)))
            if p == "/api/filtros":
                d = self._corpo()
                if d.get("padrao"):
                    c.execute("UPDATE filtros SET padrao=0")
                c.execute("INSERT OR REPLACE INTO filtros (nome, json, padrao, alertar) VALUES (?,?,?,?)",
                          (d["nome"], json.dumps(d["filtro"]), int(bool(d.get("padrao"))), int(bool(d.get("alertar")))))
                c.commit()
                return self._json({"ok": True})
            if p == "/api/importar":
                n = int(self.headers.get("Content-Length") or 0)
                try:
                    itens = caixa.ler_lista(self.rfile.read(n))
                except ValueError as e:
                    return self._json({"erro": str(e)}, 400)
                ufs = sorted({i["uf"] for i in itens})
                inicio = time.time()
                ja_tinha = c.execute("SELECT 1 FROM imoveis WHERE fonte='caixa' LIMIT 1").fetchone()
                for uf in ufs:
                    banco.salvar_lista(c, "caixa", uf, [i for i in itens if i["uf"] == uf])
                novos = banco.gerar_alertas(c, inicio) if ja_tinha else 0
                return self._json({"importados": len(itens), "ufs": ufs, "novos_alertas": novos})
            if p == "/api/alertas/lidas":
                c.execute("UPDATE alertas SET lido=1")
                c.commit()
                return self._json({"ok": True})
            if p == "/api/coletar":
                d = self._corpo()
                return self._json({"iniciou": coleta.em_segundo_plano(c, ufs=d.get("ufs"))})
            self._json({"erro": "não encontrado"}, 404)

        def do_DELETE(self):
            if self.path.startswith("/api/filtros/"):
                c.execute("DELETE FROM filtros WHERE nome=?", (unquote(self.path[len("/api/filtros/"):]),))
                c.commit()
                return self._json({"ok": True})
            self._json({"erro": "não encontrado"}, 404)

    return H


def servir(c, host="127.0.0.1", porta=8000):
    srv = ThreadingHTTPServer((host, porta), criar(c))
    print(f"Painel em http://{host}:{porta}  (Ctrl+C para sair)", flush=True)
    srv.serve_forever()
