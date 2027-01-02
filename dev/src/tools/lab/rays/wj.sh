# wj.sh — дождаться входа (сам нажимает «сетевая», если застряли)
for i in $(seq 32); do grep -aq "tvink joined" /tmp/srv.log && { sleep 7; echo joined; exit 0; }; sleep 3; done; echo no; exit 1
