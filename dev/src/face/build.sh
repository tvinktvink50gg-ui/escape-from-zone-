#!/bin/bash
# сборка stalface: build.sh <папка libraries игрока> [tacz.jar] [/tmp/moj] → /tmp/stalface-1.0.0.jar
# /tmp/moj — client/forge, переведённые Remap deobf; нет — переведёт сам
set -e
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
L="$1"; D="$(cd "$(dirname "$0")" && pwd)"; TZ="${2:-/mnt/user-data/uploads/1.20.1-neoforge/minecraft/mods/tacz-forge-1.20.1-1.2.0-hotfix.jar}"; M="${3:-/tmp/moj}"
W=/tmp/stalface_build; rm -rf $W; mkdir -p $W/{rm,obj,apk} $M
A=$(ls /opt/gradle-*/lib/asm*.jar | tr '\n' ':'); S="$D/../tools/srg2moj.txt"
SRG="$(find -L "$L" -name 'client-1.20.1-*-srg.jar') $(find -L "$L" -name 'forge-1.20.1-47.4.28-client.jar') $(find -L "$L" -name 'forge-1.20.1-47.4.28-universal.jar')"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Remap.java"
for f in $SRG $TZ; do [ -f $M/$(basename $f) ] || java -cp $W/rm:$A Remap deobf "$S" $f $M/$(basename $f); done
LW=/home/claude/cli/lw; CP=$(ls $LW/*.jar 2>/dev/null | tr "\n" ":")$(printf '%s:' $M/forge*client.jar $M/forge*universal.jar $M/client*.jar $M/tacz*.jar)$(find -L "$L" -name '*.jar' | grep -v 'srg.jar\|forge-1.20.1' | tr '\n' ':')
# движения — та же математика, что у НПС
for f in NpcPose:Skel Man:Man Holds:Holds GunShape:GunShape; do sed 's/^package .*/package ru.tvink.stalface.client;/; s/ru.tvink.stalnpc.ai.client/ru.tvink.stalface.client/; s/\bNpcPose\b/Skel/g' "$D/../npc/src/ru/tvink/stalnpc/ai/client/${f%%:*}.java" > "$D/src/ru/tvink/stalface/client/${f##*:}.java"; done
cp "$D/../npc/res/gunshape.txt" "$D/pkg/gunshape.txt"
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "$CP" $(find "$D/src" -name '*.java')
java -cp $W/rm:$A Remap obf "$S" $W/srg.jar $W/obj $SRG $TZ
cd $W/apk && cp -r "$D/pkg/." . && unzip -qo $W/srg.jar
O=/tmp/stalface-1.0.0.jar; rm -f $O && zip -qX $O META-INF/MANIFEST.MF && zip -qrX9 $O . -x META-INF/MANIFEST.MF
ls -l $O

# картинки лиц — отдельным файлом: вместе не влезают в 25 МБ
rm -rf $W/sk && mkdir -p $W/sk && cd $W/sk && cp -r "$D/skins/." .
O=/tmp/stalface-skins-1.0.0.jar; rm -f $O && zip -qX $O META-INF/MANIFEST.MF && zip -qrX0 $O . -x META-INF/MANIFEST.MF
ls -l $O
