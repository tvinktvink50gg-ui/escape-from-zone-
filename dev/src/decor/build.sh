#!/bin/bash
# сборка staldecor: build.sh <папка libraries> [tacz.jar] [/tmp/moj] → /tmp/staldecor-1.0.0.jar
set -e
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
L="$1"; D="$(cd "$(dirname "$0")" && pwd)"; TZ="${2:-/mnt/user-data/uploads/1.20.1-neoforge/minecraft/mods/tacz-forge-1.20.1-1.2.0-hotfix.jar}"; M="${3:-/tmp/moj}"
W=/tmp/staldecor_build; rm -rf $W; mkdir -p $W/{rm,obj,apk}
[ -f "$TZ" ] || TZ=
A=$(ls /opt/gradle-*/lib/asm*.jar | tr '\n' ':'); S="$D/../tools/srg2moj.txt"
SRG="$(find -L "$L" -name 'client-1.20.1-*-srg.jar') $(find -L "$L" -name 'forge-1.20.1-47.4.28-client.jar') $(find -L "$L" -name 'forge-1.20.1-47.4.28-universal.jar')"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Remap.java"
javac -d $W/rm -cp "$A" "$D/../tools/rm/Open.java"; java -cp $W/rm:$A Open $W/open 'net/minecraft/world/level/block/entity/BlockEntityType$BlockEntitySupplier' $M/forge*client.jar $M/client*.jar
CP=$W/open:$(printf '%s:' $M/forge*client.jar $M/forge*universal.jar $M/client*.jar $M/tacz*.jar)$(find -L "$L" -name '*.jar' | grep -v 'srg.jar\|forge-1.20.1' | tr '\n' ':')
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "$CP" $(find "$D/src" -name '*.java')
java -cp $W/rm:$A Remap obf "$S" $W/srg.jar $W/obj $SRG $TZ
cd $W/apk && cp -r "${DRES:-/home/claude/w/decor/res}/." . && cp -r "$D/res/." . && unzip -qo $W/srg.jar
O=/tmp/staldecor-1.0.0.jar; rm -f $O && zip -qX $O META-INF/MANIFEST.MF && zip -qrX9 $O . -x META-INF/MANIFEST.MF
ls -l $O
