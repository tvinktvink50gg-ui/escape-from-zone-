# Escape from Zone (Сталкер: Зона) — памятка для Claude

Сборка Minecraft 1.20.1 / Forge 47.1.106 в стиле S.T.A.L.K.E.R. Свой лаунчер, сервер на exaroton, раздача через этот репозиторий.

## Где что лежит
- `manifest.json` — что скачивает лаунчер. Каналы `release` (кнопка «ИГРАТЬ») и `test` (кнопка «ТЕСТ-СЕРВЕР», видна только с кодом администратора).
  - `release.closed = true` — основной сервер закрыт, «ИГРАТЬ» неактивна, показывается `closedMessage`. Чтобы открыть — удалить `closed`.
  - `server` — адрес, к которому игра подключается сама (мод `stalload`). Сейчас оба канала → `escapefrom.exaroton.me`.
  - `admins` — sha256 кодов администратора (сам код в репозиторий не кладём).
  - `launcher` — url+sha1 свежего `ZoneLauncher.jar`: загрузчик `StalkerZone.exe` сам обновляет лаунчер при запуске.
- `files/<sha1>` — файлы сборки (большие режутся на `.0 .1 …` по 90 МБ). Имена = sha1 содержимого.
- `StalkerZone.exe` — лаунчер для раздачи: https://raw.githubusercontent.com/tvinktvink50gg-ui/escape-from-zone-/main/StalkerZone.exe
- `dev/src/` — исходники всего: `launcher/` (Java-лаунчер + `publish.py`), `zboot/` (Go-загрузчик exe), моды `hud` (stalhud), `neck` (stalneck — тянущаяся «шея» и живой плащ маскхалатов, только клиент; спинной плащ milscout рисуется им, а не glb), `mesh/suits_scout2.py` (milscout) и `mesh/suits_mil.py` (остальные военные костюмы; сборка `build_mil.py`) + `export_glb.py` → glb для GltfSuitsImpl, `mil` (stalmil «Костюмы Зоны (новые)» — 35 костюмов: 4 военных + все бывшие stalsuits, список в assets/stalmil/suits.txt; модели из `mesh/suits_mil4.py` и `mesh/suits_zone.py`, сборка `python3 suits_mil4.py --zone <папка>` → ресурсы в пространстве stalzone (models/gltf/suits/zm_<id>.glb, textures/suit/zm_<id>.png, meshes/zm_<id>.bin — только руки); костюм рисует сам stalzone через glb, как «Разведчика», рукав от 1-го лица — stalmil), `perf` (stalperf — сервер: мобы дальше 48 блоков от игроков без ИИ, лимит появления мутантов stalkercubedr 10 рядом / 40 на мир), `pda` (stalpda — нужен и серверу: при открытии КПК campchat персонаж достаёт его двумя руками, интерфейс КПК рисуется на экране устройства в руках (Pda3D: в начале кадра интерфейс рисуется в главный буфер и копируется в текстуру, курсор и клики пересчитываются на плоскость устройства; объём — слои картинки рамки вглубь (Pda3D.slab); картинка КПК campchat перерисована: `dev/src/pda/campchat/background.png` кладётся в campchat-1.0.0.jar), при закрытии убирает; сервер пересылает состояние, другие игроки видят позу рук и КПК), `npc` (stalnpc «Сталкер: НПС», нужен и серверу; тактический ИИ v2 в `src/ru/tvink/stalnpc/ai`: Perception → Blackboard → Brain (Utility AI, выбор раз в 5 тиков) → Actions (укрытия с выглядыванием, обход, подавление, наступление, гранаты Ф-1 с расчётом траектории, уход от гранат, сдача) + Nav (анти-застревание) + Gunner (очереди по классу оружия TACZ); настройки в config/stalnpc-ai.properties, фразы игрока — config/stalnpc-triggers.json (пример `dev/src/npc/stalnpc-triggers.example.json`); сборка: javac только своих файлов против распакованного текущего jar + Remap с этим jar в библиотеках), `arms` (stalarms «Руки Зоны», только клиент: реалистичные руки от первого лица — миксин на PlayerRenderer.renderRightHand/LeftHand (их зовут и ваниль, и TACZ RenderHelper.renderFirstPersonArm); рукав куртки или рукав надетого костюма stalmil (через отражение, без кисти) + перчатка с пальцами: на оружии TACZ хват рукоятки/цевья, без — расслабленная; растяжение руки TACZ (scale 1.5) снимается для кисти вокруг запястья; меши и атлас — `arms.py <папка>` → assets/stalarms/arms.bin (STA1) и textures/arms.png; настройки config/stalarms.properties на лету: rightYaw/leftYaw, handScale, tint; пустые руки — обе, из трёх частей (upper/fore/hand), локоть — двухзвенный IK (EmptyHands), позы в системе камеры (запястье, направление пальцев, ладонь, локоть) — ArmsAnim (дыхание, шаг, бег, удар, осмотр на F); на оружии кисть строится в системе камеры: пальцы по оси руки TACZ, ладонь к оружию (gunRight/gunLeft), центр кулака — на конце руки, рукав сдвигается к запястью; сборка `build.sh`, позы пальцев open/relaxed/grip/support смешиваются по вершинам; подбор поз — `ik.py`), `cam` (stalcam — только для разработки, в сборку не идёт: «глаза» Claude в игре; задания *.json в `<игра>/stalcam/in` (run, look, view, gui, key, slot, wait, shot, burst, reload), снимки — в screenshots/, журнал — stalcam/out; удобно смотреть предмет через `summon item_display`; после `tacz reload` ждать ~400 тиков), `under` (stalunder — блоки подземелий: бетон, тюбинги, скругления, трубы, кабели, бра, гермодверь 3×3; невидимый «Источник звука» с окном настройки (звук, радиус, громкость, паузы, тон), громкость падает к границе радиуса, радиус и подписи видны, когда источник в руке; 15 звуков подземки синтезирует `snd/synth.py`, вороны/собаки/выстрелы — из записей BigSoundBank (`snd/rec.py`, исходники bsb_<id>.ogg в ~/w/under/rec_src, ссылки в скрипте); фон поверхности (вороны днём, собаки, далёкие выстрелы — сами, без блоков, config/stalunder-ambient.properties); лампы со сбоями: мигающая, неисправная, аварийная пульсирующая (LEVEL/PHASE, плановые тики), красная, разбитая; ресурсы `res_gen.py` → `res_sound.py` → `res_lamps.py`; нужен и серверу), `load` (stalload), `keys` (stalkeys — один раз снимает с R «Перезагрузить шейдеры» Oculus, метка `.stalkeys-r`), `village` (stalvillage — шаблоны для «Планшета строителя» stalbuilder: избы, дома 13 типов (classic/veranda/lshape/four/small/long/twostory/attic/dacha/duplex/shop/office/banya — своя форма, комнаты, этажи, вид LOOKS), многоэтажки из панелей SBM (panelka: синие/зелёные со швами, окна, балконы, подъезды); `gen_village.py <папка>` → data/stalvillage/structures + каталог; `pripyat.py` — 8 зданий Припяти (16-этажка с гербом, 9-этажка с лозунгом, кирпичная 5-этажка, «Полесье», ДК «Энергетик», школа № 3, детсад, кафе «Припять»), категория «Зона: Припять»; lowcodefml), `house` (stalhouse «Дома Зоны» — нужен и серверу: тонкие стены 3 px со штукатуркой/обоями (multipart: facing, corner, ceil), окна, крыша 45° шифер/жесть с фронтоном (end 1/2), конёк, потолок, половицы, мусор; `res_gen.py <папка>` делает ресурсы и текстуры), `guns` (пак TACZ «Оружие Зоны», Zone-Guns.zip в tacz/: АС «Вал» и ВСС «Винторез»; `gunmesh.py` — сглаженные модели: кубики gunkit → poly_mesh для tacz-mesh-loader (скруглённые рёбра, настоящие цилиндры/призмы, FLIP_V=True проверено в игре; MESH=0 — старые кубики); `gunkit.py` — набор для новых пушек: примитивы, потёртые материалы, кости как у AK74M для анимаций tacz:ak74m, превью, импорт из Blockbench; пушки описаны в `zone_guns.py`, сборка `python3 zone_guns.py <папка>` и zip), `bleed` (stalbleed), `abub` (части stalarts), `map18` (генератор карты, `shift.py`/`strip.py` для правки регионов), `tools/` (Remap + `srg2moj.txt`).

## Тестовая сборка — для правок (сейчас все играют на ней)
Менять тест можно точечно, без копии всего инстанса — скриптом `dev/testpack.py`:
- `python3 dev/testpack.py add <файл> mods/<имя>.jar` — добавить/заменить мод (так же для `config/...`, `resourcepacks/...`);
- `python3 dev/testpack.py remove mods/<имя>.jar` — убрать (у игроков удалится сам);
- `python3 dev/testpack.py list [фильтр]` — посмотреть;
- `python3 dev/testpack.py copy-to-release <путь>` — перенести готовое в основную сборку.
Потом `git add -A && git commit -m "..." && git pull --rebase && git push`. Перед работой всегда `git pull`.
Полный `publish.py ... both` не затирает тестовые добавления: в канал `test` он только добавляет/обновляет свои файлы.
После мода, который нужен и серверу, админ (tvink) жмёт в лаунчере «Обновить сервер» с выбором «Тестовая сборка».

## Одиночная сборка (кнопка «ОДИНОЧНАЯ», только для админов)
Тестовая сборка в отдельной папке `<папка игры>\game-solo`: одиночная игра без подключения к серверу (`stalload` не ставится, `-Dzone.server` не передаётся).
Лаунчер при запуске только докачивает недостающие файлы теста и ничего не удаляет — там можно свободно класть/менять моды и конфиги.
⚙ Настройки → «Одиночная: обновить из теста…» заменяет файлы с теми же именами свежими из теста; «Папка одиночной сборки» открывает её.

## Как выпустить обновление сборки
1. Положить файлы инстанса в папку (моды/конфиги из Prism `…\instances\1.20.1-neoforge\minecraft`).
2. `python3 dev/src/launcher/publish.py <папка minecraft> <клон репо> both` — пересчитает `manifest.json`, добавит новые `files/`, удалит неиспользуемые. Флаги `closed`/`server` сохраняются.
   (в скрипте пути `~/w/...` — поправь под себя; список папок и исключений — в начале файла)
3. Закоммитить и запушить. Пуши делать частями до ~300 МБ.
4. Игроки получат изменения при следующем «ИГРАТЬ»/«Обновить сборку».

## Оптимизация
- Уровни детализации костюмов: `lp.DETAIL` 0/1/2; `suits_mil4.py --zone` делает zm_<id>, zm_<id>_l1, zm_<id>_l2; `--friend-lods` — <имя>_l1/_l2 для военных костюмов stalzone. stalmil подменяет модель по расстоянию (12 и 28 блоков; в режиме «Слабый ПК» — 8 и 18).
- «Слабый ПК»: лаунчер определяет железо (память < 7 ГБ, < 4 потоков или только встроенная графика) или по выбору в настройках; передаёт `-Dzone.lowpc=true` и один раз ставит лёгкие настройки графики (метка `.lowpc-applied` в папке игры).
- Пузырь артефакта (stalarts BubbleClient): не больше 8 ближайших, вдали сетка реже.

## Сборка модов (без Gradle)
Компилировать против mojmap-джарников MC/Forge 1.20.1, затем переименовать в SRG:
`java -cp tools/rm:<asm jars> Remap obf srg2moj.txt out.jar <classes> <client-1.20.1-20230612.114412-srg.jar> <forge-1.20.1-47.1.106-universal.jar>`.
В jar обязательно `META-INF/MANIFEST.MF` первым (у модов с миксинами — с `MixinConfigs`).

## Сервер exaroton
- `escapefrom.exaroton.me`, id `8zzOk66MuOJ7sNay`. Автостарт при входе включён, авто-стоп 3 мин, зал ожидания выключен, cracked (online-mode=false).
- В лаунчере у админа: ⚙ Настройки → «Сервер exaroton…» (нужен API-ключ exaroton): «Обновить сервер» сам заливает моды/конфиги (клиентские моды пропускает, файлы >90 МБ без `assets/`), «Скачать лог», whitelist.
- Мост для Claude: галочка «Разрешить Claude работать с сервером». Лаунчер выполняет JSON-запросы из `%APPDATA%\.stalker-zone\claude\in\*.json`
  (`{"method":"GET|PUT|POST|DELETE","path":"servers/<id>/...","body":"...","file":"локальный путь","save":"имя"}`), ответы — в `claude\out\`, живая консоль — `claude\console.log`.
- Только для клиента (на сервер не ставить): oculus, embeddium, entityculling, immediatelyfast, dynamic-fps, mousetweaks, notenoughanimations, sound-physics, ambientsounds, chamber_clarity, xaeroworldmap, gltf_renderer_api, stalload, stalneck.

## Мир сервера
- Подземка v3 (генератор `dev/src/sub/build_lab_srv.py`, блоки — мод stalunder): за картой, X 1536…1727, Z 0…191, пол уровня 1 на y=48, уровня 2 на y=34; люк А у (1553, 65, 17), лестничная клетка Б у (1686, 65, 166). Аномальные поля (`dev/src/map18/anom.py`) нанесены на серверную карту.
Карта 1800×1800 («Зона v3») вокруг 0,0; тестовый участок сдвинут на X≈3072…5119 и поднят на 128 блоков (`/tp 4096 80 0`).
