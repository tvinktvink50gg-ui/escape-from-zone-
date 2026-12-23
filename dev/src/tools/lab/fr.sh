# fr.sh <имя> <с> <до> <шаг, с> <столбцов> — кадры записи в /tmp/<имя>.jpg
ffmpeg -loglevel error -y -ss $2 -to $3 -i /tmp/$1.mp4 -vf "fps=1/$4,scale=400:-2,tile=$5x$6" -frames:v 1 /tmp/$1.jpg
