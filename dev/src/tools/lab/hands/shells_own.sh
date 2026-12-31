# s2g.sh <лист> — игрок: вид со стороны, перезарядка и затвор от первого лица
cd /tmp; export DISPLAY=:9; L=; i=0; P(){ import -window root -crop ${C:-900x560+190+160} +repage -resize 480x f$i.png; L="$L f$i.png"; i=$((i+1)); }
bash s.sh "kill @e[type=!player]" "gamemode survival tvink" "clear tvink" "item replace entity tvink armor.chest with stalmil:bandit_1" "execute in minecraft:overworld run tp tvink 60.5 180 30.4 0 0" 'give tvink tacz:ammo{AmmoId:"tacz:12g"} 60'
for g in mossberg r870; do bash s.sh "item replace entity tvink hotbar.0 with tacz:modern_kinetic_gun{GunId:\"zone:$g\",GunCurrentAmmoCount:2,HasBulletInBarrel:1b}"; xdotool key 1; sleep 2.5; P; xdotool key F5; sleep .3; xdotool key F5; sleep .8; C=300x300+490+260; P; C=; xdotool key F5; sleep .5; xdotool key r; for k in 1 2 3 4; do sleep .42; P; done; sleep 5; done
montage $L -tile 6x -geometry 400x+2+2 -quality 90 $1
