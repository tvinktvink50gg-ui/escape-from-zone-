#!/bin/bash
set -e
cd ~/w/cam && rm -rf obj && mkdir obj
CP="$(cat ~/w/abub/cp.txt)"
javac --release 17 -nowarn -encoding UTF-8 -d obj -cp "/opt/gradle-8.14.3/lib/gson-2.10.jar:$CP" src/ru/tvink/stalcam/*.java 2>&1 | grep -v "^Picked\|^Note" || true
java -cp ~/w/tools/rm:$(ls /opt/gradle-8.14.3/lib/asm*.jar|tr '\n' ':') Remap obf ~/w/tools/srg2moj.txt /tmp/cam_srg.jar obj /mnt/user-data/uploads/libraries/net/minecraft/client/1.20.1-20230612.114412/client-1.20.1-20230612.114412-srg.jar ~/w/moj/forge-1.20.1-47.1.106-universal.jar 2>&1 | grep -v Picked || true
cd pkg && rm -rf ru && unzip -qo /tmp/cam_srg.jar
rm -f /tmp/stalcam-1.0.0.jar && zip -qX /tmp/stalcam-1.0.0.jar META-INF/MANIFEST.MF && zip -qrX /tmp/stalcam-1.0.0.jar . -x META-INF/MANIFEST.MF
cp /tmp/stalcam-1.0.0.jar /mnt/user-data/outputs/ && ls -l /tmp/stalcam-1.0.0.jar
