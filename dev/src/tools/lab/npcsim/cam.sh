cd /home/claude/escape-from-zone-; export JAVA_TOOL_OPTIONS=; unset _JAVA_OPTIONS
L=/mnt/user-data/uploads/libraries; ASM=$(ls /opt/gradle-8.14.3/lib/asm*.jar | tr '\n' ':')
rm -rf /tmp/cam && mkdir -p /tmp/cam/obj && cp -r dev/src/cam/pkg /tmp/cam/pkg && javac --release 17 -nowarn -encoding UTF-8 -proc:none -d /tmp/cam/obj -cp "/opt/gradle-8.14.3/lib/gson-2.10.jar:$(cat /home/claude/inv/cp.txt)" dev/src/cam/src/ru/tvink/stalcam/*.java 2>&1 | grep -v "Picked\|Note"
java -cp /tmp/rm:$ASM Remap obf dev/src/tools/srg2moj.txt /tmp/cam/srg.jar /tmp/cam/obj $L/net/minecraft/client/1.20.1-20230612.114412/client-1.20.1-20230612.114412-srg.jar $L/net/neoforged/forge/1.20.1-47.1.106/forge-1.20.1-47.1.106-universal.jar 2>&1 | grep -v Picked
cd /tmp/cam/pkg && rm -rf ru && unzip -qo ../srg.jar && rm -f ../c.jar && zip -qX ../c.jar META-INF/MANIFEST.MF && zip -qrX ../c.jar . -x META-INF/MANIFEST.MF
cp ../c.jar /tmp/mc/game/mods/stalcam-1.0.0.jar; ls -l ../c.jar
