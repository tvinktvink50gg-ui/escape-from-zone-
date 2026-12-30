#!/bin/bash
# сборка staledit: build.sh <папка libraries> [/tmp/moj] → /tmp/staledit-1.0.0.jar   (нужны исходники decor, loot, inv, raid рядом)
set -e
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
L="$1"; M="${2:-/tmp/moj}"; D="$(cd "$(dirname "$0")" && pwd)"; W=/tmp/staledit_build; rm -rf $W; mkdir -p $W/{rm,obj,apk,dep}
A=$(ls /opt/gradle-*/lib/asm*.jar | tr '\n' ':'); S="$D/../tools/srg2moj.txt"
SRG="$(find -L "$L" -name 'client-1.20.1-*-srg.jar') $(find -L "$L" -name 'forge-1.20.1-47.4.28-client.jar') $(find -L "$L" -name 'forge-1.20.1-47.4.28-universal.jar')"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Remap.java"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Open.java"; java -cp $W/rm:$A Open $W/open 'net/minecraft/world/level/block/entity/BlockEntityType$BlockEntitySupplier' $M/forge*client.jar $M/client*.jar
CP=${GL:-/home/claude/cli/lw/lwjgl-opengl.jar}:$W/open:$(printf '%s:' $M/forge*client.jar $M/forge*universal.jar $M/client*.jar $M/tacz*.jar)$(find -L "$L" -name '*.jar' | grep -v 'srg.jar\|forge-1.20.1\|net/minecraft/' | tr '\n' ':')
for m in decor inv loot raid; do javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/dep -cp "$W/dep:$CP" $(find "$D/../$m/src" -name '*.java'); done
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "$W/dep:$CP" $(find "$D/src" -name '*.java')
java -cp $W/rm:$A Remap obf "$S" $W/srg.jar $W/obj $SRG
cd $W/apk && cp -r "$D/res/." . && unzip -qo $W/srg.jar
O=/tmp/staledit-1.0.0.jar; rm -f $O && zip -qX $O META-INF/MANIFEST.MF && zip -qrX9 $O . -x META-INF/MANIFEST.MF
ls -l $O
