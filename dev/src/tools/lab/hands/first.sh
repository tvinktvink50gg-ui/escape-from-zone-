# w1.sh <лист> <костюм> — пустые руки от первого лица: стоит, вниз, идёт, бежит, присел, удар, осмотр
cd /tmp; export DISPLAY=:9; O=$1; i=0; L=; P(){ import -window root w$i.png; L="$L w$i.png"; i=$((i+1)); }
T(){ bash s.sh "execute in minecraft:overworld run tp tvink 60.5 180 ${2:-40.4} 0 $1"; sleep 1.2; }
bash s.sh "gamemode survival tvink" "effect give tvink instant_health 1 5 true" "item replace entity tvink armor.chest with stalmil:$2" "clear tvink" "item replace entity tvink armor.chest with stalmil:$2"; sleep 1
T 0; P; T 45; P; T 80; P; T 0 28; xdotool keydown w; sleep 1; P; sleep .15; P; xdotool keyup w; T 0 28; xdotool keydown ctrl keydown w; sleep 1.2; P; sleep .1; P; sleep .1; P; xdotool keyup w keyup ctrl
T 0; xdotool keydown shift; sleep .8; P; xdotool keyup shift; sleep .5; xdotool key f; sleep .9; P; sleep .9; P; sleep .7; P; sleep 2; xdotool keydown c; sleep .35; P; sleep .25; P; sleep .25; P; sleep .8; P; xdotool keyup c; sleep 1
montage $L -tile 4x -geometry 480x+2+2 -quality 88 $O
