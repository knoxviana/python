"""Utilidades de texto: normalização e leitura de números no formato brasileiro."""
import html
import re
import unicodedata


def normalizar(s: str | None) -> str:
    """Maiúsculas, sem acento, espaços simples. 'Florianópolis ' -> 'FLORIANOPOLIS'."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().upper()


def numero_br(s: str | None) -> float | None:
    """'1.234.567,89' -> 1234567.89 ; '45.32' -> 45.32 ; '' -> None."""
    if s is None:
        return None
    s = re.sub(r"[^\d,.\-]", "", str(s))
    if not s or s in "-.,":
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def html_para_texto(h: str) -> str:
    h = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|div|li|tr|h\d|span)>", "\n", h)
    h = re.sub(r"<[^>]+>", " ", h)
    h = html.unescape(h)
    h = re.sub(r"[ \t\r\f\v]+", " ", h)
    return re.sub(r"\n\s*\n+", "\n", h).strip()
