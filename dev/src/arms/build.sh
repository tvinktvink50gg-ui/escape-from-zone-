#!/bin/bash
# сборка stalarms: build.sh <папка libraries игрока> <старый stalarms.jar (меш и картинка рук)> [tacz.jar] [/tmp/moj] → /tmp/stalarms-2.0.0.jar
# /tmp/moj — client/forge, переведённые Remap deobf; нет — переведёт сам
set -e
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
L="$1"; OLD="$2"; D="$(cd "$(dirname "$0")" && pwd)"; TZ="${3:-/mnt/user-data/uploads/1.20.1-neoforge/minecraft/mods/tacz-forge-1.20.1-1.2.0-hotfix.jar}"; M="${4:-/tmp/moj}"
W=/tmp/stalarms_build; rm -rf $W; mkdir -p $W/{rm,obj,apk} $M
A=$(ls /opt/gradle-*/lib/asm*.jar | tr '\n' ':'); S="$D/../tools/srg2moj.txt"
SRG="$(find "$L" -name 'client-1.20.1-*-srg.jar') $(find "$L" -name 'forge-1.20.1-47.4.28-client.jar') $(find "$L" -name 'forge-1.20.1-47.4.28-universal.jar')"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Remap.java"
for f in $SRG $TZ; do [ -f $M/$(basename $f) ] || java -cp $W/rm:$A Remap deobf "$S" $f $M/$(basename $f); done
CP=$(printf '%s:' $M/forge*client.jar $M/forge*universal.jar $M/client*.jar $M/tacz*.jar)$(find "$L" -name '*.jar' | grep -v 'srg.jar\|forge-1.20.1' | tr '\n' ':')
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "/tmp/stalface-1.0.0.jar:$CP" $(find "$D/src" -name '*.java')
java -cp $W/rm:$A Remap obf "$S" $W/srg.jar $W/obj $SRG $TZ
cd $W/apk && unzip -qo "$OLD" 'assets/*' pack.mcmeta && cp -r "$D/pkg/." . && unzip -qo $W/srg.jar
O=/tmp/stalarms-2.0.0.jar; rm -f $O && zip -qX $O META-INF/MANIFEST.MF && zip -qrX9 $O . -x META-INF/MANIFEST.MF
ls -l $O
