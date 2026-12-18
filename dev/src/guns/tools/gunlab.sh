#!/bin/sh
# Лаборатория пушек: пересобрать указанные пушки, собрать пак в /tmp/zgp и показать, как их увидит TACZ.
# sh tools/gunlab.sh g28[,svd,...]  →  /tmp/pv_<ид>.jpg (прицел, бока, сверху, от бедра)
cd "$(dirname "$0")/.."
rm -rf /tmp/zgp && mkdir /tmp/zgp
ZG_CACHE=1 ZG_REBUILD="$1" python3 zone_guns.py /tmp/zgp > /tmp/gunlab.log 2>&1 || { tail -20 /tmp/gunlab.log; exit 1; }
for g in $(echo "$1" | tr ',' ' '); do python3 tools/packview.py /tmp/zgp "$g"; done
python3 tools/guncheck.py /tmp/zgp "$1"
