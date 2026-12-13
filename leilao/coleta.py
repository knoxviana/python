"""Orquestra a coleta: listas por UF + análise da página de cada imóvel das suas regiões."""
import threading
import time
from pathlib import Path

from . import banco, bradesco, caixa, push
from .regioes import UFS

ESTADO = {"rodando": False, "mensagem": "", "erros": []}
_trava = threading.Lock()


def _log(msg):
    ESTADO["mensagem"] = msg
    print(msg, flush=True)


def coletar(c, ufs=None, detalhes="regioes", max_detalhes=300, pausa=1.0):
    with _trava:
        ESTADO.update(rodando=True, erros=[])
        inicio = time.time()
        # na primeira coleta tudo é "novo": não dispara alerta para não inundar
        fontes_com_dados = {r[0] for r in c.execute("SELECT DISTINCT fonte FROM imoveis")}
        try:
            ufs = ufs or UFS
            # 1) Caixa — arquivos baixados à mão (dados/entrada/Lista_imoveis_XX.csv) têm prioridade
            entrada = Path(banco.CAMINHO).parent / "entrada"
            for uf in ufs:
                arq = entrada / f"Lista_imoveis_{uf}.csv"
                try:
                    if arq.exists():
                        itens = caixa.ler_lista(arq.read_bytes())
                        _log(f"{uf}: {len(itens)} imóveis (arquivo local)")
                    else:
                        _log(f"{uf}: baixando lista da Caixa...")
                        itens = caixa.baixar_lista(uf)
                        _log(f"{uf}: {len(itens)} imóveis")
                    with banco.TRAVA:
                        banco.salvar_lista(c, "caixa", uf, itens)
                except Exception as e:  # noqa: BLE001
                    if "403" in str(e) or "bloqueio" in str(e):
                        e = "a Caixa bloqueou o download automático; baixe a planilha no site e use 'Importar lista da Caixa'"
                    ESTADO["erros"].append(f"Caixa {uf}: {e}")
                    _log(f"Caixa {uf}: ERRO {e}")
            # 2) Bradesco (Vitrine: todos os leiloeiros parceiros)
            try:
                itens = bradesco.baixar_lista(log=_log)
                with banco.TRAVA:
                    banco.salvar_lista(c, "bradesco", None, itens)
                _log(f"Bradesco: {len(itens)} imóveis")
            except Exception as e:  # noqa: BLE001
                ESTADO["erros"].append(f"Bradesco: {e}")
                _log(f"Bradesco: ERRO {e}")
            # 3) alertas: imóveis novos que batem com algum filtro com alerta ligado
            # (antes da análise de detalhe; os que forem eliminados depois continuam listados)
            with banco.TRAVA:
                if fontes_com_dados:
                    c.execute("UPDATE imoveis SET primeiro_visto=? WHERE primeiro_visto>=? AND fonte NOT IN (%s)"
                              % ",".join("?" * len(fontes_com_dados)), [inicio - 1, inicio, *fontes_com_dados])
                    novos = banco.gerar_alertas(c, inicio)
                    n = sum(len(v) for v in novos.values())
                    ESTADO["novos_alertas"] = n
                    if n:
                        _log(f"{n} alerta(s) novo(s) para {len(novos)} usuário(s)")
                        push.avisar_novos(c, novos)
            # 4) detalhes (ocupação, despesas, financiamento) dos imóveis que interessam
            if detalhes == "nenhum":
                return
            f = dict(banco.FILTRO_PADRAO, todo_brasil=(detalhes == "todos"), fontes=["caixa"],
                     excluir_ocupado=False, excluir_condominio_ilimitado=False, excluir_acao_judicial=False)
            alvo = [i for i in banco.buscar(c, f, limite=100000)["itens"]
                    if i["link"] and (not i["detalhe_em"] or time.time() - i["detalhe_em"] > 7 * 86400)]
            alvo = alvo[:max_detalhes]
            for n, i in enumerate(alvo, 1):
                _log(f"Analisando imóvel {n}/{len(alvo)}: {i['cidade']} — {i['bairro']}")
                try:
                    ana, edital = caixa.analisar_detalhe(caixa.baixar(i["link"], timeout=30))
                    with banco.TRAVA:
                        banco.salvar_analise(c, i["id"], ana, "ok", edital)
                except Exception as e:  # noqa: BLE001
                    with banco.TRAVA:
                        banco.salvar_analise(c, i["id"], {}, f"erro: {e}")
                time.sleep(pausa)
        finally:
            ESTADO["rodando"] = False
            _log("Coleta concluída" + (f" com {len(ESTADO['erros'])} erro(s)" if ESTADO["erros"] else ""))


def em_segundo_plano(c, **kw):
    if ESTADO["rodando"]:
        return False
    threading.Thread(target=coletar, args=(c,), kwargs=kw, daemon=True).start()
    return True


def agendar_diario(c, horas=24):
    def laco():
        while True:
            ult = c.execute("SELECT MAX(em) FROM coletas WHERE erro IS NULL").fetchone()[0] or 0
            if time.time() - ult > horas * 3600:
                em_segundo_plano(c)
            time.sleep(3600)
    threading.Thread(target=laco, daemon=True).start()
