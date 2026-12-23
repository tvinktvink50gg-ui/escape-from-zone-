#!/bin/bash
# сборка stalmut: build.sh <папка libraries> [готовые mojmap-джары /tmp/moj] → /tmp/stalmut-2.0.0.jar   (ресурсы — rig.py, res_gen.py)
set -e
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
L="$1"; M="${2:-/tmp/moj}"; D="$(cd "$(dirname "$0")" && pwd)"; W=/tmp/stalmut_build; rm -rf $W; mkdir -p $W/{rm,obj,apk}
A=$(ls /opt/gradle-*/lib/asm*.jar | tr '\n' ':'); S="$D/../tools/srg2moj.txt"
SRG="${SRG:-$(find "$L" -name 'client-1.20.1-*-srg.jar') $(find "$L" -name 'forge-1.20.1-47.4.28-client.jar') $(find "$L" -name 'forge-1.20.1-47.4.28-universal.jar')}"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Remap.java"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Open.java"; java -cp $W/rm:$A Open $W/open 'net/minecraft/world/level/block/entity/BlockEntityType$BlockEntitySupplier' $M/forge*client.jar $M/client*.jar
CP=$W/open:$(printf '%s:' $M/forge*client.jar $M/forge*universal.jar $M/client*.jar)$(find "$L" -name '*.jar' | grep -v 'srg.jar\|forge-1.20.1\|net/minecraft/' | tr '\n' ':')
  javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "$CP" $(find "$D/src" -name '*.java')
java -cp $W/rm:$A Remap obf "$S" $W/srg.jar $W/obj $SRG
cd $W/apk && cp -r "$D/res/." . && unzip -qo $W/srg.jar
rm -f /tmp/stalmut-2.0.0.jar && zip -qX /tmp/stalmut-2.0.0.jar META-INF/MANIFEST.MF && zip -qrX9 /tmp/stalmut-2.0.0.jar . -x META-INF/MANIFEST.MF
ls -l /tmp/stalmut-2.0.0.jar
