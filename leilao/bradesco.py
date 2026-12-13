"""Coletor do Bradesco: API pública da Vitrine Bradesco (imóveis de todos os leiloeiros parceiros)."""
import json
import re
import time
import urllib.error
import urllib.request

from .analise import analisar
from .texto import html_para_texto, normalizar

API = "https://api.vitrinebradesco.com.br/v1/auctions?page={pagina}&type=realstate"
LINK = "https://www.vitrinebradesco.com.br/auctions/{slug}"
CABECALHOS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "application/json",
              "Origin": "https://www.vitrinebradesco.com.br", "Referer": "https://www.vitrinebradesco.com.br/"}

TIPOS = {"APARTAMENTO": "Apartamento", "CASA": "Casa", "TERRENO": "Terreno", "LOTE": "Terreno",
         "IMOVEL RURAL": "Terreno", "SALA": "Comercial", "LOJA": "Comercial", "GALPAO": "Comercial",
         "PREDIO": "Comercial", "COMERCIAL": "Comercial"}


def _get(url, tentativas=5):
    for n in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=CABECALHOS), timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code not in (429, 502, 503, 504) or n == tentativas - 1:
                raise
            espera = int(e.headers.get("Retry-After") or 0) or 15 * (n + 1)
            time.sleep(min(espera, 120))


def converter(a: dict) -> dict:
    cat = normalizar(a.get("category"))
    tipo = next((v for k, v in TIPOS.items() if k in cat), "Outros")
    descricao = re.sub(r"\s+", " ", html_para_texto(a.get("description") or "")).strip()
    ana = analisar(descricao)
    leiloeiro = (a.get("auctioneer") or {}).get("name")
    modalidade = {"alienacao-fiduciaria": "Leilão (alienação fiduciária)", "convencional": "Leilão"}.get(
        a.get("realstate_auction_type"), "Leilão")
    return {
        "numero": a["guid"], "uf": (a.get("state") or "").upper(), "cidade": a.get("city"),
        "bairro": a.get("neighborhood"), "endereco": a.get("address") or a.get("name"),
        "preco": a.get("price"), "avaliacao": None, "desconto": None, "tipo": tipo,
        "descricao": descricao, "modalidade": modalidade + (f" · {leiloeiro}" if leiloeiro else ""),
        "link": LINK.format(slug=a["slug"]) if a.get("slug") else None,
        "data_leilao": (a.get("auction_date") or "")[:10] or None,
        "imagem": (a.get("images") or [None])[0],
        "detalhe_status": "ok",
        **ana,
    }


def baixar_lista(pausa=2.0, log=print) -> list[dict]:
    itens, pagina, total = [], 1, 1
    while pagina <= total:
        d = _get(API.format(pagina=pagina))
        total = d.get("total_pages") or 1
        itens += [converter(a) for a in d.get("data", []) if a.get("guid")]
        log(f"Bradesco: página {pagina}/{total}")
        pagina += 1
        time.sleep(pausa)
    return itens
