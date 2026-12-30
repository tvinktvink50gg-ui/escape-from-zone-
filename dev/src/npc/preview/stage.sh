#!/bin/sh
# stage.sh <сцена.txt> [выход.jpg] — люди в снаряжении без игры (Stage.java); пушки: meshguns.py → $GUNS
H=$(cd "$(dirname "$0")" && pwd); L=${LIB:-/home/claude/srv/libraries}; G=${GUNS:-/home/claude/w/stage/guns}; C=$(find $L -name 'joml-1.10.5.jar' -o -name 'gson-2.10*.jar' | tr '\n' ':'); W=/tmp/stage_cls; mkdir -p $W
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
javac -nowarn -encoding UTF-8 -cp $C -d $W "$H/../src/ru/tvink/stalnpc/ai/client/NpcPose.java" "$H/../src/ru/tvink/stalnpc/ai/client/Man.java" "$H/../src/ru/tvink/stalnpc/ai/client/Holds.java" "$H/../src/ru/tvink/stalnpc/ai/client/GunShape.java" "$H/../../face/src/ru/tvink/stalface/client/Snood.java" "$H/Stage.java" 2>&1 | grep -v "Picked\|^Note" 
java -Xmx1500m -Djava.awt.headless=true -cp $C:$W:$H/../res Stage "$H/../.." $G "$1" "${2:-/tmp/st.jpg}" 2>&1 | grep -v Picked
