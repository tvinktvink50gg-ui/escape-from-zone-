#!/bin/sh
# 0.67: материалы uplift заново для обеих волн (часть больших граней была закрашена как внутренняя — тёмные пятна и треугольники) и лишние изнанки долой
# sh repaint67.sh <пак> <пак 0.64> <пак 0.65>
P=$1; A=$2; B=$3; cd "$(dirname "$0")"
one() { cp $1/assets/zone/geo_models/gun/$2_geo.json $P/assets/zone/geo_models/gun/; cp $1/assets/zone/textures/gun/uv/$2.png $P/assets/zone/textures/gun/uv/; python3 tools/backs.py $P $2 write && python3 uplift.py $P $2; }
for g in aug beretta evo3 g28 g36 l85a1 lr300 m249 mossberg mp7 sg550 sr25 sv98 tt33 usas usp; do one $A $g; done
for g in ak74m aks74u an94 groza hk416 l96a1 m4a1 mg42 pkp ppsh r870 rpd rpk16 rpk saiga scarh scarl spas svd; do one $B $g; done
python3 addparts.py $P bizon $A; python3 addparts.py $P akm $B
python3 addparts.py $P mp7
python3 tools/backs.py $P as_val,deagle,nagant,p90,pm,sgauss,vector,vityaz,vss write
