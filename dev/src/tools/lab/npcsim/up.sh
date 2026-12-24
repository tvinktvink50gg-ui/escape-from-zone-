#!/bin/sh
# поднять игру на виртуальном экране :9
pkill -f fml.mcVersion; sleep 1
pgrep -f "Xvfb :9" >/dev/null || (setsid Xvfb :9 -screen 0 854x480x24 +extension GLX >/tmp/xvfb9.log 2>&1 &) ; sleep 1
echo "${1:-Новый мир}" > /tmp/mc/game/stalcam/autojoin.txt; printf '%s' "${1:-Новый мир}" > /tmp/mc/game/stalcam/autojoin.txt
rm -f /tmp/mc/game/stalcam/out/state.txt
(setsid python3 /home/claude/sim/run.py > /home/claude/sim/run.log 2>&1 &)
