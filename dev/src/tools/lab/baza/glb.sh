#!/bin/bash
# gl.sh <файл видов> [new] [сек]
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=; cd /home/claude/lab
if [ "$2" = new ] || ! pgrep -f forgeclient >/dev/null; then ./upb.sh 130 0; (printf 'open zone\nready\nwait 60\nhud 0\ncmd time set 6000\ncmd weather clear\ncmd gamerule doDaylightCycle false\ncmd gamerule doWeatherCycle false\ncmd gamemode spectator\n'; python3 /tmp/gv.py $1) > /tmp/cmds; (sleep 45; python3 /tmp/clk.py 480 331) & else python3 /tmp/gv.py $1 > /tmp/cmds; fi
./do.sh ${3:-500} < /tmp/cmds
