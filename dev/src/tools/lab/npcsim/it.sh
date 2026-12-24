#!/bin/sh
# сборка, перезапуск, задания подряд
cd /home/claude/sim; export JAVA_TOOL_OPTIONS=; unset _JAVA_OPTIONS
python3 mkjobs.py && sh bnpc.sh 2>&1 | tail -15 | tee /tmp/b.txt; grep -q "^ok" /tmp/b.txt || exit 1
./up.sh; ./wait.sh; for j in "$@"; do python3 sim.py run $j 66; done
