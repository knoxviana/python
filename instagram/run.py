"""Publica os itens vencidos de agenda/agenda.json que ainda não estão em agenda/feito.txt.
uso: python3 run.py [--janela HORAS] [--dry]"""
import json, sys, subprocess, os
from datetime import datetime, timezone, timedelta
AQUI = os.path.dirname(os.path.abspath(__file__))
RAW = "https://raw.githubusercontent.com/knoxviana/python/claude/trusting-bell-6m5c27/instagram/agenda/"
args = sys.argv[1:]
janela = float(args[args.index("--janela") + 1]) if "--janela" in args else 6
dry = "--dry" in args
agora = datetime.now(timezone.utc)
feito_p = os.path.join(AQUI, "agenda", "feito.txt")
feito = set(l.split()[0] for l in open(feito_p)) if os.path.exists(feito_p) else set()
itens = json.load(open(os.path.join(AQUI, "agenda", "agenda.json")))
ordem = {"carousel": 0, "image": 0, "reel": 1, "story": 2}
venc = [i for i in itens if i["id"] not in feito and datetime.fromisoformat(i["quando"]) <= agora]
venc.sort(key=lambda i: (i["quando"], ordem[i["tipo"]]))
for i in venc:
    atraso = (agora - datetime.fromisoformat(i["quando"])).total_seconds() / 3600
    if atraso > janela:
        print("PULADO (atrasado %.1fh)" % atraso, i["id"])
        with open(feito_p, "a") as f: f.write(f"{i['id']} PULADO\n")
        continue
    cmd = ["python3", os.path.join(AQUI, "pub.py"), i["tipo"]] + [RAW + f for f in i["files"]]
    if i.get("legenda"): cmd += ["--legenda", os.path.join(AQUI, "agenda", i["legenda"])]
    if dry: print("DRY", i["id"]); continue
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    print(i["id"], "->", out)
    if out.startswith("OK"):
        with open(feito_p, "a") as f: f.write(f"{i['id']} {out.split()[-1]}\n")
pend = [i for i in itens if i["id"] not in feito and datetime.fromisoformat(i["quando"]) > agora]
print("PENDENTES:", len(pend), "| próximo:", pend[0]["quando"] if pend else "nenhum")
