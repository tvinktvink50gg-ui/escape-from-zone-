# пересобрать оба мода и перезапустить сервер и клиент
bash /tmp/bi.sh | grep -v "^-rw"; bash /tmp/b.sh | grep -v "^-rw"; bash /tmp/bl.sh | grep -v "^-rw"; for d in /home/claude/srv /home/claude/cli/game; do cp /tmp/stalinv-3.0.0.jar /tmp/stalraid-1.0.0.jar /tmp/stalloot-1.0.0.jar $d/mods/; done
for p in $(pgrep java); do kill $p; done; sleep 3; cd /home/claude/srv; (setsid bash run.sh < /tmp/srvin > /tmp/srv.log 2>&1 &); sleep 24; grep "Done (" /tmp/srv.log
cd /home/claude/cli/game; (NICK=tvink setsid bash ../run.sh > /tmp/cli.log 2>&1 &)
