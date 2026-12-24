import sys,os; k=os.environ['KARTA']; sys.path.insert(0,'/home/claude/gz/dev/src/quarry'); k!='quarry' and sys.path.insert(0,'/home/claude/gz/dev/src/'+k)
import pickle; from qw import *; from scipy import ndimage as ni
A=np.load(f'/home/claude/w/{k}/A.npy'); S=pickle.load(open(f'/home/claude/w/{k}/S.pkl','rb')); hi=S[3]; S=S[0]
for n in sys.argv[1:]:
    a=np.array([s[0] in ('staldecor:asphalt_'+n,'staldecor:asphalt_'+n+'_layer') for s in S]); m=a[A].any(0); l,c=ni.label(ni.binary_dilation(m,iterations=2)); z=ni.sum(m,l,range(1,c+1)); o=np.argsort(-z)[:5]; print(n,[(int(p[1]),int(p[0]),int(z[i])) for i in o for p in [ni.center_of_mass(l==i+1)]])
