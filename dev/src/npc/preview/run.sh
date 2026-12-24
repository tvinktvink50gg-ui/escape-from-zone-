#!/bin/sh
# Посмотреть позы без игры: sh run.sh <body_default.bin> <скин.png> <папка *.quads (guns.py)> <выход.png> [poses|gait]
H=$(cd "$(dirname "$0")" && pwd); J=/mnt/user-data/uploads/libraries/org/joml/joml/1.10.5/joml-1.10.5.jar
W=$(mktemp -d); javac -nowarn -encoding UTF-8 -cp $J -d $W "$H/../src/ru/tvink/stalnpc/ai/client/NpcPose.java" "$H/../src/ru/tvink/stalnpc/ai/client/Man.java" "$H/../src/ru/tvink/stalnpc/ai/client/Holds.java" "$H/../src/ru/tvink/stalnpc/ai/client/GunShape.java" "$H/Preview.java" 2>&1 | grep -v Picked
java -Djava.awt.headless=true -cp $J:$W:$H/../res Preview "$@" 2>&1 | grep -v Picked
