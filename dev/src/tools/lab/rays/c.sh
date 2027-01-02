pkill -f "java -Xmx2300M"; sleep 3; cd /home/claude/cli/game; grep -aq x /dev/null; : > /tmp/cli.log; (DISPLAY=:9 NICK=tvink setsid bash ../run.sh > /tmp/cli.log 2>&1 &); sleep 1; bash /tmp/enter.sh
