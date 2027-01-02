export DISPLAY=:9; while [ $# -gt 0 ]; do xdotool key slash; sleep 1.2; xdotool type --delay 40 "$1"; sleep .6; xdotool key Return; sleep 2; shift; done
