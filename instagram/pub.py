"""Publica no Instagram via graph.instagram.com (token injetado pelo proxy).
uso: python3 pub.py carousel|image|story|reel URL [URL...] [--legenda arquivo]"""
import sys, json, time, subprocess
API = "https://graph.instagram.com/v21.0"
H = "Authorization: Bearer proxy-injected"
def call(method, path, fields=None):
    cmd = ["curl", "-s", "-X", method, "-H", H, f"{API}/{path}"]
    for k, v in (fields or {}).items(): cmd += ["--form-string", f"{k}={v}"]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    d = json.loads(out)
    if "error" in d: raise SystemExit(f"ERRO {path}: {d['error']}")
    return d
def espera(cid, limite=120):
    for _ in range(limite):
        s = call("GET", f"{cid}?fields=status_code,status")
        if s.get("status_code") == "FINISHED": return
        if s.get("status_code") == "ERROR": raise SystemExit(f"ERRO processamento {cid}: {s}")
        time.sleep(5)
    raise SystemExit(f"timeout {cid}")
args = sys.argv[1:]
leg = ""
if "--legenda" in args:
    i = args.index("--legenda"); leg = open(args[i + 1]).read().strip(); del args[i:i + 2]
tipo, urls = args[0], args[1:]
if tipo == "carousel":
    kids = []
    for u in urls:
        kids.append(call("POST", "me/media", {"image_url": u, "is_carousel_item": "true"})["id"])
    for k in kids: espera(k)
    c = call("POST", "me/media", {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": leg})["id"]
elif tipo == "image":
    c = call("POST", "me/media", {"image_url": urls[0], "caption": leg})["id"]
elif tipo == "story":
    c = call("POST", "me/media", {"image_url": urls[0], "media_type": "STORIES"})["id"]
elif tipo == "reel":
    c = call("POST", "me/media", {"video_url": urls[0], "media_type": "REELS", "caption": leg, "share_to_feed": "true"})["id"]
espera(c)
for t in range(12):
    try:
        p = call("POST", "me/media_publish", {"creation_id": c})["id"]; break
    except SystemExit as e:
        if "2207027" not in str(e) or t == 11: raise
        time.sleep(10)
link = call("GET", f"{p}?fields=permalink").get("permalink", "")
print("OK", tipo, p, link)
