#!/bin/sh
# Сборка stalnpc без Gradle: свои исходники компилируются против текущего jar (переведённого в mojmap),
# затем переводятся в SRG (Remap obf) и вкладываются в копию текущего jar.
#   sh dev/src/npc/build.sh <текущий stalnpc.jar> <выход.jar>
# Нужны: /home/claude/inv/cp.txt (mojmap-classpath MC/Forge), ASM, client-…-srg.jar и forge-…-universal.jar.
set -e
IN=$(readlink -f "$1"); OUT=$(readlink -f "$2")
HERE=$(cd "$(dirname "$0")" && pwd); TOOLS="$HERE/../tools"
LIB=/mnt/user-data/uploads/libraries
SRG=$LIB/net/minecraft/client/1.20.1-20230612.114412/client-1.20.1-20230612.114412-srg.jar
FORGE=$LIB/net/neoforged/forge/1.20.1-47.1.106/forge-1.20.1-47.1.106-universal.jar
ASM=$(ls /opt/gradle-8.14.3/lib/asm*.jar | tr '\n' ':')
W=$(mktemp -d)
mkdir -p $W/rm $W/out $W/swap $W/jar
javac -nowarn -cp "$ASM" -d $W/rm "$TOOLS/rm/Remap.java"
java -cp "$W/rm:$ASM" Remap deobf "$TOOLS/srg2moj.txt" "$IN" $W/moj.jar
# CorpseHook зависит от мода corpse — его класс берём из текущего jar как есть
javac --release 17 -nowarn -encoding UTF-8 -proc:none -cp "$(cat /home/claude/inv/cp.txt):$W/moj.jar" -d $W/out $(find "$HERE/src" -name "*.java" ! -name CorpseHook.java)
(cd $W/out && zip -qr $W/own.jar .)
java -cp "$W/rm:$ASM" Remap obf "$TOOLS/srg2moj.txt" $W/srg.jar $W/out "$SRG" "$FORGE" "$IN"
(cd $W/jar && unzip -qo "$IN" && unzip -qo $W/srg.jar)
javac -nowarn -cp "$ASM" -d $W/swap "$HERE/swap/Swap2.java"
java -cp "$W/swap:$ASM" Swap2 $W/jar/ru/tvink/stalnpc/NpcEntity.class $W/jar/ru/tvink/stalnpc/NpcEntity.class
cp -r "$HERE/res/." $W/jar/ 2>/dev/null || true
rm -f "$OUT"; (cd $W/jar && zip -qr "$OUT" .)
echo "ok: $OUT"
