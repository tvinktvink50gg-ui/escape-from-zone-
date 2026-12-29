#!/bin/bash
# свет в карты: последний шаг после qb.sh и zb.sh. Сервер (/home/claude/srv) раскладывает карты в новый мир, игра считает свет, light.py кладёт его в карты, jar собираются заново. Нужны готовые staldecor/stalstyle/stalraid в srv/mods.
set -e; T=$(cd "$(dirname "$0")" && pwd); S=/home/claude/srv; W=/home/claude/w; export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS= CPF=/home/claude/b/cp_raid.txt
bash /home/claude/b/mk.sh $T/src $T/res $S/mods/stallight.jar | tail -1; cp $W/stal{quarry,maps}-1.0.0.jar $S/mods/; mkdir -p /tmp/light; rm -f /tmp/light/*.gz; printf 'quarry 384 0 64 80\nzona 576 0 64 64\nlager 704 0 32 32\n' > /tmp/light/areas.txt
cd $S; [ -d world ] && mv world /tmp/world_$$; sed -i 's/max-tick-time=.*/max-tick-time=-1/' server.properties; MEM=${MEM:-4200M} timeout 900 bash run.sh > /tmp/light.log 2>&1 < /dev/null || true; rm -f mods/stallight.jar; rm -rf world; [ -d /tmp/world_$$ ] && mv /tmp/world_$$ world; grep "LIGHT всё\|LIGHT нет" /tmp/light.log
python3 $T/light.py /tmp/qres/quarry/region /tmp/light/quarry.gz; for k in zona lager; do python3 $T/light.py /tmp/zres/maps/$k/region /tmp/light/$k.gz; done
bash /home/claude/b/mk.sh $T/../../quarry/mod/src /tmp/qres $W/stalquarry-1.0.0.jar | tail -1; bash $W/zb.sh jar
