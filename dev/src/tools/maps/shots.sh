#!/bin/bash
# shots.sh <файл видов> [new] — запустить игру (new — карту положить заново), снять виды
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=; S=/home/claude/cli/game/saves/zone; cd /home/claude/lab
if [ "$2" = new ]; then pkill -f forgeclient; sleep 2; if [ "${KARTA:-quarry}" = quarry ]; then rm -rf $S/stalquarry_backup; printf 'redo=yes\nmap=2\n' > $S/stalquarry.properties; else rm -rf $S/stalmaps_backup; sed -i "/^$KARTA=/d" $S/stalmaps.properties; fi; fi
if [ "$2" = new ] || ! pgrep -f forgeclient >/dev/null; then ./up.sh 100 0; (printf 'open zone\nready\nwait 60\nhud 0\ncmd time set 6000\ncmd weather clear\ncmd gamemode spectator\n'; python3 /tmp/t.py $1) > /tmp/cmds; (sleep 45; python3 /tmp/clk.py 480 331) & else python3 /tmp/t.py $1 > /tmp/cmds; fi
./do.sh ${3:-400} < /tmp/cmds
