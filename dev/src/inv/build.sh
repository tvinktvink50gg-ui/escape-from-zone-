#!/bin/bash
# сборка stalinv: build.sh <папка libraries> [готовые mojmap-джары /tmp/moj] → /tmp/stalinv-3.0.0.jar   (ресурсы — res_gen.py)
set -e
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
L="$1"; M="${2:-/tmp/moj}"; D="$(cd "$(dirname "$0")" && pwd)"; W=/tmp/stalinv_build; rm -rf $W; mkdir -p $W/{rm,obj,apk}
A=$(ls /opt/gradle-*/lib/asm*.jar | tr '\n' ':'); S="$D/../tools/srg2moj.txt"
SRG="${SRG:-$(find -L "$L" -name 'client-1.20.1-*-srg.jar') $(find -L "$L" -name 'forge-1.20.1-47.4.28-client.jar') $(find -L "$L" -name 'forge-1.20.1-47.4.28-universal.jar')}"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Remap.java"
CP=$(printf '%s:' $M/forge*client.jar $M/forge*universal.jar $M/client*.jar)$(find -L "$L" -name '*.jar' | grep -v 'srg.jar\|forge-1.20.1\|net/minecraft/' | tr '\n' ':')
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "$CP" $(find "$D/src" -name '*.java')
java -cp $W/rm:$A Remap obf "$S" $W/srg.jar $W/obj $SRG
cd $W/apk && cp -r "$D/res/." . && unzip -qo $W/srg.jar
rm -f /tmp/stalinv-3.0.0.jar && zip -qX /tmp/stalinv-3.0.0.jar META-INF/MANIFEST.MF && zip -qrX9 /tmp/stalinv-3.0.0.jar . -x META-INF/MANIFEST.MF
ls -l /tmp/stalinv-3.0.0.jar
