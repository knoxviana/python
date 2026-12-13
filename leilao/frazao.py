"""Coletor da Frazão Leilões (leiloeira de parte dos imóveis do Itaú, e de outros bancos).

Lista: a página https://www.frazaoleiloes.com.br/itau/leiloes carrega os lotes por script, de
/Sale/LotListSearch?start=N&limit=M&comitenteSlug=itau&loteAtivo=true (HTML com cards, total no atributo total="").
Só entram os lotes "Liberado para lance" (os sustados e retirados ficam de fora).
Detalhe: página do lote; analisa o bloco "Informações sobre o Lote" (descrição e observações).
"""
import html as html_lib
import re
import time
from datetime import datetime

from .analise import analisar
from .mega import REGRAS_COMITENTE, baixar
from .texto import html_para_texto, numero_br

SITE = "https://www.frazaoleiloes.com.br"
LISTA = SITE + "/Sale/LotListSearch?start={inicio}&limit={limite}&comitenteSlug={comitente}&loteAtivo=true"
TIPOS = {"Casa": "Casa", "Apartamento": "Apartamento", "Terreno": "Terreno", "Comercial": "Comercial", "Rural": "Terreno"}


def _limpo(s):
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _data(s):
    try:
        return datetime.strptime(s, "%d/%m/%Y").date()
    except (TypeError, ValueError):
        return None


def _local(titulo):
    """'Casa no Jardim Vista Bela, Goiânia GO' -> (bairro, cidade, uf)."""
    m = re.match(r"^.*? (?:no|na|nos|nas|em) (.+?),+ (.+?),? ([A-Z]{2})$", titulo.strip())
    if m:
        return m.group(1).strip(), m.group(2).strip(" ,"), m.group(3)
    m = re.match(r"^.*? em (.+?)/([A-Z]{2})$", titulo.strip())
    if m:
        return None, m.group(1).strip(), m.group(2)
    return None, None, None


def ler_cards(pagina_html: str, comitente="itau") -> tuple[list[dict], int]:
    """Devolve (imóveis, total de lotes da busca)."""
    total = int((re.search(r'total="(\d+)"', pagina_html) or [0, 0])[1])
    hoje = datetime.now().date()
    itens = []
    for bloco in pagina_html.split('id="card-lote"')[1:]:
        status = _limpo((re.search(r'class="label-md status-[a-z]+">([^<]+)', bloco) or [None, ""])[1]).upper()
        if "LIBERADO" not in status:
            continue
        a = re.search(r'<a href="(/lote/(\d+)-[^"]+)"[^>]*data-tipo="([^"]*)"\s*data-addr="([^"]*)"', bloco, re.S)
        if not a:
            continue
        caminho, lote, tipo, endereco = a.groups()
        titulo = html_lib.unescape((re.search(r'<b title="([^"]+)"', bloco) or [None, ""])[1]).strip()
        bairro, cidade, uf = _local(titulo)
        area = re.search(r'title="[^"]*?:\s*([\d.,]+)\s*m²"', bloco)
        pracas = []
        for n, d, valor in re.findall(r'(?:(\d)º )?Leil[ãa]o:\s*(\d{2}/\d{2}/\d{4})[^<]*<br\s*/?>\s*'
                                      r'<span class="price-line"[^>]*>\s*R\$\s*([\d.,]+)', bloco):
            pracas.append((n, _data(d), numero_br(valor)))
        if not pracas:
            continue
        n_prox, data, preco = next((p for p in pracas if (p[1] or hoje) >= hoje), pracas[-1])
        pct = re.search(r'fa-arrow-down"></i>\s*<span>\s*<b>\s*-(\d+)%', bloco)
        pct = int(pct.group(1)) if pct and n_prox != "1" else None
        modalidade = "Frazão Leilões"
        if len(pracas) == 2:
            modalidade += f" · {n_prox}º leilão"
            if n_prox == "1" and pracas[1][2]:
                modalidade += f" (2º leilão R$ {pracas[1][2]:,.2f})".replace(",", "X").replace(".", ",").replace("X", ".")
        itens.append({
            "numero": f"frazao-{lote}", "uf": uf, "cidade": cidade or "", "bairro": bairro,
            "endereco": html_lib.unescape(endereco).strip() or titulo,
            "preco": preco, "avaliacao": pracas[0][2] if len(pracas) == 2 else None,
            "desconto": pct, "tipo": TIPOS.get(tipo, "Outros"), "descricao": titulo, "modalidade": modalidade,
            "link": SITE + caminho, "imagem": (re.search(r'<img loading="lazy" src="([^"]+)"', bloco) or [None, None])[1],
            "data_leilao": data.isoformat() if data else None,
            "area_total": numero_br(area.group(1)) if area else None,
            **REGRAS_COMITENTE.get(comitente, {}),
        })
    return itens, total


def baixar_lista(comitente="itau", pausa=1.0, log=print, limite=100) -> list[dict]:
    itens, inicio, total = [], 0, 1
    while inicio < total:
        novos, total = ler_cards(baixar(LISTA.format(inicio=inicio, limite=limite, comitente=comitente)), comitente)
        itens += novos
        inicio += limite
        log(f"Itaú (Frazão Leilões): {min(inicio, total)}/{total}")
        time.sleep(pausa)
    vistos, unicos = set(), []
    for i in itens:
        if i["numero"] not in vistos:
            vistos.add(i["numero"])
            unicos.append(i)
    return unicos


def descricao_do_lote(pagina_html: str) -> str:
    m = re.search(r'Informações sobre o Lote\s*</p>.*?<div class="card p-3">(.*?)</div>\s*</div>\s*<div class="col-lg-4',
                  pagina_html, re.S)
    return re.sub(r"\s+", " ", html_para_texto(m.group(1))).strip() if m else ""


def analisar_detalhe(pagina_html: str) -> tuple[dict, str | None, str]:
    desc = descricao_do_lote(pagina_html)
    ana = analisar(desc)
    edital = re.search(r'href="([^"]+\.pdf[^"]*)"', pagina_html)
    return ana, (html_lib.unescape(edital.group(1)) if edital else None), desc
