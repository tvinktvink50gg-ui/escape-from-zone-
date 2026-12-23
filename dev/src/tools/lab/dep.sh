# dep.sh — свежие jar в лабораторию
for d in /home/claude/srv/mods /home/claude/cli/game/mods; do
for p in "stalnpc-1.20.1-1.0.0" "stalface-1.0.0" "stalarmor-1.0.0" "stalinv-3.0.0" "stalloot-1.0.0"; do b=${p%%-*}; o=$(ls $d | grep "^$b-" | head -1); [ -n "$o" ] && [ $p != stalloot-1.0.0 -o "$1" = all ] && cp /tmp/$p.jar $d/$o; done; done
