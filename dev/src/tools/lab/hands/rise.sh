# w9.sh <лист> <костюм>… — руки от первого лица: стоит, идёт, бежит, осмотр ×3, встаёт ×4, взгляд вниз сидя
cd /tmp; export DISPLAY=:9; O=$1; shift; L=; i=0; P(){ import -window root -resize 480x h$i.png; L="$L h$i.png"; i=$((i+1)); }
for s in "$@"; do bash s.sh "kill @e[type=!player]" "gamemode survival tvink" "clear tvink" "item replace entity tvink armor.chest with stalmil:$s" "execute in minecraft:overworld run tp tvink 60.5 180 30.4 0 0"; sleep 2.5; xdotool key 5; sleep .5; P
xdotool keydown ctrl keydown w; sleep 1.1; P; sleep .15; P; xdotool keyup w keyup ctrl; bash s.sh "execute in minecraft:overworld run tp tvink 60.5 180 30.4 0 0"; sleep 1; xdotool key f; sleep .9; P; sleep .9; P; sleep .8; P; sleep 2.2
xdotool keydown c; sleep 1.6; P; xdotool keyup c; xdotool keydown w; for k in 1 2 3; do sleep .16; P; done; xdotool keyup w; bash s.sh "execute in minecraft:overworld run tp tvink 60.5 180 30.4 0 75"; sleep 1.2; P; xdotool keydown shift; sleep 1; P; xdotool keyup shift; sleep .5; done
montage $L -tile 6x -geometry 400x+2+2 -quality 88 $O
