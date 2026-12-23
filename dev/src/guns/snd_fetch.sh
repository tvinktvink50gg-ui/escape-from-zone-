#!/bin/sh
# Исходные записи для gun_snd.py (CC0): sh snd_fetch.sh [папка, по умолчанию /tmp/gh]. Берём только щелчки и глушители (~1,3 ГБ), не всю библиотеку (3,3 ГБ)
D=${1:-/tmp/gh}; mkdir -p "$D"; cd "$D" || exit 1
[ -d ss ] || git clone -q --depth 1 https://github.com/blkpanfa/sidekick-sounds ss
[ -d ff ] || git clone -q --filter=blob:none --no-checkout --depth 1 https://github.com/buddingmonkey/FreeFirearmsSFXLibrary ff
cd ff || exit 1
g() { git ls-tree -r --name-only HEAD "Master Tracks/$1" | grep -E "/[A-Z]_($2)\.wav$" | tr '\n' '\0' | xargs -0 git checkout -q HEAD --; }   # не ls-tree -l: скачает всё
g "AK-47" "[0-9]|1[0-6]"; g "AR-15" "[0-9]|1[0-9]|2[0-2]"; g "1911" "[0-9]|[12][0-9]|3[0-2]"; g "Walther PPQ" "[0-9]|[12][0-9]"; g "Bersa" "[0-9]|[12][0-9]|3[0-4]"
g "Carl Gustav M45_Swedish K" "[0-9]|1[0-2]"; g "PPSh" "[0-9]|1[01]"; g "Mosin Nagant" "[0-9]|1[0-8]"; g "Tikka" "[0-9]|1[0-9]|2[01]"; g "Nova" "[0-9]|1[0-3]"
g "Model 12" "[0-9]|1[0-4]"; g "Mossberg" "[0-9]|1[0-9]|2[0-2]"; g "SKS" "[0-9]|1[01]"; g "Ruger Single Six" "[0-9]|10"; g "Smith & Wesson 642" "[0-9]|1[0-9]"; g "Savage 10 .300 Blackout" "1[4-6]"
