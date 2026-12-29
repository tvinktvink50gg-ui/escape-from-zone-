#!/bin/bash
# карта → проверка → jar → в лабораторию
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=; cd /home/claude/gz/dev/src/quarry; python3 gen.py > /tmp/gen.log 2>&1 || { tail -5 /tmp/gen.log | cut -c1-600; exit 1; }; tail -5 /tmp/gen.log | cut -c1-300; python3 walk.py | grep -v " есть"; rm -rf /tmp/qres/quarry; mkdir -p /tmp/qres/quarry; cp -r /home/claude/w/quarry/out/. /tmp/qres/quarry/; cp mod/res/META-INF/* /tmp/qres/META-INF/; CPF=/home/claude/b/cp_raid.txt bash /home/claude/b/mk.sh mod/src /tmp/qres /home/claude/w/stalquarry-1.0.0.jar 2>&1 | tail -1
