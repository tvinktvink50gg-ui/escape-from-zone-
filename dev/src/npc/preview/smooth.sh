#!/bin/sh
# smooth.sh [box|man|both] [сценарий] — измерить плавность анимаций (Smooth.java)
H=$(cd "$(dirname "$0")" && pwd); J=${JOML:-$(find /mnt/user-data/uploads/libraries /home/claude/srv/libraries -name 'joml-1.10.5.jar' 2>/dev/null | head -1)}; W=/tmp/smooth_cls; mkdir -p $W; export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
C="$H/../src/ru/tvink/stalnpc/ai/client"; javac -nowarn -encoding UTF-8 -cp $J -d $W $C/NpcPose.java $C/Man.java $C/Holds.java $C/GunShape.java "$H/Smooth.java" 2>&1 | grep -v "Picked\|^Note"
java -Dfile.encoding=UTF-8 -Dsun.jnu.encoding=UTF-8 -cp "$J:$W:$H/../res" Smooth "$@" 2>&1 | grep -v Picked
