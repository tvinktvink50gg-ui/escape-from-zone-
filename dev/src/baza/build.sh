#!/bin/bash
# сборка stalbase: build.sh <папка libraries> [/tmp/moj] → /tmp/stalbase-1.0.0.jar. Сначала bgen.py (карта, люди, убежище) и собранные raid и inv
set -e
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
L="$1"; M="${2:-/tmp/moj}"; D="$(cd "$(dirname "$0")" && pwd)"; W=/tmp/stalbase_build; rm -rf $W; mkdir -p $W/{rm,dep,obj,apk}; G="${BAZA:-/home/claude/w/baza/out}"
A=$(ls /opt/gradle-*/lib/asm*.jar | tr '\n' ':'); S="$D/../tools/srg2moj.txt"; SRG="$(find "$L" -name 'client-1.20.1-*-srg.jar') $(find "$L" -name 'forge-1.20.1-47.4.28-client.jar') $(find "$L" -name 'forge-1.20.1-47.4.28-universal.jar')"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Remap.java"
CP=$(printf '%s:' $M/forge*client.jar $M/forge*universal.jar $M/client*.jar $M/tacz*.jar)$(find "$L" -name '*.jar' | grep -v 'srg.jar\|forge-1.20.1\|net/minecraft/' | tr '\n' ':')$(ls /tmp/curios*.jar /home/claude/cli/game/mods/curios*.jar 2>/dev/null | tr '\n' ':')
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "$CP" -sourcepath "$D/mod/src:$D/../raid/src:$D/../inv/src" $(find "$D/mod/src" -name '*.java'); rm -rf $W/obj/ru/stalker $W/obj/ru/tvink/stalraid
java -cp $W/rm:$A Remap obf "$S" $W/srg.jar $W/obj $SRG
cd $W/apk && cp -r "$D/mod/res/." . && unzip -qo $W/srg.jar; mkdir -p base; cp $G/base.json $G/shelter.nbt $G/region/r.25.0.mca base/; O=/tmp/stalbase-1.0.0.jar; rm -f $O; zip -qX $O META-INF/MANIFEST.MF; zip -qrX9 $O . -x META-INF/MANIFEST.MF; ls -l $O
