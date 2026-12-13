"""Uso:
  python -m leilao                 abre o app no seu computador (e atualiza os dados 1x por dia)
  python -m leilao --servidor      modo servidor (hospedagem): sem abrir navegador, escuta em HOST:PORT
  python -m leilao coletar         só baixa/atualiza os dados
  python -m leilao coletar SC RJ   só esses estados (Caixa)
"""
import os
import sys
import webbrowser

from . import banco, coleta, servidor


def main():
    a = sys.argv[1:]
    c = banco.conectar()
    if a and a[0] == "coletar":
        coleta.coletar(c, ufs=[u.upper() for u in a[1:]] or None)
        return
    if "--sem-coleta" not in a:
        coleta.agendar_diario(c)
    if "--servidor" in a:
        os.environ.setdefault("HOST", "0.0.0.0")
    elif "--sem-navegador" not in a:
        webbrowser.open(f"http://127.0.0.1:{os.environ.get('PORT', 8000)}")
    servidor.servir(c)


if __name__ == "__main__":
    main()
