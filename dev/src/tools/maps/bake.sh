#!/bin/bash
# перерисовать весь декор пачками по 8: bake.sh [имена]
cd /home/claude/gz/dev/src/decor; export PYTHONHASHSEED=0
python3 - "$@" > /tmp/bake.lst <<'P'
import sys,json; sys.path.insert(0,'.'); import cars,big,props; A=set(props.D); import town; B=set(props.D)-A; import zona; C=set(props.D)-A-B; import plant; P_=set(props.D)-A-B-C; import fences; F=set(fences.FD); import extra; X=set(extra.XD); import misto; Y=set(misto.MD); N=sys.argv[1:] or [e['id'] for e in json.load(open('/home/claude/w/decor/res/assets/staldecor/decor.json'))]
W={}
for n in N: W.setdefault('misto' if n in Y else 'extra' if n in X else 'fences' if n in F else 'plant' if n in P_ else 'cars' if n in cars.CARS else 'big' if n in big.BIG else 'props' if n in A else 'town' if n in B else 'zona',[]).append(n)
for m,l in W.items():
    for i in range(0,len(l),8): print(m,*l[i:i+8])
P
: > /tmp/bake.log; while read m l; do python3 $m.py $l 2>&1 | grep "тр\.\|rror\|ОШИБКА" >> /tmp/bake.log; done < /tmp/bake.lst; echo ГОТОВО >> /tmp/bake.log
