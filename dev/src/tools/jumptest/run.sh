#!/bin/bash
# jtrun.sh <staldecor.jar> [ещё jar…]
cd /home/claude/srv; for j in "$@"; do cp $j mods/; done; cp /home/claude/jt/jt.jar mods/; mv world /tmp/world_keep; [ -d /tmp/jtworld ] && cp -r /tmp/jtworld world; MEM=2600M timeout 420 bash run.sh > /tmp/jt.log 2>&1 < /dev/null; [ -d /tmp/jtworld ] || true; rm -f mods/jt.jar; mv world /tmp/jtw_$$; mv /tmp/world_keep world; grep "JT\|jumptest.*rror" /tmp/jt.log | sed 's/.*JT /JT /' | head -30; tail -2 /tmp/jt.log | cut -c1-200
