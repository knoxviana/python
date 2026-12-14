"""Uso:
  python -m leilao                 abre o app no seu computador (e atualiza os dados 1x por dia)
  python -m leilao --servidor      modo servidor (hospedagem): sem abrir navegador, escuta em HOST:PORT
  python -m leilao coletar         só baixa/atualiza os dados
  python -m leilao coletar SC RJ   só esses estados (Caixa)
  python -m leilao ativar [URL]    link de administrador de uso único (30 minutos)
"""
import os
import sys
import webbrowser

from . import banco, coleta, servidor


def main():
    a = sys.argv[1:]
    c = banco.conectar()
    if a and a[0] == "ativar":
        from . import contas
        base = (a[1] if len(a) > 1 else os.environ.get("URL_PUBLICA") or "http://127.0.0.1:8000").rstrip("/")
        print(f"{base}/ativar?t={contas.criar_ativacao(c)}")
        print("Vale uma vez só, por 30 minutos. Sem conta ainda: abre a criação da conta de administrador.")
        return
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
