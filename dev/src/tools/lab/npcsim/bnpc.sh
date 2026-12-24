#!/bin/sh
# собрать stalnpc и положить в симуляцию
export JAVA_TOOL_OPTIONS=; unset _JAVA_OPTIONS; cd /home/claude/escape-from-zone-
sh dev/src/npc/build.sh /home/claude/sim/base/stalnpc-base.jar /tmp/npc/stalnpc-new.jar 2>&1 | grep -v "Picked\|^Note" && cp /tmp/npc/stalnpc-new.jar /tmp/mc/game/mods/stalnpc-1.20.1-1.0.0.jar
