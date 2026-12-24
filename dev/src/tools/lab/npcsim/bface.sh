#!/bin/sh
# собрать stalface («люди») под симуляцию
export JAVA_TOOL_OPTIONS=; unset _JAVA_OPTIONS; D=/home/claude/escape-from-zone-/dev/src/face; W=/tmp/facesim; rm -rf $W; mkdir -p $W/obj
L=/mnt/user-data/uploads/libraries; ASM=$(ls /opt/gradle-8.14.3/lib/asm*.jar | tr '\n' ':'); T=/tmp/mc/game/mods; TZ=$(ls $T/tacz-forge*.jar $T/tacz-1*.jar 2>/dev/null | head -1)
[ -f /home/claude/sim/tacz-moj.jar ] || java -cp /tmp/rm:$ASM Remap deobf $D/../tools/srg2moj.txt $TZ /home/claude/sim/tacz-moj.jar
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d $W/obj -cp "/home/claude/sim/tacz-moj.jar:$(cat /home/claude/inv/cp.txt)" $(find $D/src -name '*.java') 2>&1 | grep -v "^Note"
java -cp /tmp/rm:$ASM Remap obf $D/../tools/srg2moj.txt $W/srg.jar $W/obj $L/net/minecraft/client/1.20.1-20230612.114412/client-1.20.1-20230612.114412-srg.jar $L/net/neoforged/forge/1.20.1-47.1.106/forge-1.20.1-47.1.106-universal.jar $TZ
cp -r $D/pkg $W/apk; cd $W/apk; unzip -qo ../srg.jar; rm -f ../f.jar; zip -qX ../f.jar META-INF/MANIFEST.MF; zip -qrX ../f.jar . -x META-INF/MANIFEST.MF; cp ../f.jar $T/stalface-1.0.0.jar; ls -l ../f.jar
