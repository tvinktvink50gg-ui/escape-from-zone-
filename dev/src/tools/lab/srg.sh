#!/bin/bash
# srg.sh <класс.через.точки> [фильтр] — члены класса: SRG-имя, подпись, mojmap-имя
SR=/home/claude/srv/libraries; J=$(find $SR -name 'forge-1.20.1-47.4.28-client.jar'); K=$(find $SR -name 'client-1.20.1-*-srg.jar' | head -1)
javap -p -cp "$J:$K" "$1" | python3 -c "
import sys,re
m=dict(l.split()[:2] for l in open('/home/claude/escape-from-zone-/dev/src/tools/srg2moj.txt') if len(l.split())>1)
f=sys.argv[1] if len(sys.argv)>1 else ''
for l in sys.stdin:
    l=l.rstrip(); r=re.sub(r'\b([mf]_\d+_)\b',lambda k:k.group(1)+'='+m.get(k.group(1),'?'),l)
    if re.search(f,r): print(r.strip())
" "$2"
