#!/bin/sh
grep -a "Server thread.*ТЕСТ" /home/claude/sim/rec/$1.txt | sed 's/.*ТЕСТ\] //' | awk '/=== ИТОГ/{b=""} {b=b $0 "\n"} END{printf "%s",b}' | cut -c1-600
