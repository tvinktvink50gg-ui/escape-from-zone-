#!/bin/bash
# сборка stalhouse: build.sh <папка libraries> [tacz.jar] [/tmp/moj] → /tmp/stalhouse-1.0.0.jar
set -e
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=
L="$1"; D="$(cd "$(dirname "$0")" && pwd)"; M="${3:-/tmp/moj}"; W=/tmp/stalhouse_build; rm -rf $W; mkdir -p $W/{rm,obj,apk}
A=$(ls /opt/gradle-*/lib/asm*.jar 2>/dev/null | tr '\n' ':')$(ls "$L"/org/ow2/asm/*/9.*/*.jar 2>/dev/null | tr '\n' ':'); S="$D/../tools/srg2moj.txt"
SRG="$(find -L "$L" -name 'client-1.20.1-*-srg.jar') $(find -L "$L" -name 'forge-1.20.1-47*-universal.jar' | tail -1)"
javac -nowarn -d $W/rm -cp "$A" "$D/../tools/rm/Remap.java"
CP=$(printf '%s:' $M/forge*client.jar $M/client*.jar $M/forge*universal.jar)$(find -L "$L" -name '*.jar' | grep -v 'srg.jar\|forge-1.20.1' | tr '\n' ':')
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "$CP" $(find "$D/src" -name '*.java')
java -cp $W/rm:$A Remap obf "$S" $W/srg.jar $W/obj $SRG
python3 "$D/res_gen.py" $W/apk && cd $W/apk && cp -r "$D/res/." . && unzip -qo $W/srg.jar; O=/tmp/stalhouse-1.0.0.jar; rm -f $O; [ -f META-INF/MANIFEST.MF ] && zip -qX $O META-INF/MANIFEST.MF; zip -qrX9 $O . -x META-INF/MANIFEST.MF; ls -l $O
