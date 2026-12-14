"""Coletor do Portal Zuk (leiloeira de parte dos imóveis do Itaú, e de outros bancos).

Lista: https://www.portalzuk.com.br/leilao-de-imoveis/v/banco-itau mostra só os 30 primeiros lotes (o resto vem
pelo botão "Carregar mais", por script). Mas a página traz o link de cada leilão do banco
(/leilao-de-imoveis/v/banco-itau/38404), e a página de cada leilão lista os lotes dele. Juntando as duas, sai
praticamente tudo (só um leilão com mais de 30 lotes fica com o excedente de fora).
Detalhe: página do lote; analisa a situação (ocupado/desocupado) e o bloco "Descrição do imóvel".
"""
import html as html_lib
import re
import time
from datetime import datetime

from .analise import analisar
from .mega import REGRAS_COMITENTE, baixar
from .texto import html_para_texto, numero_br

BASE = "https://www.portalzuk.com.br/leilao-de-imoveis/v/{vendedor}"
VENDEDORES = {"itau": ("banco-itau", "Itaú"), "bradesco": ("banco-bradesco", "Bradesco")}
TIPOS = {"apartamento": "Apartamento", "casa": "Casa", "terreno": "Terreno", "comercial": "Comercial",
         "galpao": "Comercial", "sala": "Comercial", "loja": "Comercial", "predio": "Comercial"}


def _limpo(s):
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _data(s):
    m = re.search(r"(\d{2})/(\d{2})/(\d{2,4})", s or "")
    if not m:
        return None
    d, mes, a = m.groups()
    try:
        return datetime(int(a) + (2000 if len(a) == 2 else 0), int(mes), int(d)).date()
    except ValueError:
        return None


def _tipo(rotulo):
    r = rotulo.split("|")[-1].strip().lower()
    return next((v for k, v in TIPOS.items() if r.startswith(k)), "Outros")


def leiloes_da_pagina(pagina_html: str, vendedor="banco-itau") -> list[str]:
    """Links das páginas de cada leilão do vendedor que aparecem na lista."""
    return sorted(set(re.findall(rf'https://www\.portalzuk\.com\.br/leilao-de-imoveis/v/{vendedor}/\d+', pagina_html)))


def ler_cards(pagina_html: str, comitente="itau") -> list[dict]:
    nome_banco = VENDEDORES[comitente][1]
    hoje = datetime.now().date()
    itens = []
    for bloco in pagina_html.split('<div class="card-property card_lotes_div"')[1:]:
        a = re.search(r'href="(https://www\.portalzuk\.com\.br/imovel/[^"]+/(\d+)-(\d+))"[^>]*?title="([^"]*)"', bloco, re.S)
        if not a:
            continue
        link, _leilao, lote, titulo = a.groups()
        titulo = html_lib.unescape(titulo)
        if nome_banco not in titulo:  # a lista do vendedor pode trazer lote de parceiro
            continue
        local = re.search(r'<address class="card-property-address">.*?<a[^>]*>([^<]+)</a>([^<]*)</span>\s*'
                          r'(?:<span[^>]*>([^<]*)</span>)?', bloco, re.S)
        cidade, uf, bairro, rua = None, None, None, None
        if local:
            cidade, _, uf = _limpo(local.group(1)).rpartition("/")
            bairro = _limpo(local.group(2)).lstrip("- ").strip() or None
            rua = _limpo(local.group(3)) or None
        rotulo = _limpo((re.search(r'card-property-price-lote">([^<]+)', bloco) or [None, ""])[1])
        area = privativa = terreno = quartos = vagas = None
        for icone, valor in re.findall(r'#icon-([a-z-]+)"></use>\s*</svg>\s*<span class="card-property-info-label">([^<]+)', bloco):
            if icone == "area":
                n = numero_br(re.sub(r"m².*", "", valor))
                if "terreno" in valor:
                    terreno = n
                elif "útil" in valor or "privativa" in valor:
                    privativa = n
                else:
                    area = n
            elif icone == "bed":
                quartos = int(re.sub(r"\D", "", valor) or 0) or None
            elif icone == "vagas":
                vagas = int(re.sub(r"\D", "", valor) or 0) or None
        pracas = []
        for li in re.findall(r'<li class="card-property-price"[^>]*>(.*?)</li>', bloco, re.S):
            if "card-property-price-value" not in li:
                continue
            valor = re.search(r'card-property-price-value">\s*R\$\s*([\d.,]+)', li)
            pct = re.search(r'card-property-price-percent">.*?(\d+)\s*<i data-feather="percent"', li, re.S)
            dt = re.search(r'card-property-price-data">([^<]+)', li)
            pracas.append((numero_br(valor.group(1)) if valor else None, int(pct.group(1)) if pct else None,
                           _data(dt.group(1) if dt else None)))
        if not pracas:
            continue
        n_prox, prox = next(((n, p) for n, p in enumerate(pracas, 1) if (p[2] or hoje) >= hoje), (len(pracas), pracas[-1]))
        preco, pct, data = prox
        modalidade = "Portal Zuk"
        if len(pracas) == 2:
            modalidade += f" · {n_prox}º leilão"
            if n_prox == 1 and pracas[1][0]:
                modalidade += f" (2º leilão R$ {pracas[1][0]:,.2f})".replace(",", "X").replace(".", ",").replace("X", ".")
        itens.append({
            "numero": f"zuk-{lote}", "uf": uf.strip().upper() if uf else None, "cidade": (cidade or "").strip(),
            "bairro": bairro, "endereco": rua or titulo.split(" - ")[1].strip() if " - " in titulo else rua,
            "preco": preco, "avaliacao": round(preco / (1 - pct / 100), 2) if preco and pct and pct < 100 else None,
            "desconto": pct, "tipo": _tipo(rotulo), "descricao": _limpo(titulo.split("|")[0]), "modalidade": modalidade,
            "link": link, "imagem": (re.search(r'<img src="([^"]+)"', bloco) or [None, None])[1],
            "data_leilao": data.isoformat() if data else None,
            "area_total": area, "area_privativa": privativa, "area_terreno": terreno, "quartos": quartos, "vagas": vagas,
            **REGRAS_COMITENTE.get(comitente, {}),
        })
    return itens


def baixar_lista(comitente="itau", pausa=1.0, log=print) -> list[dict]:
    vendedor = VENDEDORES[comitente][0]
    principal = baixar(BASE.format(vendedor=vendedor))
    itens = ler_cards(principal, comitente)
    leiloes = leiloes_da_pagina(principal, vendedor)
    for n, url in enumerate(leiloes, 1):
        time.sleep(pausa)
        itens += ler_cards(baixar(url), comitente)
        log(f"{VENDEDORES[comitente][1]} (Portal Zuk): leilão {n}/{len(leiloes)}")
    vistos, unicos = set(), []
    for i in itens:
        if i["numero"] not in vistos:
            vistos.add(i["numero"])
            unicos.append(i)
    return unicos


def descricao_do_lote(pagina_html: str) -> str:
    partes = []
    status = re.search(r'<span class="property-status-title">([^<]+)</span>', pagina_html)
    if status:
        partes.append(_limpo(status.group(1)) + ".")
    m = re.search(r'Descrição do imóvel</h3>.*?<p class="property-hide-show">(.*?)</p>', pagina_html, re.S)
    if m:
        partes.append(re.sub(r"\s+", " ", html_para_texto(m.group(1))).strip())
    return " ".join(partes)


def analisar_detalhe(pagina_html: str) -> tuple[dict, str | None, str]:
    desc = descricao_do_lote(pagina_html)
    ana = analisar(desc)
    pdfs = [html_lib.unescape(u) for u in re.findall(r'href="\s*(https://documentacao\.portalzuk\.com\.br/[^"\s]+\.pdf[^"\s]*)', pagina_html)]
    edital = next((p for p in pdfs if "edital" in p.lower().split("?")[0]), pdfs[0] if pdfs else None)
    return ana, edital, desc
