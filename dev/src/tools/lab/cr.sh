# ползком и смерть игрока, вид сбоку спереди
cd /tmp; export DISPLAY=:9; bash me.sh; bash s.sh "kill @e[type=item]"; bash x.sh k F1 k 9 s 1
(timeout 24 ffmpeg -loglevel error -y -f x11grab -framerate 15 -video_size 1280x720 -i :9 -t 17 -c:v libx264 -preset ultrafast -crf 22 /tmp/$1.mkv &) ; sleep .6
xdotool keydown c; sleep .3; xdotool keyup c; sleep 1.2; xdotool keydown w; sleep 2.5; xdotool keyup w; sleep .4; xdotool key 1; sleep 1.2; xdotool key 9; xdotool key c; sleep 1.5; bash s.sh "gamemode survival tvink" "damage tvink 1000 minecraft:out_of_world"; sleep 6
bash x.sh k F1; sleep 4; ffmpeg -loglevel error -y -i /tmp/$1.mkv -vf "crop=560:470:360:200,fps=2.6,scale=280:-2,tile=9x5" -frames:v 1 /tmp/$1.jpg
