#!/usr/bin/env python3
"""Публикация сборки в git-репозиторий: files/<sha1> (большие режутся на части), manifest.json.
python3 publish.py <src minecraft dir> <repo dir> <channel release|test|both> [server]"""
import hashlib, json, os, sys

SRC, REPO, CH = sys.argv[1], sys.argv[2], sys.argv[3]
SERVER = sys.argv[4] if len(sys.argv) > 4 else None
OWNER, NAME = "tvinktvink50gg-ui", "escape-from-zone-"
BASE = f"https://raw.githubusercontent.com/{OWNER}/{NAME}/main/"
PART = 90 * 1024 * 1024
DIRS = ["mods", "config", "resourcepacks", "ltmodels", "stalnpc_skins", "zcraft_decorations"]
TOP = {"tacz": ["Gamma-Beta1.0.2.zip", "TaczBulletImpact.zip", "tacz-pre.toml"]}
SKIP_CFG = {"embeddium-options.json", "ambientsounds-client.json", "canary.properties", "entityculling.json",
            "littletiles-client.json", "QuantifiedAPI/quantified_config.json"}
KEEP = {"options.txt"}
# Connector и Fabric API были нужны только для Axiom, которого больше нет; на сервере Connector роняет запуск
SKIP_MODS = ("Connector-", "fabric-api-")


def keep(rel):  # личные настройки игрока: кладём только если файла нет
    return rel in KEEP or (rel.startswith("config/") and ("client" in rel or "stalhud" in rel) and "stalflora" not in rel)


def files():
    for d in DIRS:
        for root, _, fs in os.walk(os.path.join(SRC, d)):
            for f in fs:
                p = os.path.join(root, f); rel = os.path.relpath(p, SRC).replace(os.sep, "/")
                if "/." in rel or rel.endswith((".log", ".bak", ".disabled")): continue
                if d == "config" and rel[7:] in SKIP_CFG: continue
                if d == "mods" and f.startswith(SKIP_MODS): continue
                yield rel, p
    for d, names in TOP.items():
        for n in names: yield f"{d}/{n}", os.path.join(SRC, d, n)
    for k in KEEP:
        if os.path.isfile(os.path.join(SRC, k)): yield k, os.path.join(SRC, k)


out = []
os.makedirs(os.path.join(REPO, "files"), exist_ok=True)
for rel, p in sorted(files()):
    data = open(p, "rb").read(); h = hashlib.sha1(data).hexdigest()
    if len(data) > PART:
        urls = []
        for i in range(0, len(data), PART):
            n = f"files/{h}.{i // PART}"
            if not os.path.exists(os.path.join(REPO, n)): open(os.path.join(REPO, n), "wb").write(data[i:i + PART])
            urls.append(BASE + n)
        url = " ".join(urls)
    else:
        n = f"files/{h}"
        if not os.path.exists(os.path.join(REPO, n)): open(os.path.join(REPO, n), "wb").write(data)
        url = BASE + n
    e = {"path": rel, "sha1": h, "size": len(data), "url": url}
    if keep(rel): e["keep"] = True
    out.append(e)

mp = os.path.join(REPO, "manifest.json")
m = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else None
if m is None:
    m = json.load(open(os.path.expanduser("~/w/zboot/manifest-test.json"), encoding="utf-8"))
    m["news"] = "Добро пожаловать в Зону!\nЛаунчер сам скачает и обновит сборку.\nНажми «ИГРАТЬ»."
    m["channels"] = {}
for c in (["release", "test"] if CH == "both" else [CH]):
    old = m["channels"].get(c, {})
    files = out
    if c == "test" and old.get("files"):   # тест ведёт и друг: его добавления сохраняем, наши файлы — поверх
        mine = {e["path"] for e in out}
        files = out + [e for e in old["files"] if e["path"] not in mine]
    ch = {"server": SERVER if SERVER is not None else old.get("server", ""), "managed": ["mods"], "files": files}
    for k in ("closed", "closedMessage"):
        if k in old: ch[k] = old[k]
    m["channels"][c] = ch
lj = open(os.path.expanduser("~/w/launcher/ZoneLauncher.jar"), "rb").read(); lh = hashlib.sha1(lj).hexdigest()
open(os.path.join(REPO, "files", lh + ".jar"), "wb").write(lj)
m["launcher"] = {"url": BASE + "files/" + lh + ".jar", "sha1": lh}
m["name"] = "Escape from Zone"
bx = open(os.path.expanduser("~/w/zboot/StalkerZone.exe"), "rb").read(); bh = hashlib.sha1(bx).hexdigest()
open(os.path.join(REPO, "files", bh + ".jar"), "wb").write(bx)   # .jar — чтобы чистка не удалила
m["bootstrap"] = {"url": BASE + "files/" + bh + ".jar", "sha1": bh}
json.dump(m, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
used = {u.split(BASE)[1] for e in out for u in e["url"].split(" ")}
for c in m["channels"].values():
    for e in c.get("files", []): used |= {u.split(BASE)[1] for u in e["url"].split(" ")}
for f in os.listdir(os.path.join(REPO, "files")):
    if "files/" + f not in used and not f.endswith(".jar"): os.remove(os.path.join(REPO, "files", f))
print(len(out), "файлов,", sum(e["size"] for e in out) // 2**20, "МБ")
