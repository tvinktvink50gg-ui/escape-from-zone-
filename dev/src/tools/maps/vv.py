import sys,os; k=os.environ['KARTA']; sys.path.insert(0,'/home/claude/gz/dev/src/quarry'); k!='quarry' and sys.path.insert(0,'/home/claude/gz/dev/src/'+k)
import pickle
from qw import *
hi=pickle.load(open(f'/home/claude/w/{k}/S.pkl','rb'))[3]
for l in sys.stdin:
    a=l.split()
    if len(a)<6: continue
    x,z,d,yw,p,n=a[:6]; print(x,int(hi[int(float(z)),int(float(x))])+1+float(d),z,yw,p,n,*a[6:])
