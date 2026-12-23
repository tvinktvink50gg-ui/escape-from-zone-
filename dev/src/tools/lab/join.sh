# после обрыва: из «Play Multiplayer» → прямое подключение
export DISPLAY=:9; bash /tmp/x.sh c 640 631 s 1; xdotool key ctrl+a; xdotool type localhost; sleep .4; xdotool key Return; sleep 12
