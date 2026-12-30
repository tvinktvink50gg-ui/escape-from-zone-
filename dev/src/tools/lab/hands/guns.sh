# w6.sh <лист> <костюм> — пистолет, перезарядка, прицел вниз, предмет, наклоны, вид со стороны при прицеле вниз
cd /tmp; export DISPLAY=:9; O=$1; S=$2; i=0; L=
sh_() { import -window root -crop 1000x560+140+160 +repage -resize 600x v$i.png; L="$L v$i.png"; i=$((i+1)); }
bash s.sh "gamemode creative tvink" "clear tvink" "item replace entity tvink armor.chest with stalmil:$S" "execute in minecraft:overworld run tp tvink 60.5 180 40.4 0 0" "item replace entity tvink hotbar.0 with tacz:modern_kinetic_gun{GunId:\"zone:beretta\",GunCurrentAmmoCount:3}" "item replace entity tvink hotbar.1 with tacz:modern_kinetic_gun{GunId:\"zone:ak74m\",GunCurrentAmmoCount:9,HasBulletInBarrel:1b}" "item replace entity tvink hotbar.2 with minecraft:bread" "give tvink tacz:ammo{AmmoId:\"tacz:545x39\"} 60"
xdotool key 1; sleep 2; sh_; xdotool key r; sleep .7; sh_; sleep .8; sh_; sleep 2
xdotool key 2; sleep 2; sh_; xdotool key r; sleep .9; sh_; sleep .8; sh_; sleep 2.5
xdotool keydown q; sleep .7; sh_; xdotool keyup q; sleep .5; xdotool keydown e; sleep .7; sh_; xdotool keyup e; sleep .6
bash s.sh "execute in minecraft:overworld run tp tvink 60.5 180 40.4 0 65"; sleep .8; sh_; xdotool key 3; sleep 1; sh_; bash s.sh "execute in minecraft:overworld run tp tvink 60.5 180 40.4 0 0"; sleep .7; sh_
xdotool key 2; sleep 1; xdotool key F5; sleep .4; xdotool mousedown 3; bash s.sh "execute in minecraft:overworld run tp tvink 60.5 180 40.4 0 60"; sleep 1; sh_; xdotool mouseup 3; xdotool key F5; sleep .3; xdotool key F5
montage $L -tile 3x -geometry +2+2 -quality 88 $O
