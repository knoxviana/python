"""Uso:
  python -m leilao                 abre o painel (e atualiza os dados 1x por dia)
  python -m leilao coletar         só baixa/atualiza os dados
  python -m leilao coletar SC RJ   só esses estados
"""
import sys
import webbrowser

from . import banco, coleta, servidor


def main():
    a = sys.argv[1:]
    c = banco.conectar()
    if a and a[0] == "coletar":
        coleta.coletar(c, ufs=[u.upper() for u in a[1:]] or None)
        return
    porta = 8000
    if "--sem-coleta" not in a:
        coleta.agendar_diario(c)
    if "--sem-navegador" not in a:
        webbrowser.open(f"http://127.0.0.1:{porta}")
    servidor.servir(c, porta=porta)


if __name__ == "__main__":
    main()
