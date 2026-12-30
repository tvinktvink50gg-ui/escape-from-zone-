#!/bin/bash
# сборка stalarmor: build.sh <папка libraries игрока> [tacz.jar] [/tmp/moj] → /tmp/stalarmor-1.0.0.jar
# /tmp/moj — client/forge, переведённые Remap deobf; нет — переведёт сам
set -e
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
L="$1"; D="$(cd "$(dirname "$0")" && pwd)"; TZ="${2:-/mnt/user-data/uploads/1.20.1-neoforge/minecraft/mods/tacz-forge-1.20.1-1.2.0-hotfix.jar}"; M="${3:-/tmp/moj}"
W=/tmp/stalarmor_build; rm -rf $W; mkdir -p $W/{rm,obj,apk} $M
A=$(ls /opt/gradle-*/lib/asm*.jar | tr '\n' ':'); S="$D/../tools/srg2moj.txt"
SRG="$(find -L "$L" -name 'client-1.20.1-*-srg.jar') $(find -L "$L" -name 'forge-1.20.1-47.4.28-client.jar') $(find -L "$L" -name 'forge-1.20.1-47.4.28-universal.jar')"
MD="${MODS:-/mnt/user-data/uploads/1.20.1-neoforge/minecraft/mods}"; EX="$(ls $MD/stalarts-*.jar $MD/geckolib-*.jar 2>/dev/null)"   # заражение считает stalarts
javac -d $W/rm -cp "$A" "$D/../tools/rm/Remap.java"
for f in $SRG $TZ $EX; do [ -f $M/$(basename $f) ] || java -cp $W/rm:$A Remap deobf "$S" $f $M/$(basename $f); done
CP=$(printf '%s:' $M/forge*client.jar $M/forge*universal.jar $M/client*.jar $M/tacz*.jar $M/stalarts*.jar $M/geckolib*.jar)$(find -L "$L" -name '*.jar' | grep -v 'srg.jar\|forge-1.20.1' | tr '\n' ':')
mkdir -p $W/dep; javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/dep -cp "/home/claude/cli/lw/lwjgl-opengl.jar:/tmp/stalloot_build/open:$CP" $(find "$D/../inv/src" "$D/../loot/src" -name '*.java')
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "$W/dep:/tmp/stalface-1.0.0.jar:$CP" $(find "$D/src" -name '*.java')
java -cp $W/rm:$A Remap obf "$S" $W/srg.jar $W/obj $SRG $TZ $EX
cd $W/apk && cp -r "$D/pkg/." . && python3 "$D/squeeze.py" assets/stalarmor && rm -f assets/stalarmor/textures/vest/*.png && unzip -qo $W/srg.jar
O=/tmp/stalarmor-1.0.0.jar; rm -f $O && zip -qX $O META-INF/MANIFEST.MF && zip -qrX9 $O . -x META-INF/MANIFEST.MF
ls -l $O
