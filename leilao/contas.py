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
"""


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
    esperado = os.environ.get("CODIGO_CONVITE", "")
    primeiro = not c.execute("SELECT 1 FROM usuarios").fetchone()
    # Sem CODIGO_CONVITE configurado, só a primeira conta (o administrador) pode ser criada.
    if esperado:
        if not hmac.compare_digest(convite.strip().encode(), esperado.encode()):
            raise ErroConta("Código de convite inválido.")
    elif not primeiro:
        raise ErroConta("Cadastro fechado. Peça um convite ao administrador.")
    email = email.strip().lower()
    if "@" not in email or len(email) > 200:
        raise ErroConta("E-mail inválido.")
    if len(senha) < 8:
        raise ErroConta("A senha precisa ter pelo menos 8 caracteres.")
    if c.execute("SELECT 1 FROM usuarios WHERE email=?", (email,)).fetchone():
        raise ErroConta("Já existe uma conta com este e-mail.")
    cur = c.execute("INSERT INTO usuarios (email, nome, senha, admin, criado_em) VALUES (?,?,?,?,?)",
                    (email, nome.strip()[:80], _hash_senha(senha), int(primeiro), time.time()))
    c.commit()
    return cur.lastrowid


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
