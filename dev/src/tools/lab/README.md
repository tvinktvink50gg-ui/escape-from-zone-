# Своя лаборатория: сервер и клиент Forge 1.20.1 в рабочей папке Claude
Проверять моды самому, до отдачи. Сервер поднимается за ~10 с, клиент (Xvfb :9, программный OpenGL) заходит за ~30–60 с.
- `server_run.sh` → `/home/claude/srv/run.sh`: библиотеки — папка `libraries` из Prism игрока (client-srg = server-srg, forge-client = forge-server, данные в `*-extra.jar`; к legacyClassPath добавить antlr4-runtime и typetools). Команды — в FIFO `/tmp/srvin`.
- `client_run.sh` → `/home/claude/cli/run.sh`: LWJGL 3.3.1 natives Linux с GitHub, пустой индекс ресурсов 5; `NICK=имя`, `--quickPlayMultiplayer localhost:25565`. Второй игрок — копия папки game и DISPLAY :10, -Xmx1700M.
- `x.sh` — нажатия: `k j` клавиша, `c x y` клик, `d x0 y0 x1 y1` протянуть, `t "команда"`, `s сек`, `p имя` — снимок /tmp/имя.jpg. `redo.sh` — пересобрать и перезапустить (SRV=1 — и сервер).
- Карта для проверки — регионы генератора `dev/src/map18` (world/region, entities, poi) в `srv/world`.
- С модами игрока (кроме stalmil/stalzone — не хватает памяти: сервер -Xmx1500M, клиент -Xmx2600M; gltf_renderer_api в клиенте не грузится): `full.sh` — сборка и запуск, `enter.sh` — подключиться. Первое подключение часто «Timed out» — повторить через меню.
- Одиночная игра: мир в `cli/game/saves`, `--quickPlaySingleplayer <папка>`. Готовый мир для показа — `base.txt` (команды постройки базы) + `/raid setup` + `mkdemo.py` (точка базы, вещи игрока в level.dat). Игроку: saves/Raid_demo + stalcam/autojoin.txt.
- Remap теперь падает с ошибкой, если лямбду нельзя перевести (раньше — AbstractMethodError уже в игре; ошибки в enqueueWork молчат).
- `raid.sh` — сохранить, перезапустить с новыми jar из /tmp и войти в рейд; `go.sh` — только войти; `killnpc.sh` — убить НПС рядом и обыскать; `duel.sh` — мутант против игрока; `nbt.py` — читать .dat мира. Мир лаборатории — `world_demo`.
- Ошибка на сервере «нет метода», которого полно в jar: метод помечен @OnlyIn(CLIENT) (так было с CorpseEntity.setDeath).

- `labup.sh [srv]` — перезапустить клиент (и сервер) и войти; `srg.sh <класс> [фильтр]` — SRG-имена членов класса; `sheet.py`/`zoom.py` — кадры застывших состояний рук; `rec.sh <с> <имя>` + `fr.sh <имя> <с> <до> <шаг> <столбцов> <строк>` — запись экрана и раскадровка.
- Меши костюмов без stalzone: resourcepack с assets/stalzone/meshes и textures/suit (szrp.zip), костюм — `suit=` в stalarms-dev.properties.
