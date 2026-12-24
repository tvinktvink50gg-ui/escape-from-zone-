for j in "$@"; do grep -a "СТЕНЫ" /home/claude/sim/rec/$j.txt | grep -v CHAT | python3 -c "
import sys,re
d={}
for l in sys.stdin:
    for m in re.finditer(r'\| (\d+)( стреляет)?: ([\d.]+)% кадров, ср ([\d.]+), макс ([\d.]+)',l):
        k=m[1]+(m[2] or ''); q=d.setdefault(k,[0,0,0,0]); q[0]+=1; q[1]+=float(m[3]); q[2]+=float(m[3])*float(m[4]); q[3]=max(q[3],float(m[5]))
print('$j',' | '.join(f'{k}: {v[1]/v[0]:.1f}% ср {v[2]/max(v[1],.01):.2f} макс {v[3]:.2f}' for k,v in sorted(d.items())))"; done
