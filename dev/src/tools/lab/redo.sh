# пересборка и перезапуск клиента (и сервера при SRV=1)
bash /tmp/b.sh | grep -v "^-rw"; pkill -f fml.forgeclient.userdev; pkill -f "username"; for p in $(pgrep java); do tr '\0' ' ' < /proc/$p/cmdline | grep -q "cli/lw\|forgeclient" && kill $p; done
if [ "$SRV" = 1 ]; then echo stop > /tmp/srvin; sleep 7; rm -rf /home/claude/srv/world/dimensions/stalraid /home/claude/srv/world/stalraid_*; fi
cp /tmp/stalraid-1.0.0.jar /home/claude/srv/mods/; cp /tmp/stalraid-1.0.0.jar /home/claude/cli/game/mods/
if [ "$SRV" = 1 ]; then cd /home/claude/srv; (setsid bash run.sh < /tmp/srvin > /tmp/srv.log 2>&1 &); sleep 14; fi
cd /home/claude/cli/game; (NICK=tvink setsid bash ../run.sh --quickPlayMultiplayer localhost:25565 > /tmp/cli.log 2>&1 &)
for i in $(seq 1 45); do sleep 2; grep -q "tvink joined" <(tail -c 1500 /tmp/srv.log) && [ $i -gt 8 ] && break; done; sleep 8
