"""Lê o texto da página do imóvel (ou do edital) e identifica os pontos de risco.

São regras por palavra-chave: tudo o que não for reconhecido fica como desconhecido,
e o painel mostra isso como "verificar".
"""
import re

from .texto import normalizar


def _trecho(t: str, rotulo: str, tamanho: int = 260) -> str:
    i = t.find(rotulo)
    return t[i:i + tamanho] if i >= 0 else ""


def _responsavel(seg: str) -> str | None:
    if not seg:
        return None
    if re.search(r"(RESPONSABILIDADE|POR CONTA|PAGOS?|ARCADOS?|SUPORTADOS?) (D[OA]|PEL[OA]) (COMPRADOR|ARREMATANTE|ADQUIRENTE|PROPONENTE)", seg):
        if re.search(r"LIMITE|ATE \d+ ?%|ATE O VALOR", seg):
            return "comprador_limitado"
        return "comprador"
    if re.search(r"RESPONSABILIDADE D[OA] (CAIXA|VENDEDOR|VENDEDORA|BANCO|COMITENTE)", seg):
        return "banco"
    return None


def analisar(texto: str) -> dict:
    t = normalizar(texto)
    r = {
        "ocupacao": None,          # 'ocupado' | 'desocupado' | None
        "condominio": None,        # 'banco' | 'comprador_limitado' | 'comprador' | None
        "tributos": None,          # idem
        "financiamento": None,     # 'sim' | 'nao' | None
        "fgts": None,              # 'sim' | 'nao' | None
        "acao_judicial": None,     # 1 | 0 | None
    }

    # Ocupação: vale a última menção (os anúncios trazem a situação no fim do texto)
    ocup = None
    for m in re.finditer(r"\b(DES)?OCUPAD[OA]\b", t):
        antes = t[max(0, m.start() - 30):m.start()]
        if re.search(r"(CASO|SE|QUANDO|ESTIVER|ESTEJA|EVENTUALMENTE)\W+(\w+\W+){0,3}$", antes):
            continue
        ocup = "desocupado" if m.group(1) else "ocupado"
    r["ocupacao"] = ocup

    # Despesas
    r["condominio"] = _responsavel(_trecho(t, "CONDOMINIO:")) or _responsavel(_trecho(t, "CONDOMINIO"))
    r["tributos"] = _responsavel(_trecho(t, "TRIBUTOS:")) or _responsavel(_trecho(t, "IPTU"))

    # Pagamento
    if re.search(r"NAO (ACEITA|PERMITE|ADMITE)( O)? FINANCIAMENTO|SEM FINANCIAMENTO|SOMENTE A VISTA|APENAS A VISTA", t):
        r["financiamento"] = "nao"
    elif re.search(r"(ACEITA|PERMITE|ADMITE)( O)? FINANCIAMENTO|FINANCIAMENTO HABITACIONAL|FINANCIAMENTO\W+SIM", t):
        r["financiamento"] = "sim"
    if re.search(r"NAO (ACEITA|PERMITE|ADMITE)( A)?( UTILIZACAO D[OE])?( O)? FGTS", t):
        r["fgts"] = "nao"
    elif re.search(r"(ACEITA|PERMITE|ADMITE)( A)?( UTILIZACAO D[OE])?( O)? FGTS", t):
        r["fgts"] = "sim"

    # Ação judicial
    if re.search(r"(NAO HA|NAO EXISTE|NAO CONSTA|SEM|INEXISTE)\W+(\w+\W+){0,2}ACAO JUDICIAL", t):
        r["acao_judicial"] = 0
    else:
        for m in re.finditer(r"ACAO JUDICIAL|ACOES JUDICIAIS|DISCUSSAO JUDICIAL|SUB JUDICE|PENHORA|\bACAO (DE|DECLARATORIA|ANULATORIA|REVISIONAL)\b|\b(ACAO|PROCESSOS?) NO? ?\.? ?\d", t):
            antes = t[max(0, m.start() - 40):m.start()]
            # texto padrão de edital ("consulta de eventuais ações judiciais") não é ação de verdade
            if re.search(r"EVENTUA(L|IS)\W*$|CONSULTA (DE|DAS?)\W*(EVENTUAIS\W*)?$|EXISTENCIA DE\W*$", antes):
                continue
            r["acao_judicial"] = 1
            break

    return r


def ler_descricao(descricao: str) -> dict:
    """'Apartamento, 47.48 de área total, 41.79 de área privativa, ..., 2 qto(s), 1 vaga(s)'"""
    d = descricao or ""
    n = normalizar(d)

    def num(pad):
        m = re.search(pad, n)
        if not m:
            return None
        v = m.group(1).replace(",", ".")
        try:
            return float(v)
        except ValueError:
            return None

    bruto = normalizar(d.split(",")[0]) if d else ""
    if "APARTAMENTO" in bruto or "FLAT" in bruto or "COBERTURA" in bruto or "KITNET" in bruto:
        tipo = "Apartamento"
    elif "CASA" in bruto or "SOBRADO" in bruto:
        tipo = "Casa"
    elif "TERRENO" in bruto or "LOTE" in bruto or "GLEBA" in bruto or "AREA" in bruto:
        tipo = "Terreno"
    elif any(p in bruto for p in ("LOJA", "SALA", "PREDIO", "GALPAO", "COMERCIAL", "OUTROS")):
        tipo = "Comercial"
    else:
        tipo = "Outros"

    q = num(r"(\d+)\s*QTO")
    v = num(r"(\d+)\s*VAGA")
    return {
        "tipo": tipo,
        "area_total": num(r"([\d.,]+)\s*DE AREA TOTAL"),
        "area_privativa": num(r"([\d.,]+)\s*DE AREA PRIVATIVA"),
        "area_terreno": num(r"([\d.,]+)\s*DE AREA DO TERRENO"),
        "quartos": int(q) if q is not None else None,
        "vagas": int(v) if v is not None else None,
    }
