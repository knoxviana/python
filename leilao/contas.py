"""Contas de usuário: cadastro por convite, senha com hash, sessões por cookie."""
import hashlib
import hmac
import os
import secrets
import time

DURACAO_SESSAO = 60 * 86400  # 60 dias

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (id INTEGER PRIMARY KEY, email TEXT UNIQUE, nome TEXT, senha TEXT,
  admin INTEGER DEFAULT 0, criado_em REAL);
CREATE TABLE IF NOT EXISTS sessoes (token_hash TEXT PRIMARY KEY, usuario_id INTEGER, expira REAL);
CREATE TABLE IF NOT EXISTS push (endpoint TEXT PRIMARY KEY, usuario_id INTEGER, dados TEXT, criado_em REAL);
CREATE TABLE IF NOT EXISTS convites (codigo TEXT PRIMARY KEY, nome TEXT, contato TEXT, criado_por INTEGER,
  criado_em REAL, expira REAL, usado_por INTEGER, usado_em REAL);
"""
VALIDADE_CONVITE = 14 * 86400  # 14 dias


def preparar(c):
    c.executescript(ESQUEMA)
    c.commit()


def _hash_senha(senha: str, sal: bytes | None = None) -> str:
    sal = sal or os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", senha.encode(), sal, 240_000)
    return f"pbkdf2${sal.hex()}${h.hex()}"


def _confere(senha: str, guardado: str) -> bool:
    try:
        _, sal, h = guardado.split("$")
    except ValueError:
        return False
    return hmac.compare_digest(_hash_senha(senha, bytes.fromhex(sal)).split("$")[2], h)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class ErroConta(Exception):
    pass


def cadastrar(c, email: str, nome: str, senha: str, convite: str) -> int:
    """A primeira conta (administrador) entra com o CODIGO_CONVITE do servidor (ou sem código, se ele não existir).
    Depois disso, cada pessoa precisa de um convite individual, gerado pelo administrador, que vale uma vez só."""
    mestre = os.environ.get("CODIGO_CONVITE", "")
    primeiro = not c.execute("SELECT 1 FROM usuarios").fetchone()
    convite = convite.strip()
    individual = None
    if primeiro:
        if mestre and not hmac.compare_digest(convite.encode(), mestre.encode()):
            raise ErroConta("Código de convite inválido.")
    else:
        individual = c.execute("SELECT codigo, usado_por, expira FROM convites WHERE codigo=?", (convite,)).fetchone()
        if not individual:
            raise ErroConta("Código de convite inválido. Peça um convite ao administrador.")
        if individual["usado_por"]:
            raise ErroConta("Este convite já foi usado. Peça um novo ao administrador.")
        if individual["expira"] < time.time():
            raise ErroConta("Este convite venceu. Peça um novo ao administrador.")
    email = email.strip().lower()
    if "@" not in email or len(email) > 200:
        raise ErroConta("E-mail inválido.")
    if len(senha) < 8:
        raise ErroConta("A senha precisa ter pelo menos 8 caracteres.")
    if c.execute("SELECT 1 FROM usuarios WHERE email=?", (email,)).fetchone():
        raise ErroConta("Já existe uma conta com este e-mail.")
    cur = c.execute("INSERT INTO usuarios (email, nome, senha, admin, criado_em) VALUES (?,?,?,?,?)",
                    (email, nome.strip()[:80], _hash_senha(senha), int(primeiro), time.time()))
    if individual:
        c.execute("UPDATE convites SET usado_por=?, usado_em=? WHERE codigo=?", (cur.lastrowid, time.time(), convite))
    c.commit()
    return cur.lastrowid


def criar_convite(c, admin_id: int, nome: str = "", contato: str = "") -> str:
    """Convite individual (uso único, vale VALIDADE_CONVITE). Depois o link de pagamento vai chamar isto sozinho."""
    codigo = secrets.token_urlsafe(9)
    agora = time.time()
    c.execute("INSERT INTO convites (codigo, nome, contato, criado_por, criado_em, expira) VALUES (?,?,?,?,?,?)",
              (codigo, nome.strip()[:80], contato.strip()[:120], admin_id, agora, agora + VALIDADE_CONVITE))
    c.commit()
    return codigo


def listar_convites(c) -> list[dict]:
    agora = time.time()
    lista = []
    for r in c.execute("""SELECT v.*, u.email AS usado_email FROM convites v LEFT JOIN usuarios u ON u.id = v.usado_por
                          ORDER BY v.criado_em DESC LIMIT 200"""):
        d = dict(r)
        d["situacao"] = "usado" if d["usado_por"] else "vencido" if d["expira"] < agora else "aguardando"
        lista.append(d)
    return lista


def cancelar_convite(c, codigo: str):
    c.execute("DELETE FROM convites WHERE codigo=? AND usado_por IS NULL", (codigo,))
    c.commit()


def entrar(c, email: str, senha: str) -> str:
    u = c.execute("SELECT id, senha FROM usuarios WHERE email=?", (email.strip().lower(),)).fetchone()
    if not u or not _confere(senha, u["senha"]):
        raise ErroConta("E-mail ou senha incorretos.")
    token = secrets.token_urlsafe(32)
    c.execute("INSERT INTO sessoes VALUES (?,?,?)", (_token_hash(token), u["id"], time.time() + DURACAO_SESSAO))
    c.execute("DELETE FROM sessoes WHERE expira < ?", (time.time(),))
    c.commit()
    return token


def usuario_da_sessao(c, token: str | None):
    if not token:
        return None
    return c.execute("""SELECT u.id, u.email, u.nome, u.admin FROM sessoes s JOIN usuarios u ON u.id = s.usuario_id
                        WHERE s.token_hash=? AND s.expira > ?""", (_token_hash(token), time.time())).fetchone()


def sair(c, token: str | None):
    if token:
        c.execute("DELETE FROM sessoes WHERE token_hash=?", (_token_hash(token),))
        c.commit()


class Limitador:
    """Limita tentativas de login por IP (proteção simples contra força bruta)."""

    def __init__(self, maximo=10, janela=900):
        self.maximo, self.janela, self.tentativas = maximo, janela, {}

    def permitido(self, ip: str) -> bool:
        agora = time.time()
        lista = [t for t in self.tentativas.get(ip, []) if agora - t < self.janela]
        self.tentativas[ip] = lista
        return len(lista) < self.maximo

    def registrar(self, ip: str):
        self.tentativas.setdefault(ip, []).append(time.time())
