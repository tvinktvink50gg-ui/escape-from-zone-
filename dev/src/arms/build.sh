#!/bin/bash
# сборка stalarms: build.sh <папка libraries игрока> <старый stalarms.jar> → /tmp/stalarms-1.0.0.jar
# нужны из libraries: client-…-srg, forge-1.20.1-47.4.28 client+universal, fmlcore, fmlloader, javafmllanguage, eventbus, forgespi, mergetool-api, joml, slf4j, mixin 0.8.5
set -e
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
L="$1"; OLD="$2"; D="$(cd "$(dirname "$0")" && pwd)"; W=/tmp/stalarms_build; rm -rf $W; mkdir -p $W/{rm,moj,obj,apk}
A=$(ls /opt/gradle-*/lib/asm*.jar | tr '\n' ':'); S="$D/../tools/srg2moj.txt"
SRG="$(find "$L" -name 'client-1.20.1-*-srg.jar') $(find "$L" -name 'forge-1.20.1-47.4.28-client.jar') $(find "$L" -name 'forge-1.20.1-47.4.28-universal.jar')"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Remap.java"
for f in $SRG; do java -cp $W/rm:$A Remap deobf "$S" $f $W/moj/$(basename $f); done
CP=$(ls $W/moj/forge*client.jar $W/moj/forge*universal.jar $W/moj/client*.jar | tr '\n' ':')$(find "$L" -name '*.jar' | grep -v 'srg.jar\|forge-1.20.1' | tr '\n' ':')
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "$CP" $(find "$D/src" -name '*.java')
java -cp $W/rm:$A Remap obf "$S" $W/srg.jar $W/obj $SRG
cd $W/apk && unzip -qo "$OLD" -x 'ru/*' && unzip -qo $W/srg.jar
rm -f /tmp/stalarms-1.0.0.jar && zip -qX /tmp/stalarms-1.0.0.jar META-INF/MANIFEST.MF && zip -qrX9 /tmp/stalarms-1.0.0.jar . -x META-INF/MANIFEST.MF
ls -l /tmp/stalarms-1.0.0.jar
