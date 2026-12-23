# near.sh <имя> — лицо крупно: барьер ставит камеру ближе; три поворота головы
cd /tmp; bash s.sh "execute in minecraft:overworld run fill 58 180 62 62 184 62 minecraft:barrier" >/dev/null
i=0; for a in "0 0" "35 0" "-60 5" "90 0"; do bash s.sh "execute in minecraft:overworld run tp tvink 60.5 180 60.9 $a"; sleep 2; DISPLAY=:9 import -window root /tmp/nr$i.png; i=$((i+1)); done
montage nr0.png nr1.png nr2.png nr3.png -crop 520x560+380+80 +repage -tile 4x -geometry +3+3 /tmp/$1.jpg
