"""Orquestra a coleta: listas por UF + análise da página de cada imóvel das suas regiões."""
import threading
import time
from pathlib import Path

import json

from . import banco, bradesco, caixa, frazao, mega, push, zuk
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
        # na primeira coleta de cada origem tudo é "novo": não dispara alerta para não inundar
        origens_com_dados = {o for o, padrao in ORIGENS.items()
                             if c.execute("SELECT 1 FROM imoveis WHERE id LIKE ? LIMIT 1", (padrao,)).fetchone()}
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
            # 2) Bradesco: a Vitrine traz todos os leiloeiros parceiros. Se ela recusar (bloqueia IP de servidor),
            #    os do Bradesco no Portal Zuk entram no lugar (só desativam os próprios lotes)
            try:
                itens = bradesco.baixar_lista(log=_log)
                with banco.TRAVA:
                    banco.salvar_lista(c, "bradesco", None, itens)
                _log(f"Bradesco: {len(itens)} imóveis")
            except Exception as e:  # noqa: BLE001
                _log(f"Bradesco (Vitrine): ERRO {e}; tentando os do Bradesco no Portal Zuk")
                try:
                    itens = zuk.baixar_lista("bradesco", log=_log)
                    with banco.TRAVA:
                        banco.salvar_lista(c, "bradesco", None, itens, prefixo="zuk-")
                    _log(f"Bradesco (Portal Zuk): {len(itens)} imóveis")
                    ESTADO["erros"].append(f"Bradesco: a Vitrine recusou ({e}); vieram só os {len(itens)} imóveis do Bradesco no Portal Zuk")
                except Exception as e2:  # noqa: BLE001
                    ESTADO["erros"].append(f"Bradesco: {e}; Portal Zuk: {e2}")
                    _log(f"Bradesco (Portal Zuk): ERRO {e2}")
            # 3) Itaú: cada leiloeira traz uma parte (não se repetem); cada uma só desativa os próprios lotes
            for nome, modulo, prefixo in ITAU:
                try:
                    itens = modulo.baixar_lista("itau", log=_log)
                    with banco.TRAVA:
                        banco.salvar_lista(c, "itau", None, itens, prefixo=prefixo)
                    _log(f"Itaú ({nome}): {len(itens)} imóveis")
                except Exception as e:  # noqa: BLE001
                    ESTADO["erros"].append(f"Itaú ({nome}): {e}")
                    _log(f"Itaú ({nome}): ERRO {e}")
            # 4) detalhes (ocupação, despesas, ação judicial) lidos da página de cada imóvel
            #    das fontes que só trazem isso no detalhe, nas regiões dos alertas de todos os usuários
            if detalhes != "nenhum":
                analisar_detalhes(c, todos=(detalhes == "todos"), maximo=max_detalhes, pausa=pausa)
            # 5) alertas: imóveis novos que batem com algum filtro com alerta ligado (já com a análise feita)
            with banco.TRAVA:
                for o, padrao in ORIGENS.items():
                    if o not in origens_com_dados:
                        c.execute("UPDATE imoveis SET primeiro_visto=? WHERE primeiro_visto>=? AND id LIKE ?",
                                  (inicio - 1, inicio, padrao))
                if origens_com_dados:
                    novos = banco.gerar_alertas(c, inicio)
                    n = sum(len(v) for v in novos.values())
                    ESTADO["novos_alertas"] = n
                    if n:
                        _log(f"{n} alerta(s) novo(s) para {len(novos)} usuário(s)")
                        push.avisar_novos(c, novos)
        finally:
            ESTADO["rodando"] = False
            _log("Coleta concluída" + (f" com {len(ESTADO['erros'])} erro(s)" if ESTADO["erros"] else ""))


ITAU = [("Mega Leilões", mega, "mega-"), ("Portal Zuk", zuk, "zuk-"), ("Frazão Leilões", frazao, "frazao-")]
ORIGENS = {"caixa": "caixa:%", "bradesco": "bradesco:%", **{f"itau-{p[:-1]}": f"itau:{p}%" for _, _, p in ITAU}}


def _detalhe_itau(url):
    modulo = zuk if "portalzuk" in url else frazao if "frazaoleiloes" in url else mega
    return modulo.analisar_detalhe(mega.baixar(url))[:2]


ANALISADORES = {
    "caixa": lambda url: caixa.analisar_detalhe(caixa.baixar(url, timeout=30)),
    "itau": _detalhe_itau,
    # da Vitrine a análise já vem na lista; só os do Bradesco no Portal Zuk precisam abrir a página
    "bradesco": lambda url: zuk.analisar_detalhe(mega.baixar(url))[:2],
}


def _precisa_detalhe(i):
    return i["fonte"] != "bradesco" or "portalzuk.com.br" in (i["link"] or "")


def analisar_detalhes(c, todos=False, maximo=300, pausa=1.0):
    sem_risco = dict(excluir_ocupado=False, excluir_condominio_ilimitado=False, excluir_tributos_comprador=False,
                     excluir_acao_judicial=False, exigir_financiamento=False, exigir_fgts=False,
                     somente_analisados=False, novos_dias=None, fontes=list(ANALISADORES))
    with banco.TRAVA:
        filtros = [banco.FILTRO_PADRAO] + [json.loads(r[0]) for r in c.execute("SELECT json FROM filtros WHERE alertar=1")]
        alvo = {}
        for f in filtros:
            f = dict(f, **sem_risco, todo_brasil=todos or f.get("todo_brasil", False))
            for i in banco.buscar(c, f, limite=100000)["itens"]:
                if i["link"] and _precisa_detalhe(i) and (not i["detalhe_em"] or time.time() - i["detalhe_em"] > 7 * 86400):
                    alvo[i["id"]] = i
    alvo = list(alvo.values())[:maximo]
    for n, i in enumerate(alvo, 1):
        _log(f"Analisando imóvel {n}/{len(alvo)}: {i['cidade']} — {i['bairro']}")
        try:
            ana, edital = ANALISADORES[i["fonte"]](i["link"])
            with banco.TRAVA:
                banco.salvar_analise(c, i["id"], ana, "ok", edital)
        except Exception as e:  # noqa: BLE001
            with banco.TRAVA:
                banco.salvar_analise(c, i["id"], {}, f"erro: {e}")
        time.sleep(pausa)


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


def importar_caixa(c, conteudo) -> dict:
    """Importa uma planilha da Caixa (bytes do CSV). Levanta ValueError se não for a lista da Caixa."""
    itens = caixa.ler_lista(conteudo)
    ufs = sorted({i["uf"] for i in itens})
    inicio = time.time()
    # primeira planilha de um estado não dispara alerta (tudo seria "novo")
    ja_tinha = c.execute(f"SELECT 1 FROM imoveis WHERE fonte='caixa' AND uf IN ({','.join('?' * len(ufs))}) LIMIT 1",
                         ufs).fetchone() if ufs else None
    for uf in ufs:
        banco.salvar_lista(c, "caixa", uf, [i for i in itens if i["uf"] == uf])
    novos = banco.gerar_alertas(c, inicio) if ja_tinha else {}
    push.avisar_novos(c, novos)
    return {"importados": len(itens), "ufs": ufs, "novos_alertas": sum(len(v) for v in novos.values())}
