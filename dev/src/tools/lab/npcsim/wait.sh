#!/bin/sh
# ждать, пока игра войдёт в мир
for i in $(seq 1 60); do sleep 4; grep -q "mode=" /tmp/mc/game/stalcam/out/state.txt 2>/dev/null && { tr '\n' ' ' < /tmp/mc/game/stalcam/out/state.txt; echo " через $((i*4)) с"; exit 0; }; pgrep -f fml.mcVersion >/dev/null || { echo УПАЛА; tail -5 /home/claude/sim/run.log|cut -c1-300; exit 1; }; grep -q "Mod Loading has failed\|requires §6" /home/claude/sim/run.log && { echo ОШИБКА ЗАГРУЗКИ; grep -a "requires\|ModLoadingEx" /home/claude/sim/run.log | head -5; exit 1; }; done; echo НЕ ДОЖДАЛСЯ; cat /tmp/mc/game/stalcam/out/state.txt
