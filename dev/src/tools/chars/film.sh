# recd.sh <имя> <x y z yaw pitch> [сек]
D=$(pgrep -a Xvfb | grep -o ":[0-9]*" | head -1); cd /home/claude/lab; S=${7:-6}
printf "cmd gamemode survival\nhud 0\ncmd tp @s $2 $3 $4 $5 $6\nwait 40\n" | ./do.sh 60 >/dev/null
ffmpeg -y -v error -f x11grab -framerate 20 -video_size 1280x720 -i $D -t $S -c:v libx264 -preset ultrafast -crf 20 /tmp/lab/$1.mp4 & sleep .6; echo "use" | ./do.sh 30 >/dev/null; wait
