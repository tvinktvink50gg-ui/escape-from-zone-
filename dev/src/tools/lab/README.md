# Своя лаборатория: сервер и клиент Forge 1.20.1 в рабочей папке Claude
Проверять моды самому, до отдачи. Сервер поднимается за ~10 с, клиент (Xvfb :9, программный OpenGL) заходит за ~30–60 с.
- `server_run.sh` → `/home/claude/srv/run.sh`: библиотеки — папка `libraries` из Prism игрока (client-srg = server-srg, forge-client = forge-server, данные в `*-extra.jar`; к legacyClassPath добавить antlr4-runtime и typetools). Команды — в FIFO `/tmp/srvin`.
- `client_run.sh` → `/home/claude/cli/run.sh`: LWJGL 3.3.1 natives Linux с GitHub, пустой индекс ресурсов 5; `NICK=имя`, `--quickPlayMultiplayer localhost:25565`. Второй игрок — копия папки game и DISPLAY :10, -Xmx1700M.
- `x.sh` — нажатия: `k j` клавиша, `c x y` клик, `d x0 y0 x1 y1` протянуть, `t "команда"`, `s сек`, `p имя` — снимок /tmp/имя.jpg. `redo.sh` — пересобрать и перезапустить (SRV=1 — и сервер).
- Карта для проверки — регионы генератора `dev/src/map18` (world/region, entities, poi) в `srv/world`.
