import sys, math; sys.path.insert(0,'/root/w/arms'); from sim import *
M = load('/tmp/arms_res/assets/stalarms/arms.bin')
K=['x','y','z','yaw','pitch','roll','open','relaxed','grip']
P=lambda *a: dict(zip(K,a))
IDLE=P(0.25,-0.17,-0.22,8,72,95,0,1,0); RAISED=P(0.20,-0.15,-0.21,25,113,100,0.6,0.4,0)
PALMS=P(0.19,-0.15,-0.21,26,112,-85,0.8,0.2,0); FIST=P(0.19,-0.15,-0.22,26,110,-70,0,0,1); SPRINT=P(0.24,-0.245,-0.27,6,74,75,0,0.35,0.65)
lerp=lambda a,b,t:{k:a[k]+(b[k]-a[k])*t for k in K}
sm=lambda x: (lambda x: x*x*(3-2*x))(min(1,max(0,x)))
def insp(t,time):
    if t<1.4: o=dict(RAISED); w=min(1,max(0,(t-.6)/.8)); o['open']=.6+.4*w; o['relaxed']=1-o['open']; return o
    if t<2.2: return lerp(RAISED,PALMS,sm((t-1.4)/.8))
    if t<3.1: return lerp(PALMS,FIST,math.sin(min(1,max(0,(t-2.2)/.9))*math.pi))
    return lerp(PALMS,RAISED,sm((t-3.1)/.6))
def arm(phase,move,sprint,lag,swing,it):
    o=dict(IDLE); s=math.sin(phase)
    o['y']+=move*.012*abs(s)-move*.006; o['yaw']+=move*2.5*s; o['pitch']+=move*3*s
    if sprint:
        t=dict(SPRINT); t['pitch']+=20*s; t['y']-=.02*s; t['z']-=.03*s; t['yaw']+=6*s; t['roll']+=15*s; o=lerp(o,t,sprint)
    if it is not None:
        t=it-lag; env=sm(t/.55)*(1-sm((t-(4.2-.75))/.6)); o=lerp(o,insp(max(0,t),0),env)
    if swing:
        k=math.sin(swing*math.pi); o['z']-=.08*k; o['pitch']+=12*k; o['yaw']+=10*k; o['y']-=.02*k; o['grip']+= (1-o['grip'])*k; o['open']*=1-k; o['relaxed']*=1-k
    return o
def fr(R,L):
    p=lambda o,m: ((o['x']*m,o['y'],o['z']), o['yaw']*m, o['pitch'], o['roll']*m, 0.42, {'open':o['open'],'relaxed':o['relaxed'],'grip':o['grip']})
    return frame(M,{'R':p(R,1),'L':p(L,-1)},W=480,H=270)
F=[]
F.append(fr(arm(0,0,0,0,0,None),arm(math.pi,0,0,.22,0,None)))                 # стоит
F.append(fr(arm(1.57,0,1,0,0,None),arm(1.57+math.pi,0,1,.22,0,None)))         # бег, фаза 1
F.append(fr(arm(-1.57,0,1,0,0,None),arm(-1.57+math.pi,0,1,.22,0,None)))       # бег, фаза 2
F.append(fr(arm(0,0,0,0,0,1.1),arm(math.pi,0,0,.22,0,1.1)))                   # осмотр: тыл
F.append(fr(arm(0,0,0,0,0,2.1),arm(math.pi,0,0,.22,0,2.1)))                   # ладонями
F.append(fr(arm(0,0,0,0,0,2.65),arm(math.pi,0,0,.22,0,2.65)))                 # кулак
F.append(fr(arm(0,0,0,0,0.5,None),arm(math.pi,0,0,.22,0,None)))               # удар
F.append(fr(arm(0,1,0,0,0,None),arm(math.pi,1,0,.22,0,None)))                 # ходьба
g=np.vstack([np.hstack(F[0:4]),np.hstack(F[4:8])]); cv2.imwrite('/tmp/anim.png',g)
