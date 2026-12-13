"""Coletor da Mega Leilões (leiloeira dos imóveis do Itaú, e de outros bancos).

Lista: https://www.megaleiloes.com.br/imoveis?comitente=itau&pagina=N (HTML com cards). O filtro do site não é
rigoroso (depois dos lotes do Itaú vêm outros bancos e leilões judiciais), por isso o card precisa ter o logo do banco.
Detalhe: página do lote; só o bloco "Descrição" é analisado (o resto é o edital geral, com outros lotes).
"""
import html as html_lib
import re
import time
import urllib.error
import urllib.request
from datetime import datetime

from .analise import analisar
from .texto import html_para_texto, numero_br

LISTA = "https://www.megaleiloes.com.br/imoveis?comitente={comitente}&pagina={pagina}"
CABECALHOS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
              "Accept-Language": "pt-BR,pt;q=0.9"}
TIPOS = {"apartamentos": "Apartamento", "casas": "Casa", "terrenos-e-lotes": "Terreno", "terrenos": "Terreno",
         "rurais": "Terreno", "imoveis-rurais": "Terreno", "comerciais": "Comercial", "imoveis-comerciais": "Comercial",
         "galpoes": "Comercial", "salas-comerciais": "Comercial", "lojas": "Comercial", "predios": "Comercial"}
# Regra do edital do Itaú: não aceita FGTS nem financiamento (só à vista).
REGRAS_COMITENTE = {"itau": {"financiamento": "nao", "fgts": "nao"}}


def baixar(url: str, tentativas=4) -> str:
    for n in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=CABECALHOS), timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code not in (429, 502, 503, 504) or n == tentativas - 1:
                raise
            time.sleep(min(int(e.headers.get("Retry-After") or 0) or 15 * (n + 1), 120))
    raise RuntimeError("inalcançável")


def _txt(pad, s):
    m = re.search(pad, s, re.S)
    return html_lib.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).strip() if m else None


def _data(s):
    try:
        return datetime.strptime(s, "%d/%m/%Y").date()
    except (TypeError, ValueError):
        return None


def ler_cards(pagina_html: str, comitente="itau") -> tuple[list[dict], int]:
    """Devolve (imóveis da página, total de páginas). Só cards abertos com o logo do comitente."""
    total = int(_txt(r'Página <b>\d+</b> de <b>(\d+)</b>', pagina_html) or 1)
    hoje = datetime.now().date()
    itens = []
    for bloco in re.split(r'<div class="col-sm-6 col-md-4 col-lg-3" data-key="', pagina_html)[1:]:
        numero = bloco.split('"', 1)[0]
        # só lotes do comitente (logo do banco) que estão abertos ou "em breve"; a lista mistura outros bancos e judiciais
        if f"leilao-banco-{comitente}" not in bloco or not re.search(r'class="card (open|waiting)', bloco[:400]):
            continue
        link = re.search(r'class="card-title" href="([^"?]+)', bloco)
        if not link:
            continue
        link = link.group(1)
        titulo = _txt(r'class="card-title"[^>]*>(.*?)</a>', bloco) or ""
        local = _txt(r'class="card-locality"[^>]*>(.*?)</a>', bloco) or ""
        cidade, _, uf = local.rpartition(",")
        partes = [p.strip() for p in titulo.split(" - ")]
        bairro = partes[-3] if len(partes) >= 4 else None
        seg = re.search(r"/imoveis/([^/]+)/", link)
        tipo = TIPOS.get(seg.group(1), "Outros") if seg else "Outros"
        pracas = re.findall(r'<b>(?:(\d)ª Praça|Data):</b>\s*(\d{2}/\d{2}/\d{4})[^<]*</span>\s*<span class="card-instance-value">([^<]+)', bloco)
        proxima = next(((n, d, v) for n, d, v in pracas if (_data(d) or hoje) >= hoje), pracas[-1] if pracas else None)
        area = re.search(r"([\d.,]+)\s*m²", titulo)
        vagas = re.search(r"\((\d+)\s*vagas?\)", titulo)
        modalidade = "Mega Leilões"
        if proxima and proxima[0]:
            modalidade += f" · {proxima[0]}ª praça"
        if len(pracas) == 2:
            modalidade += f" (2ª praça {pracas[1][2].strip()})"
        itens.append({
            "numero": f"mega-{numero}", "uf": uf.strip().upper(), "cidade": cidade.strip(), "bairro": bairro,
            "endereco": titulo, "preco": numero_br(_txt(r'class="card-price">(.*?)</div>', bloco)),
            "avaliacao": None, "desconto": None, "tipo": tipo, "descricao": titulo, "modalidade": modalidade,
            "link": link, "imagem": (re.search(r'data-bg="([^"]+)"', bloco) or [None, None])[1],
            "data_leilao": _data(proxima[1]).isoformat() if proxima and _data(proxima[1]) else None,
            "area_privativa": numero_br(area.group(1)) if area else None,
            "vagas": int(vagas.group(1)) if vagas else None,
            **REGRAS_COMITENTE.get(comitente, {}),
        })
    return itens, total


def baixar_lista(comitente="itau", pausa=1.5, log=print) -> list[dict]:
    itens, pagina, total = [], 1, 1
    while pagina <= total:
        novos, total = ler_cards(baixar(LISTA.format(comitente=comitente, pagina=pagina)), comitente)
        itens += novos
        log(f"Itaú (Mega Leilões): página {pagina}/{total}")
        pagina += 1
        time.sleep(pausa)
    vistos, unicos = set(), []
    for i in itens:  # o mesmo lote pode aparecer em destaque e na lista
        if i["numero"] not in vistos:
            vistos.add(i["numero"])
            unicos.append(i)
    return unicos


def descricao_do_lote(pagina_html: str) -> str:
    m = re.search(r'id="tab-description"[^>]*>(.*?)<div id="tab-payment-condition"', pagina_html, re.S)
    return re.sub(r"\s+", " ", html_para_texto(m.group(1))).strip() if m else ""


def analisar_detalhe(pagina_html: str) -> tuple[dict, str | None, str]:
    desc = descricao_do_lote(pagina_html)
    ana = analisar(desc)
    edital = re.search(r'href="([^"]+\.pdf)"', pagina_html)
    return ana, (edital.group(1) if edital else None), desc
