# поднять лабораторию: labup.sh [srv] — с перезапуском сервера
if [ "$1" = srv ] || ! pgrep -f forgeserver >/dev/null; then pkill -f forgeserver; pkill -f forgeclient; sleep 6; [ -p /tmp/srvin ] || mkfifo /tmp/srvin; pgrep -f "sleep infinity" >/dev/null || (setsid sleep infinity > /tmp/srvin &); cd /home/claude/srv; (setsid bash run.sh < /tmp/srvin > /tmp/srv.log 2>&1 &); sleep 30; else pkill -f forgeclient; sleep 4; : > /tmp/srv.log; fi
cd /home/claude/cli/game; (DISPLAY=:9 NICK=tvink setsid bash ../run.sh > /tmp/cli.log 2>&1 &); sleep 1; bash /tmp/enter.sh
