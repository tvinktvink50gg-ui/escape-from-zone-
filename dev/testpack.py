#!/usr/bin/env python3
"""Точечная правка тестовой сборки (кнопка «ТЕСТ-СЕРВЕР») без полной копии инстанса.

Запускать из корня репозитория:
  python3 dev/testpack.py list [фильтр]                 — что сейчас в тестовой сборке
  python3 dev/testpack.py add <файл> <путь в игре>      — добавить/заменить, напр.: add mymod.jar mods/mymod.jar
  python3 dev/testpack.py remove <путь в игре>          — убрать (из mods/ лаунчер удалит файл у игроков)
  python3 dev/testpack.py copy-to-release <путь>        — перенести файл из теста в основную сборку
Затем: git add -A && git commit -m "..." && git pull --rebase && git push
Файлы больше 90 МБ сами режутся на части (GitHub не принимает файлы >100 МБ).
"""
import hashlib, json, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://raw.githubusercontent.com/tvinktvink50gg-ui/escape-from-zone-/main/"
PART = 90 * 1024 * 1024
MP = os.path.join(REPO, "manifest.json")


def load(): return json.load(open(MP, encoding="utf-8"))
def save(m): json.dump(m, open(MP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def add(src, rel, ch="test"):
    data = open(src, "rb").read(); h = hashlib.sha1(data).hexdigest(); os.makedirs(os.path.join(REPO, "files"), exist_ok=True)
    if len(data) > PART:
        urls = []
        for i in range(0, len(data), PART):
            n = f"files/{h}.{i // PART}"; open(os.path.join(REPO, n), "wb").write(data[i:i + PART]); urls.append(BASE + n)
        url = " ".join(urls)
    else:
        n = f"files/{h}"; open(os.path.join(REPO, n), "wb").write(data); url = BASE + n
    m = load(); fs = m["channels"][ch]["files"]
    fs[:] = [e for e in fs if e["path"] != rel] + [{"path": rel, "sha1": h, "size": len(data), "url": url}]
    save(m); print(f"{ch}: {rel} ({len(data) >> 10} КБ)")


def main(a):
    if not a: print(__doc__); return
    m = load()
    if a[0] == "list":
        for e in m["channels"]["test"]["files"]:
            if len(a) < 2 or a[1].lower() in e["path"].lower(): print(e["path"], e["size"] >> 10, "КБ")
    elif a[0] == "add": add(a[1], a[2].replace("\\", "/"))
    elif a[0] == "remove":
        fs = m["channels"]["test"]["files"]; n = len(fs); fs[:] = [e for e in fs if e["path"] != a[1]]; save(m)
        print("убрано" if len(fs) < n else "такого файла нет")
    elif a[0] == "copy-to-release":
        e = next(x for x in m["channels"]["test"]["files"] if x["path"] == a[1]); fs = m["channels"]["release"]["files"]
        fs[:] = [x for x in fs if x["path"] != a[1]] + [e]; save(m); print("скопировано в release")
    else: print(__doc__)


if __name__ == "__main__": main(sys.argv[1:])
