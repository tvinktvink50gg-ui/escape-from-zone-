# живой и лежащее тело крупно, потом издали
cd /tmp; export DISPLAY=:9; YAW=-150 SEED=$RANDOM bash g1.sh gc1.jpg "bandit_5 - - -" "loner_4 - - -"
bash s.sh "execute as @e[type=stalnpc:npc] run data merge entity @s {NoAI:0b}" "kill @e[type=stalnpc:npc]"; sleep 4; xdotool key F1; sleep .3
bash s.sh "execute in minecraft:overworld run tp tvink 103.5 181 27.5 0 40"; sleep 1.5; import -window root t0.png
bash s.sh "execute in minecraft:overworld run tp tvink 103.5 180 9 0 4"; sleep 1.5; import -window root t1.png; xdotool key F1; convert gc1.jpg t0.png t1.png -resize 1100x -append gc.jpg
