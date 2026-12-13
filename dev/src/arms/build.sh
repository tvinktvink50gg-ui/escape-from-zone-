#!/bin/bash
# сборка stalarms: компиляция → SRG → jar в /tmp/stalarms-1.0.0.jar
set -e
cd ~/w/arms && rm -rf obj && mkdir obj
CP="$(cat ~/w/abub/cp.txt)"
javac --release 17 -nowarn -encoding UTF-8 -d obj -cp "$HOME/w/stalwind/mstubcls:$CP" $(find src -name "*.java") 2>&1 | grep -v "^Picked\|^Note" || true
rm -rf obj/org
java -cp ~/w/tools/rm:$(ls /opt/gradle-8.14.3/lib/asm*.jar|tr '\n' ':') Remap obf ~/w/tools/srg2moj.txt /tmp/arms_srg.jar obj /mnt/user-data/uploads/libraries/net/minecraft/client/1.20.1-20230612.114412/client-1.20.1-20230612.114412-srg.jar ~/w/moj/forge-1.20.1-47.1.106-universal.jar 2>&1 | grep -v Picked || true
rm -rf /tmp/apk && mkdir /tmp/apk && cd /tmp/apk
unzip -qo /tmp/stalarms-1.0.0.jar -x 'ru/*' 'assets/*' && unzip -qo /tmp/arms_srg.jar && cp -r /tmp/arms_res/assets .
rm -f /tmp/stalarms-1.0.0.jar && zip -qX /tmp/stalarms-1.0.0.jar META-INF/MANIFEST.MF && zip -qrX9 /tmp/stalarms-1.0.0.jar . -x META-INF/MANIFEST.MF
cp /tmp/stalarms-1.0.0.jar /mnt/user-data/outputs/ && ls -l /tmp/stalarms-1.0.0.jar
