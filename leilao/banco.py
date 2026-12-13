"""Banco SQLite: imóveis, filtros salvos e busca."""
import json
import sqlite3
import time
from pathlib import Path

from .regioes import REGIOES, REGIOES_PADRAO
from .texto import normalizar

CAMINHO = Path(__file__).parent / "dados" / "leilao.db"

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
CREATE TABLE IF NOT EXISTS filtros (nome TEXT PRIMARY KEY, json TEXT, padrao INTEGER DEFAULT 0, alertar INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS alertas (filtro TEXT, imovel_id TEXT, em REAL, lido INTEGER DEFAULT 0,
  PRIMARY KEY (filtro, imovel_id));
CREATE TABLE IF NOT EXISTS coletas (em REAL, fonte TEXT, uf TEXT, total INTEGER, erro TEXT);
"""


def conectar(caminho=None) -> sqlite3.Connection:
    p = Path(caminho or CAMINHO)
    p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.executescript(ESQUEMA)
    if "alertar" not in {r[1] for r in c.execute("PRAGMA table_info(filtros)")}:
        c.execute("ALTER TABLE filtros ADD COLUMN alertar INTEGER DEFAULT 0")
    colunas = {r[1] for r in c.execute("PRAGMA table_info(imoveis)")}
    for col in ("data_leilao", "imagem"):
        if col not in colunas:
            c.execute(f"ALTER TABLE imoveis ADD COLUMN {col} TEXT")
    if not c.execute("SELECT 1 FROM filtros").fetchone():
        c.execute("INSERT INTO filtros (nome, json, padrao, alertar) VALUES (?,?,1,1)",
                  ("Minhas regiões — sem problemas", json.dumps(FILTRO_PADRAO)))
        c.commit()
    return c


CAMPOS_ANALISE = ("detalhe_status", "ocupacao", "condominio", "tributos", "financiamento", "fgts", "acao_judicial")


def salvar_lista(c, fonte: str, uf: str | None, itens: list[dict]):
    """Grava a lista de uma UF (ou da fonte inteira, se uf=None) e marca como inativos os que saíram dela."""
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


def _condicao_local(f: dict, args: list) -> str:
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


def buscar(c, f: dict, limite=60, deslocamento=0) -> dict:
    f = {**FILTRO_PADRAO, **(f or {})}
    args: list = []
    w = ["ativo=1", _condicao_local(f, args)]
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
    ordem = {"desconto": "desconto IS NULL, desconto DESC", "preco": "preco ASC", "preco_desc": "preco DESC",
             "novos": "primeiro_visto DESC", "data": "COALESCE(data_leilao,'9999') ASC"}.get(f.get("ordem"), "desconto IS NULL, desconto DESC")
    where = " AND ".join(w)
    total = c.execute(f"SELECT COUNT(*) FROM imoveis WHERE {where}", args).fetchone()[0]
    linhas = c.execute(f"SELECT * FROM imoveis WHERE {where} ORDER BY {ordem} LIMIT ? OFFSET ?",
                       [*args, limite, deslocamento]).fetchall()
    return {"total": total, "itens": [dict(l) for l in linhas]}


def gerar_alertas(c, desde: float) -> int:
    """Para cada filtro com alerta ligado, registra os imóveis que entraram a partir de `desde`."""
    novos = 0
    for r in c.execute("SELECT nome, json FROM filtros WHERE alertar=1").fetchall():
        f = dict(json.loads(r["json"]), _desde=desde)
        for i in buscar(c, f, limite=500)["itens"]:
            cur = c.execute("INSERT OR IGNORE INTO alertas VALUES (?,?,?,0)", (r["nome"], i["id"], time.time()))
            novos += cur.rowcount
    c.commit()
    return novos


def listar_alertas(c, limite=50) -> dict:
    linhas = c.execute("""SELECT a.filtro, a.em, a.lido, i.* FROM alertas a JOIN imoveis i ON i.id = a.imovel_id
                          ORDER BY a.em DESC LIMIT ?""", (limite,)).fetchall()
    nao_lidas = c.execute("SELECT COUNT(*) FROM alertas WHERE lido=0").fetchone()[0]
    return {"nao_lidas": nao_lidas, "itens": [dict(l) for l in linhas]}
