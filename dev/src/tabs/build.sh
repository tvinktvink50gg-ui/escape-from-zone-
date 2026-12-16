#!/bin/bash
# сборка staltabs → /tmp/staltabs-1.0.0.jar
set -e
D=$(cd "$(dirname "$0")" && pwd); rm -rf /tmp/stb && mkdir -p /tmp/stb/obj /tmp/stb/pkg
CP="$(cat ~/w/abub/cp.txt)"
javac --release 17 -nowarn -encoding UTF-8 -d /tmp/stb/obj -cp "$CP" $(find $D/src -name "*.java") 2>&1 | grep -v "^Picked\|^Note" || true
java -cp ~/w/tools/rm:$(ls /opt/gradle-8.14.3/lib/asm*.jar|tr '\n' ':') Remap obf ~/w/tools/srg2moj.txt /tmp/stb/srg.jar /tmp/stb/obj /mnt/user-data/uploads/libraries/net/minecraft/client/1.20.1-20230612.114412/client-1.20.1-20230612.114412-srg.jar ~/w/moj/forge-1.20.1-47.1.106-universal.jar 2>&1 | grep -v Picked || true
cd /tmp/stb/pkg && cp -r $D/pkg/. . && unzip -qo /tmp/stb/srg.jar
rm -f /tmp/staltabs-1.0.0.jar && zip -qX /tmp/staltabs-1.0.0.jar META-INF/MANIFEST.MF && zip -qrX9 /tmp/staltabs-1.0.0.jar . -x META-INF/MANIFEST.MF
ls -l /tmp/staltabs-1.0.0.jar
