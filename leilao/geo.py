"""Localização aproximada dos imóveis pelo centro da cidade (5.571 municípios do IBGE, base pública CC0).

Serve para o "perto de mim": distância em linha reta do usuário até o centro da cidade do imóvel.
"""
import csv
import math
import re
from functools import lru_cache
from pathlib import Path

from .texto import normalizar

ARQUIVO = Path(__file__).parent / "municipios.csv"
# grafias que os leiloeiros usam e o IBGE escreve diferente
APELIDOS = {("RJ", "SAO JOAO DO MERITI"): ("RJ", "SAO JOAO DE MERITI"), ("RJ", "BUZIOS"): ("RJ", "ARMACAO DOS BUZIOS")}


@lru_cache(maxsize=1)
def municipios() -> dict:
    with ARQUIVO.open(encoding="utf-8") as f:
        return {(r["uf"], normalizar(r["municipio"])): (float(r["lat"]), float(r["lon"])) for r in csv.DictReader(f, delimiter=";")}


def coordenadas(uf: str | None, cidade_norm: str | None):
    if not uf or not cidade_norm:
        return None
    uf = uf.upper()
    cidade = re.sub(rf"[\s-]+{uf}$", "", cidade_norm.strip())  # "CALDAS NOVAS-GO"
    chave = (uf, cidade)
    m = municipios()
    achou = m.get(chave) or m.get(APELIDOS.get(chave, chave))
    if not achou and uf == "DF":  # Ceilândia, Taguatinga...: regiões de Brasília
        achou = m.get(("DF", "BRASILIA"))
    return achou


def km(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def distancia(uf, cidade_norm, lat, lon):
    """Função registrada no SQLite: km do ponto (lat, lon) até a cidade do imóvel, ou NULL se a cidade não for achada."""
    if lat is None or lon is None:
        return None
    c = coordenadas(uf, cidade_norm)
    return round(km(float(lat), float(lon), *c), 1) if c else None
