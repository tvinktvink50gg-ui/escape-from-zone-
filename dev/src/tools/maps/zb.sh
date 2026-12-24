#!/bin/bash
# карты «Зона» и лагерь → проверка → jar.   zb.sh [zona|lager|jar …]
export JAVA_TOOL_OPTIONS= _JAVA_OPTIONS=; Z=/home/claude/gz/dev/src/zona; R=/tmp/zres; mkdir -p $R/maps $R/META-INF
for k in "$@"; do case $k in
 zona) cd $Z; python3 zgen.py > /tmp/zgen.log 2>&1 || { grep -v " с$" /tmp/zgen.log | tail -6 | cut -c1-500; exit 1; }; grep "не встало\|точка вне\|россыпь" /tmp/zgen.log | cut -c1-400; KARTA=zona python3 ../quarry/walk.py | grep -v " есть" | cut -c1-1800; rm -rf $R/maps/zona; cp -r /home/claude/w/zona/out $R/maps/zona;;
 lager) cd $Z/../lager; python3 lgen.py > /tmp/lgen.log 2>&1 || { grep -v " с$" /tmp/lgen.log | tail -6 | cut -c1-500; exit 1; }; grep "не встало\|точка вне\|россыпь" /tmp/lgen.log | cut -c1-400; KARTA=lager python3 ../quarry/walk.py | grep -v " есть" | cut -c1-1800; rm -rf $R/maps/lager; cp -r /home/claude/w/lager/out $R/maps/lager;;
esac; done
cp $Z/mod/res/META-INF/* $R/META-INF/; cp $Z/mod/res/pack.mcmeta $Z/mod/res/stalmaps.mixins.json $R/; python3 - <<'P'
import os,json
R='/tmp/zres/maps/'; V=json.load(open('/home/claude/gz/dev/src/zona/mod/versions.json')); I=[]
for k,n in (('zona','Зона'),('lager','Лагерь «Чайка»')):
    if os.path.isdir(R+k): e=dict(id=k,name=n,ver=V[k],regions=sorted(os.listdir(R+k+'/region'))); k=='zona' and e.update(replaces='big'); I.append(e)
json.dump(I,open(R+'index.json','w'),ensure_ascii=False)
P
CPF=/home/claude/b/cp_raid.txt bash /home/claude/b/mk.sh $Z/mod/src $R /home/claude/w/stalmaps-1.0.0.jar 2>&1 | tail -3; ls -la /home/claude/w/stalmaps-1.0.0.jar | awk '{print $5}'
