#!/bin/bash
# up.sh : restart client with mods in game/mods, wait for title
pkill -f forgeclient; sleep 2; cd /home/claude/cli/gameb; rm -f /tmp/lab/in /tmp/lab/done; (setsid bash ../runb.sh > /tmp/cli.log 2>&1 &)
for i in $(seq 1 ${1:-60}); do sleep 3; grep -q "mob_effects.png-atlas" /tmp/cli.log && break; pgrep -f forgeclient >/dev/null || { echo DEAD; break; }; done; echo "up $((i*3))s"
grep -E "ERROR|FATAL|Exception" /tmp/cli.log | grep -vE "narrat|Narrat|yggdrasil|Realms|auth|sounds|SoundEngine|OpenAL" | cut -c1-240 | head -${2:-12}
