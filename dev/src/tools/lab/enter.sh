# дождаться меню и подключиться (с повтором, если «Timed out»)
for i in $(seq 1 45); do grep -q "Sound engine started\|Error starting SoundSystem" /tmp/cli.log && break; sleep 2; done; sleep 26; bash /tmp/x.sh c 640 344 s 3; bash /tmp/join.sh
for k in 1 2 3 4; do for i in $(seq 1 12); do grep -q "joined the game" /tmp/srv.log && break 2; sleep 3; done; bash /tmp/x.sh c 640 418 s 2; bash /tmp/join.sh; done; sleep 5; grep "joined the game" /tmp/srv.log
