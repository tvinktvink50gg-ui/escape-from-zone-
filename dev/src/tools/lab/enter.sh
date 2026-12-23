# дождаться меню и подключиться
for i in $(seq 1 45); do grep -q "Sound engine started\|Error starting SoundSystem" /tmp/cli.log && break; sleep 2; done; sleep 9; bash /tmp/x.sh c 640 344 s 3; bash /tmp/join.sh; sleep 5; grep "joined the game" /tmp/srv.log
