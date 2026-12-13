"""Coletor da Caixa: lista pública por estado (CSV) e página de detalhe de cada imóvel."""
import csv
import io
import re
import urllib.request

from .analise import analisar, ler_descricao
from .texto import html_para_texto, normalizar, numero_br

URL_LISTA = "https://venda-imoveis.caixa.gov.br/listaweb/Lista_imoveis_{uf}.csv"
CABECALHOS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "*/*"}


def baixar(url: str, timeout=60) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=CABECALHOS), timeout=timeout) as r:
        return r.read()


def _decodificar(b: bytes) -> str:
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("latin-1")


def _coluna(nome: str) -> str | None:
    n = normalizar(nome)
    for chave, campo in (("AVALIACAO", "avaliacao"), ("PRECO", "preco"), ("DESCONTO", "desconto"),
                         ("FINANCIAMENTO", "financiamento"), ("DESCRICAO", "descricao"),
                         ("MODALIDADE", "modalidade"), ("LINK", "link"), ("ENDERECO", "endereco"),
                         ("BAIRRO", "bairro"), ("CIDADE", "cidade"), ("IMOVEL", "numero")):
        if chave in n:
            return campo
    return "uf" if n == "UF" else None


def ler_lista(conteudo: bytes | str) -> list[dict]:
    texto = conteudo if isinstance(conteudo, str) else _decodificar(conteudo)
    linhas = list(csv.reader(io.StringIO(texto), delimiter=";"))
    i = next((k for k, l in enumerate(linhas) if {"UF", "CIDADE"} <= {normalizar(x) for x in l}), None)
    if i is None:
        raise ValueError("Cabeçalho da lista da Caixa não encontrado (o formato mudou ou veio uma página de bloqueio).")
    mapa = [_coluna(h) for h in linhas[i]]
    itens = []
    for l in linhas[i + 1:]:
        reg = {campo: (v or "").strip() for campo, v in zip(mapa, l) if campo}
        if not reg.get("numero") or not reg.get("uf"):
            continue
        it = {
            "numero": re.sub(r"\D", "", reg["numero"]) or reg["numero"],
            "uf": reg["uf"].upper(), "cidade": reg.get("cidade"), "bairro": reg.get("bairro"),
            "endereco": reg.get("endereco"), "preco": numero_br(reg.get("preco")),
            "avaliacao": numero_br(reg.get("avaliacao")), "desconto": numero_br(reg.get("desconto")),
            "descricao": reg.get("descricao"), "modalidade": reg.get("modalidade"), "link": reg.get("link"),
        }
        it.update(ler_descricao(it["descricao"]))
        fin = normalizar(reg.get("financiamento"))
        it["financiamento"] = "sim" if fin.startswith("SIM") else "nao" if fin.startswith("NAO") else None
        ana = analisar(it["descricao"] or "")
        it["ocupacao"] = ana["ocupacao"]
        itens.append(it)
    return itens


def baixar_lista(uf: str) -> list[dict]:
    return ler_lista(baixar(URL_LISTA.format(uf=uf)))


def analisar_detalhe(conteudo: bytes | str) -> tuple[dict, str | None]:
    h = conteudo if isinstance(conteudo, str) else _decodificar(conteudo)
    m = re.search(r"""(?i)["']([^"']+\.pdf)["']""", h)
    edital = m.group(1) if m else None
    if edital and edital.startswith("/"):
        edital = "https://venda-imoveis.caixa.gov.br" + edital
    return analisar(html_para_texto(h)), edital
