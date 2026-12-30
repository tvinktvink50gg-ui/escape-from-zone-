# w4.sh <лист> костюм… — осмотр рук крупно и рука с пушкой
cd /tmp; export DISPLAY=:9; O=$1; shift; L=; i=0
for s in "$@"; do bash s.sh "gamemode creative tvink" "clear tvink" "item replace entity tvink armor.chest with stalmil:$s" "execute in minecraft:overworld run tp tvink 60.5 180 40.4 0 0"; sleep 1.5; xdotool key f; sleep 1.9; import -window root -crop 900x420+190+300 +repage z$i.png; L="$L z$i.png"; i=$((i+1)); sleep 3; bash s.sh "item replace entity tvink hotbar.0 with tacz:modern_kinetic_gun{GunId:\"zone:ak74m\",GunCurrentAmmoCount:9}"; sleep 1.6; import -window root -crop 900x420+190+300 +repage z$i.png; L="$L z$i.png"; i=$((i+1)); done
montage $L -tile 2x -geometry +2+2 -quality 90 $O
