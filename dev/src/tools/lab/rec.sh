# rec.sh <сек> <имя> — запись экрана 20 к/с в /tmp/<имя>.mp4 (фоном)
DISPLAY=:9 timeout $(($1+2)) ffmpeg -loglevel error -y -f x11grab -framerate 20 -video_size 1280x720 -i :9 -t $1 -vf scale=640:-2 -c:v libx264 -preset ultrafast -crf 20 /tmp/$2.mp4
