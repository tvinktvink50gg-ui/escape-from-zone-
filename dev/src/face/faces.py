"""15 лиц Зоны: python3 faces.py [номер …] → pkg/assets/stalface/{heads/N.bin, textures/N.png} и /tmp/faces.jpg"""
import sys; R='/home/claude/escape-from-zone-/dev/src/'; sys.path[:0]=[R+'guns/tools',R+'guns']
from face import *; import packview as pv
OUT=R+'face/pkg/assets/stalface/'; TXO=R+'face/skins/assets/stalface/textures/'; os.makedirs(TXO,exist_ok=True)
Y,O_='macrodetails/caucasian-male-young','macrodetails/caucasian-male-old'
U='macrodetails/universal-male-'
def lr(n,w): return {n.replace('*',s):w for s in 'lr'}
def spec(i,age,shape,skin,beard=None,hair=None,scalp=True,brow='eyebrow009',eye='grey',bgr=(38,46,58),**k):
    a=min(age/60,1.); body={Y:1-a,O_:a,U+'young-averagemuscle-averageweight':1}; body.update(shape); s=dict(seed=100+i,body=body,skin=skin,eye='eyes_'+eye,brow=brow,hair_bgr=bgr,iris=1.35,white=1.02,bags=.35+.3*a,light=.66,gain=1.13,sharp=1.4+.5*a,age=.12+.9*a); 
    if beard: s['beard']=dict(n=beard[0],len=beard[1],shade=beard[2],a=.95,vol=beard[3] if len(beard)>3 else 0)
    if scalp: s['scalp']=dict(n=26000,len=3.5,shade=.8) if scalp is True else scalp
    if hair: s['hair']=hair; s['hs']=.42 if hair=='short02' else .75
    s.update(k); return s
YM,MM,OM='young_caucasian_male_bare','middleage_caucasian_male_bare','old_caucasian_male_bare'; Y2='young_caucasian_male2_bare'; AY,AM='young_asian_male_bare','middleage_asian_male_bare'
E_=lambda w:{**lr('eyes/*-eye-height2-decr',w)}
F=[
 dict(seed=3,body={'macrodetails/caucasian-male-young':.55,'macrodetails/caucasian-male-old':.45,'macrodetails/universal-male-young-maxmuscle-averageweight':.4,'head/head-square':.35,'nose/nose-hump-incr':.4,'nose/nose-scale-horiz-incr':.2,'chin/chin-width-incr':.3,'cheek/l-cheek-bones-incr':.4,'cheek/r-cheek-bones-incr':.4,'eyes/l-eye-height2-decr':.35,'eyes/r-eye-height2-decr':.35,'head/head-fat-decr':.35},skin=[(MM,.6),(OM,.4)],beard=dict(n=13000,len=3.4,shade=.8,a=.95),eye='eyes_grey',iris=1.35,white=1.02,bags=.42,light=.66,gain=1.13,brow='eyebrow009',hair='short04',hair_bgr=(38,46,58),scalp=dict(n=26000,len=3.5,shade=.8)),
 # 1 старый вояка: седая борода, лысый
 spec(1,55,{**E_(.45),'head/head-square':.4,'nose/nose-scale-horiz-incr':.35,'nose/nose-hump-incr':.3,**lr('cheek/*-cheek-bones-incr',.5),'mouth/mouth-angles-down':.4,'forehead/forehead-trans-forward':.2},[(OM,.75),(MM,.25)],(15000,5.5,.55,.05),None,dict(n=9000,len=3,shade=.35),'eyebrow010','blue',(120,126,130),wrinkle=1),
 # 2 молодой, тонкие черты, русый
 spec(2,6,{'head/head-oval':.4,'nose/nose-scale-horiz-decr':.25,'chin/chin-width-decr':.3,'head/head-fat-decr':.3,**lr('ears/*-ear-wing-incr',.5)},[(YM,.8),(MM,.2)],(3500,2.4,.35),'short02',True,'eyebrow001','bluegreen',(62,92,120),freckles=.8),
 # 3 широкий, сломанный нос, шрам
 spec(3,30,{U+'young-maxmuscle-maxweight':.35,'head/head-square':.7,'nose/nose-width2-incr':.6,'nose/nose-compression-compress':.45,'asym/asym-nose-1-l':.7,'chin/chin-width-incr':.6,**E_(.3),'neck/neck-scale-horiz-incr':.4},[(MM,1)],(10000,3,.8),None,True,'eyebrow009','brown',(30,34,42),scar=[(.42,7.75,.62,7.35)],red=1.2),
 # 4 усатый, за сорок
 spec(4,38,{'head/head-round':.45,'nose/nose-scale-vert-incr':.3,'nose/nose-volume-incr':.4,**lr('cheek/*-cheek-volume-incr',.4),'mouth/mouth-scale-horiz-decr':.2,**lr('eyes/*-eye-bag-incr',.5)},[(MM,.6),(OM,.4)],(3000,2.6,.4),'short04',True,'eyebrow009','brownlight',(34,46,62),mustache=1),
 # 5 степняк
 spec(5,24,{'macrodetails/asian-male-young':.75,Y:.0,O_:.25,'head/head-round':.3,**lr('cheek/*-cheek-bones-incr',.7),**E_(.25)},[(AM,.7),(AY,.3)],(2600,3,.35),'short02',True,'eyebrow010','brown',(20,22,26)),
 # 6 худой, впалые щёки, рыжеватая борода
 spec(6,28,{U+'young-minmuscle-minweight':.6,'head/head-fat-decr':.8,'head/head-invertedtriangular':.4,'nose/nose-scale-depth-incr':.4,'nose/nose-hump-incr':.5,**lr('cheek/*-cheek-inner-decr',.6),**E_(.2)},[(Y2,.5),(MM,.5)],(17000,5.5,.8,.045),'short02',True,'eyebrow010','green',(40,72,112),freckles=.6,bags=.75),
 # 7 полный, лысый, гладко выбрит
 spec(7,34,{U+'young-averagemuscle-maxweight':.6,'head/head-fat-incr':.6,'head/head-round':.5,'neck/neck-double-incr':.5,'nose/nose-volume-incr':.5},[(MM,.8),(YM,.2)],(5000,2,.55),None,dict(n=7000,len=2.4,shade=.4),'eyebrow001','grey',(34,40,50),red=1.5),
 # 8 густая чёрная борода
 spec(8,22,{'head/head-rectangular':.4,'nose/nose-hump-incr':.6,'nose/nose-scale-vert-incr':.3,**lr('cheek/*-cheek-bones-incr',.3),'chin/chin-prominent-incr':.4},[(MM,.7),(AM,.3)],(30000,6.5,1.,.085),'short04',True,'eyebrow009','brown',(18,20,24)),
 # 9 молодой наглый, бритые виски
 spec(9,8,{'head/head-diamond':.35,**E_(.4),'mouth/mouth-angles-up':.3,'chin/chin-triangle':.3,'eyebrows/eyebrows-angle-down':.5},[(YM,.5),(Y2,.5)],(6000,2.6,.6),'short04',True,'eyebrow001','ice',(26,30,38)),
 # 10 седой, резкие складки
 spec(10,60,{'head/head-rectangular':.5,'head/head-fat-decr':.6,'nose/nose-scale-depth-incr':.3,**E_(.5),'mouth/mouth-scale-vert-decr':.4,**lr('eyes/*-eye-bag-incr',.7)},[(OM,1)],(9000,3,.45),'short02',True,'eyebrow009','grey',(150,156,160)),
 # 11 мощная челюсть, шрам через бровь
 spec(11,26,{U+'young-maxmuscle-averageweight':.6,'chin/chin-jaw-drop-incr':.3,'chin/chin-width-incr':.7,'chin/chin-cleft-incr':.6,'head/head-square':.4,**E_(.35),'eyebrows/eyebrows-trans-down':.4},[(MM,.6),(YM,.4)],(12000,2.8,.85),None,True,'eyebrow009','blue',(36,44,56),scar=[(-.38,8.32,-.27,7.85)]),
 # 12 простое лицо, светлый
 spec(12,16,{'head/head-oval':.2,'nose/nose-base-up':.4,'nose/nose-curve-concave':.4,**lr('cheek/*-cheek-volume-incr',.3)},[(YM,.6),(Y2,.4)],(5000,2.8,.4),'short04',True,'eyebrow010','lightblue',(82,122,150),freckles=.6),
 # 13 смуглый, щетина
 spec(13,30,{'nose/nose-hump-incr':.8,'nose/nose-scale-depth-incr':.5,'nose/nose-point-down':.5,'head/head-oval':.3,**lr('eyes/*-eye-bag-incr',.4),'mouth/mouth-lowerlip-volume-incr':.3},[(MM,.5),(AM,.5)],(16000,3,1.),'short02',True,'eyebrow009','darkbrown',(18,20,25),tone=(.86,.90,.94)),
 # 14 ветеран: ожог/шрамы, борода клочьями
 spec(14,46,{**E_(.3),'head/head-square':.3,'asym/asym-cheek-1-l':.6,'asym/asym-eye-2-r':.5,'nose/nose-width3-incr':.4,**lr('cheek/*-cheek-inner-decr',.4)},[(OM,.55),(MM,.45)],(14000,5,.8,.03),'short04',dict(n=22000,len=3.2,shade=.7),'eyebrow010','green',(58,66,74),scar=[(.30,7.95,.52,7.2),(.44,7.7,.66,7.55)],dirt=.5),
]
def make(i,S):
    h=texels(geom(S)); im=paint(h,S); h.extra=[]; dv=getattr(h,'dV',None)
    if dv is not None: h.V=h.V+dv; h.N=normals(h.V,BF); texels(h)
    im=shade(h,im,S); EY=eyes(h,im,S); im[H-154*KX:H-146*KX,0:6*KX]=(14,14,22); hi,HR=hairs(h,S); export(h,S,im,EY,HR,hi,OUT+f'heads/{i}.bin',TXO+f'{i}')
    LC=light_cards(h,HR,S); TT=tri(h.F); X=np.hstack([h.V[TT[:,:,0].ravel()],h.uv[TT[:,:,1].ravel()],h.N[TT[:,:,0].ravel()]]).astype(np.float32); X=np.vstack([X,gap(h)]+[a for a,_ in EY]); X[:,5:]=[0,1,0]; at=np.vstack([np.dstack([cv2.imread(TXO+f'{i}.jpg'),np.full((H,W),255,np.uint8)]),cv2.copyMakeBorder(cv2.imread(TXO+f'{i}_h.png',-1),0,0,0,W-1024,cv2.BORDER_CONSTANT)]); X[:,4]*=H/(H+512)
    for k,x in LC: x=x.copy(); x[:,4]=(x[:,4]*512+H)/(H+512); x[:,3]*=1024/W; X=np.vstack([X,x])
    c=h.K['nose']*[0,1,0]+[0,.25,.4]; sz=(640,760) if BIG else (300,360); q=[pv.render(X.astype(np.float32),at,c+np.array(d)/np.linalg.norm(d)*12,c,11.5 if BIG else 13.5,*sz) for d in ((0,0,1),(.75,.05,.75))]; cv2.putText(q[0],str(i),(6,24),0,.7,(0,0,200),2); return np.hstack(q)
BIG=os.environ.get('BIG')
if __name__=='__main__':
    ids=[int(a) for a in sys.argv[1:]] or range(15); q=[make(i,F[i]) for i in ids]
    while len(q)%(2 if BIG else 4): q.append(q[0]*0+255)
    cv2.imwrite('/tmp/faces.jpg',np.vstack([np.hstack(q[k:k+(2 if BIG else 4)]) for k in range(0,len(q),2 if BIG else 4)]))
