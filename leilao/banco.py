"""Banco SQLite: imóveis, filtros salvos (por usuário), alertas e busca."""
import json
import os
import sqlite3
import threading
import time
from pathlib import Path

from .regioes import REGIOES, REGIOES_PADRAO
from .texto import normalizar

CAMINHO = Path(os.environ.get("DADOS_DIR") or Path(__file__).parent / "dados") / "leilao.db"
TRAVA = threading.RLock()  # uma conexão compartilhada: serializa o acesso entre threads
NOME_FILTRO_PADRAO = "Minhas regiões — sem problemas"

FILTRO_PADRAO = {
    "regioes": REGIOES_PADRAO, "todo_brasil": False, "fontes": [], "ufs": [], "cidade": "", "texto": "",
    "tipos": [], "preco_min": None, "preco_max": None, "desconto_min": None,
    "excluir_ocupado": True, "excluir_condominio_ilimitado": True, "excluir_tributos_comprador": False,
    "excluir_acao_judicial": True, "exigir_financiamento": False, "exigir_fgts": False,
    "somente_analisados": False, "novos_dias": None, "ordem": "desconto",
}

ESQUEMA = """
CREATE TABLE IF NOT EXISTS imoveis (
  id TEXT PRIMARY KEY, fonte TEXT, numero TEXT, uf TEXT, cidade TEXT, cidade_norm TEXT,
  bairro TEXT, bairro_norm TEXT, endereco TEXT, preco REAL, avaliacao REAL, desconto REAL,
  tipo TEXT, descricao TEXT, modalidade TEXT, link TEXT, area_total REAL, area_privativa REAL,
  area_terreno REAL, quartos INTEGER, vagas INTEGER,
  ocupacao TEXT, condominio TEXT, tributos TEXT, financiamento TEXT, fgts TEXT, acao_judicial INTEGER,
  detalhe_status TEXT, detalhe_em REAL, edital TEXT, data_leilao TEXT, imagem TEXT,
  primeiro_visto REAL, ultimo_visto REAL, ativo INTEGER DEFAULT 1
);
CREATE INDEX IF NOT EXISTS ix_loc ON imoveis(uf, cidade_norm);
CREATE TABLE IF NOT EXISTS coletas (em REAL, fonte TEXT, uf TEXT, total INTEGER, erro TEXT);
"""

ESQUEMA_USUARIO = """
CREATE TABLE IF NOT EXISTS filtros (id INTEGER PRIMARY KEY, usuario_id INTEGER, nome TEXT, json TEXT,
  padrao INTEGER DEFAULT 0, alertar INTEGER DEFAULT 0, UNIQUE (usuario_id, nome));
CREATE TABLE IF NOT EXISTS alertas (filtro_id INTEGER, usuario_id INTEGER, imovel_id TEXT, em REAL,
  lido INTEGER DEFAULT 0, PRIMARY KEY (filtro_id, imovel_id));
"""


def _migrar(c):
    """Bancos da versão sem contas: filtros sem dono passam para o primeiro usuário que se cadastrar."""
    cols = {r[1] for r in c.execute("PRAGMA table_info(filtros)")}
    if cols and "usuario_id" not in cols:
        c.execute("ALTER TABLE filtros RENAME TO filtros_v1")
        c.executescript(ESQUEMA_USUARIO.split(";")[0] + ";")
        c.execute("INSERT INTO filtros (usuario_id, nome, json, padrao, alertar) "
                  "SELECT NULL, nome, json, padrao, COALESCE(alertar, 0) FROM filtros_v1")
        c.execute("DROP TABLE filtros_v1")
    cols = {r[1] for r in c.execute("PRAGMA table_info(alertas)")}
    if cols and "filtro_id" not in cols:
        c.execute("DROP TABLE alertas")
    c.executescript(ESQUEMA_USUARIO)
    c.commit()


def conectar(caminho=None) -> sqlite3.Connection:
    p = Path(caminho or CAMINHO)
    p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p, check_same_thread=False)
    c.row_factory = sqlite3.Row
    from . import geo
    c.create_function("geo_dist", 4, geo.distancia, deterministic=True)
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(ESQUEMA)
    _migrar(c)
    from . import contas
    contas.preparar(c)
    colunas = {r[1] for r in c.execute("PRAGMA table_info(imoveis)")}
    for col in ("data_leilao", "imagem"):
        if col not in colunas:
            c.execute(f"ALTER TABLE imoveis ADD COLUMN {col} TEXT")
    c.commit()
    return c


def preparar_usuario(c, usuario_id: int):
    """Usuário novo: assume filtros sem dono (versão antiga) ou ganha o filtro padrão com alerta ligado."""
    c.execute("UPDATE filtros SET usuario_id=? WHERE usuario_id IS NULL", (usuario_id,))
    if not c.execute("SELECT 1 FROM filtros WHERE usuario_id=?", (usuario_id,)).fetchone():
        c.execute("INSERT INTO filtros (usuario_id, nome, json, padrao, alertar) VALUES (?,?,?,1,1)",
                  (usuario_id, NOME_FILTRO_PADRAO, json.dumps(FILTRO_PADRAO)))
    c.commit()


def listar_filtros(c, usuario_id: int) -> list[dict]:
    return [{"id": r["id"], "nome": r["nome"], "filtro": json.loads(r["json"]), "padrao": bool(r["padrao"]),
             "alertar": bool(r["alertar"])}
            for r in c.execute("SELECT * FROM filtros WHERE usuario_id=? ORDER BY padrao DESC, nome", (usuario_id,))]


def salvar_filtro(c, usuario_id: int, nome: str, filtro: dict, padrao: bool, alertar: bool):
    nome = nome.strip()[:80]
    if padrao:
        c.execute("UPDATE filtros SET padrao=0 WHERE usuario_id=?", (usuario_id,))
    c.execute("""INSERT INTO filtros (usuario_id, nome, json, padrao, alertar) VALUES (?,?,?,?,?)
                 ON CONFLICT (usuario_id, nome) DO UPDATE SET json=excluded.json, padrao=excluded.padrao,
                 alertar=excluded.alertar""", (usuario_id, nome, json.dumps(filtro), int(padrao), int(alertar)))
    c.commit()


def apagar_filtro(c, usuario_id: int, nome: str):
    ids = [r[0] for r in c.execute("SELECT id FROM filtros WHERE usuario_id=? AND nome=?", (usuario_id, nome))]
    for i in ids:
        c.execute("DELETE FROM alertas WHERE filtro_id=?", (i,))
        c.execute("DELETE FROM filtros WHERE id=?", (i,))
    c.commit()


CAMPOS_ANALISE = ("detalhe_status", "ocupacao", "condominio", "tributos", "financiamento", "fgts", "acao_judicial")


def salvar_lista(c, fonte: str, uf: str | None, itens: list[dict], prefixo: str | None = None):
    """Grava a lista de uma UF (ou da fonte inteira, se uf=None) e marca como inativos os que saíram dela.
    Com prefixo (ex.: "zuk-"), só os imóveis daquela origem da fonte são considerados (o Itaú vem de três leiloeiras)."""
    agora = time.time()
    ids = []
    for it in itens:
        it = dict(it, fonte=fonte, id=f"{fonte}:{it['numero']}",
                  cidade_norm=normalizar(it.get("cidade")), bairro_norm=normalizar(it.get("bairro")))
        ids.append(it["id"])
        existe = c.execute("SELECT 1 FROM imoveis WHERE id=?", (it["id"],)).fetchone()
        cols = [k for k in it if k not in CAMPOS_ANALISE or it[k] is not None]
        if existe:
            c.execute(f"UPDATE imoveis SET {', '.join(f'{k}=?' for k in cols)}, ultimo_visto=?, ativo=1 WHERE id=?",
                      [it[k] for k in cols] + [agora, it["id"]])
        else:
            c.execute(f"INSERT INTO imoveis ({', '.join(cols)}, primeiro_visto, ultimo_visto, ativo) "
                      f"VALUES ({', '.join('?' * len(cols))}, ?, ?, 1)", [it[k] for k in cols] + [agora, agora])
    if ids:
        filtro_uf, args_uf = ("AND uf=?", [uf]) if uf else ("", [])
        if prefixo:
            filtro_uf, args_uf = filtro_uf + " AND id LIKE ?", args_uf + [f"{fonte}:{prefixo}%"]
        c.execute(f"UPDATE imoveis SET ativo=0 WHERE fonte=? {filtro_uf} AND id NOT IN ({','.join('?' * len(ids))})",
                  [fonte, *args_uf, *ids])
    c.execute("INSERT INTO coletas VALUES (?,?,?,?,NULL)", (agora, fonte, uf, len(itens)))
    c.commit()


def salvar_analise(c, id_: str, analise: dict, status: str, edital: str | None = None):
    sets = {k: v for k, v in analise.items() if v is not None}
    sets.update(detalhe_status=status, detalhe_em=time.time())
    if edital:
        sets["edital"] = edital
    c.execute(f"UPDATE imoveis SET {', '.join(f'{k}=?' for k in sets)} WHERE id=?", [*sets.values(), id_])
    c.commit()


def _perto(f: dict):
    p = f.get("perto") or {}
    try:
        return float(p["lat"]), float(p["lon"]), float(p["km"])
    except (KeyError, TypeError, ValueError):
        return None


def _condicao_local(f: dict, args: list) -> str:
    perto = _perto(f)
    if perto:  # "perto de mim": o raio substitui as regiões
        args.extend(perto)
        return "geo_dist(uf, cidade_norm, ?, ?) <= ?"
    if f.get("todo_brasil"):
        return "1=1"
    partes = []
    for chave in f.get("regioes") or []:
        r = REGIOES.get(chave)
        if not r:
            continue
        p = ["uf=?"]
        args.append(r["uf"])
        if r.get("cidades"):
            p.append(f"cidade_norm IN ({','.join('?' * len(r['cidades']))})")
            args.extend(r["cidades"])
        if r.get("bairros"):
            p.append("(" + " OR ".join("bairro_norm LIKE ?" for _ in r["bairros"]) + ")")
            args.extend(f"%{b}%" for b in r["bairros"])
        partes.append("(" + " AND ".join(p) + ")")
    for uf in f.get("ufs") or []:
        partes.append("uf=?")
        args.append(uf)
    return "(" + " OR ".join(partes) + ")" if partes else "1=0"


def _onde(f: dict, args: list, com_selecao=True) -> str:
    w = ["ativo=1", _condicao_local(f, args)]
    if com_selecao and f.get("so_uf"):  # clique no resumo por estado/cidade da tela principal
        w.append("uf=?")
        args.append(f["so_uf"])
        if f.get("so_cidade"):
            w.append("cidade_norm=?")
            args.append(normalizar(f["so_cidade"]))
    if f.get("cidade"):
        w.append("(cidade_norm LIKE ? OR bairro_norm LIKE ?)")
        args += [f"%{normalizar(f['cidade'])}%"] * 2
    if f.get("texto"):
        w.append("(endereco LIKE ? OR descricao LIKE ?)")
        args += [f"%{f['texto']}%"] * 2
    if f.get("fontes"):
        w.append(f"fonte IN ({','.join('?' * len(f['fontes']))})")
        args += f["fontes"]
    if f.get("tipos"):
        w.append(f"tipo IN ({','.join('?' * len(f['tipos']))})")
        args += f["tipos"]
    for campo, op in (("preco_min", "preco>=?"), ("preco_max", "preco<=?"), ("desconto_min", "desconto>=?")):
        if f.get(campo) not in (None, ""):
            w.append(op)
            args.append(float(f[campo]))
    if f.get("excluir_ocupado"):
        w.append("COALESCE(ocupacao,'')<>'ocupado'")
    if f.get("excluir_condominio_ilimitado"):
        w.append("COALESCE(condominio,'')<>'comprador'")
    if f.get("excluir_tributos_comprador"):
        w.append("COALESCE(tributos,'') NOT IN ('comprador','comprador_limitado')")
    if f.get("excluir_acao_judicial"):
        w.append("COALESCE(acao_judicial,0)=0")
    if f.get("exigir_financiamento"):
        w.append("financiamento='sim'")
    if f.get("exigir_fgts"):
        w.append("fgts='sim'")
    if f.get("somente_analisados"):
        w.append("detalhe_status='ok'")
    if f.get("_desde"):
        w.append("primeiro_visto>=?")
        args.append(float(f["_desde"]))
    if f.get("novos_dias"):
        w.append("primeiro_visto>=?")
        args.append(time.time() - float(f["novos_dias"]) * 86400)
    return " AND ".join(w)


def buscar(c, f: dict, limite=60, deslocamento=0) -> dict:
    f = {**FILTRO_PADRAO, **(f or {})}
    args: list = []
    where = _onde(f, args)
    perto = _perto(f)
    ordem = {"desconto": "desconto IS NULL, desconto DESC", "preco": "preco ASC", "preco_desc": "preco DESC",
             "novos": "primeiro_visto DESC", "data": "COALESCE(data_leilao,'9999') ASC",
             "distancia": "distancia_km IS NULL, distancia_km ASC"}.get(f.get("ordem"), "desconto IS NULL, desconto DESC")
    if ordem.startswith("distancia") and not perto:
        ordem = "desconto IS NULL, desconto DESC"
    distancia, args_dist = ("geo_dist(uf, cidade_norm, ?, ?)", list(perto[:2])) if perto else ("NULL", [])
    total = c.execute(f"SELECT COUNT(*) FROM imoveis WHERE {where}", args).fetchone()[0]
    linhas = c.execute(f"SELECT *, {distancia} AS distancia_km FROM imoveis WHERE {where} ORDER BY {ordem} LIMIT ? OFFSET ?",
                       [*args_dist, *args, limite, deslocamento]).fetchall()
    return {"total": total, "itens": [dict(l) for l in linhas]}


def resumo(c, f: dict) -> list[dict]:
    """Quantos imóveis o filtro traz em cada estado e cidade (para a tela principal abrir por região)."""
    f = {**FILTRO_PADRAO, **(f or {})}
    args: list = []
    where = _onde(f, args, com_selecao=False)
    estados: dict = {}
    for r in c.execute(f"""SELECT uf, cidade_norm, MAX(cidade) AS cidade, COUNT(*) AS n FROM imoveis WHERE {where}
                           GROUP BY uf, cidade_norm ORDER BY n DESC, cidade""", args):
        e = estados.setdefault(r["uf"], {"uf": r["uf"], "total": 0, "cidades": []})
        e["total"] += r["n"]
        e["cidades"].append({"cidade": (r["cidade"] or "").title() if (r["cidade"] or "").isupper() else r["cidade"],
                             "cidade_norm": r["cidade_norm"], "total": r["n"]})
    return sorted(estados.values(), key=lambda e: -e["total"])





def gerar_alertas(c, desde: float) -> dict[int, list[dict]]:
    """Para cada filtro com alerta ligado, registra os imóveis que entraram a partir de `desde`.
    Devolve {usuario_id: [{"filtro": nome, **imovel}, ...]} só com os alertas criados agora."""
    novos: dict[int, list[dict]] = {}
    # quem está bloqueado não recebe alerta
    for r in c.execute("""SELECT id, usuario_id, nome, json FROM filtros WHERE alertar=1 AND usuario_id IN
                          (SELECT id FROM usuarios WHERE COALESCE(bloqueado, 0) = 0)""").fetchall():
        f = dict(json.loads(r["json"]), _desde=desde)
        for i in buscar(c, f, limite=500)["itens"]:
            cur = c.execute("INSERT OR IGNORE INTO alertas VALUES (?,?,?,?,0)", (r["id"], r["usuario_id"], i["id"], time.time()))
            if cur.rowcount:
                novos.setdefault(r["usuario_id"], []).append(dict(i, filtro=r["nome"]))
    c.commit()
    return novos


def listar_alertas(c, usuario_id: int, limite=50) -> dict:
    linhas = c.execute("""SELECT f.nome AS filtro, a.em, a.lido, i.* FROM alertas a
                          JOIN imoveis i ON i.id = a.imovel_id JOIN filtros f ON f.id = a.filtro_id
                          WHERE a.usuario_id=? ORDER BY a.em DESC LIMIT ?""", (usuario_id, limite)).fetchall()
    nao_lidas = c.execute("SELECT COUNT(*) FROM alertas WHERE usuario_id=? AND lido=0", (usuario_id,)).fetchone()[0]
    return {"nao_lidas": nao_lidas, "itens": [dict(l) for l in linhas]}


def marcar_lidos(c, usuario_id: int):
    c.execute("UPDATE alertas SET lido=1 WHERE usuario_id=?", (usuario_id,))
    c.commit()
