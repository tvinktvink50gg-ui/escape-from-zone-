#!/bin/bash
# сборка stalguntune → /tmp/stalguntune-1.0.0.jar
set -e
D=$(cd "$(dirname "$0")" && pwd); rm -rf /tmp/sgt && mkdir -p /tmp/sgt/obj /tmp/sgt/pkg
CP="$(cat ~/w/abub/cp.txt)"
javac --release 17 -proc:none -nowarn -encoding UTF-8 -d /tmp/sgt/obj -cp "$CP:/mnt/user-data/uploads/1.20.1-neoforge/minecraft/mods/tacz-forge-1.20.1-1.2.0-hotfix.jar:/opt/gradle-8.14.3/lib/gson-2.10.jar" $(find $D/src -name "*.java") 2>&1 | grep -v "^Picked\|^Note" || true
java -cp ~/w/tools/rm:$(ls /opt/gradle-8.14.3/lib/asm*.jar|tr '\n' ':') Remap obf ~/w/tools/srg2moj.txt /tmp/sgt/srg.jar /tmp/sgt/obj /mnt/user-data/uploads/libraries/net/minecraft/client/1.20.1-20230612.114412/client-1.20.1-20230612.114412-srg.jar ~/w/moj/forge-1.20.1-47.1.106-universal.jar 2>&1 | grep -v Picked || true
cd /tmp/sgt/pkg && cp -r $D/pkg/. . && unzip -qo /tmp/sgt/srg.jar
rm -f /tmp/stalguntune-1.0.0.jar && zip -qX /tmp/stalguntune-1.0.0.jar META-INF/MANIFEST.MF && zip -qrX9 /tmp/stalguntune-1.0.0.jar . -x META-INF/MANIFEST.MF
ls -l /tmp/stalguntune-1.0.0.jar
