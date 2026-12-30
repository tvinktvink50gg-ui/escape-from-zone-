"""значки частей брони в общем стиле: чехлы, плиты 2–6 класса, ремни, фильтр"""
import vests as v; from vests import *; I=GR.OUT+'textures/item/'; M=GR.OUT+'models/item/'
from PIL import Image,ImageDraw,ImageFont
def ic(t,n,col={},cm=None,extra=None,e=(.62,.16,1.),S=1024): 
    F=t.field(); V,T=mesh(F,n); vm,ix,uv,im=v._bake(t,F,V,T,S,col,cm,extra=extra or cloth_extra(t,t.seam,col)); X=soup_(F,V,ix,uv,vm); X[:,:3]*=np.array([1,-1,-1])/K/16; X[:,5:]*=[1,-1,-1]; return GR.icon(X,im,e=e),X,im
def j(n,o): open(M+n+'.json','w').write(json.dumps(o))
lib.ENV=np.zeros_like(ENVS[0])
ov=[]
for n,(id,_,_,cls,*_) in enumerate(VV):
    if cls<2: continue
                                    # чехол: броник без плит — сплющен и приглушён
    x=cv2.imread(I+id+'.png',-1).astype(np.float32); a=x[...,3:]/255; q=cv2.warpAffine(x,np.float32([[.86,.10,2],[-.05,.72,34]]),(144,144),flags=cv2.INTER_AREA); c=q[...,:3]; g=c.mean(2,keepdims=True); q[...,:3]=(g*.4+c*.6)*.78; cv2.imwrite(I+f'shell_{id}.png',np.clip(q,0,255).astype(np.uint8)); j('shell_'+id,dict(parent='item/generated',textures=dict(layer0='stalarmor:item/shell_'+id))); ov.append(dict(predicate={'stalarmor:n':n/100},model='stalarmor:item/shell_'+id))
j('part_shell',dict(parent='item/generated',textures=dict(layer0='stalarmor:item/shell_'+VV[0][0]),overrides=ov)); ov=[]
ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',230)
def slab(t,x,z,a,m):
    c,s=np.cos(a),np.sin(a); f=lambda g:((g.X-x)*c+(g.Y+30)*s,-(g.X-x)*s+(g.Y+30)*c)
    t.put(m,(-30,-62,-20),(30,4,22),lambda g:(lambda u,w:smax(smax(np.abs(g.Z-z-3.2*(1-(u/13)**2)-.8*(1-(w/18)**2))-1.15,np.maximum(rr(u,w,0,0,12.6,17.,1.6),(np.abs(u)-7.4)*.72+(w-17.)*.70),.5),-99,.1))(*f(g)))
for c in range(2,7):
    col={2:'#767b7d',3:'#8a7a68',4:'#666d5a',5:'#4e5963',6:'#3c3e41'}[c]; t=V_(); slab(t,-3,-6,-.16,'ply'); slab(t,3,5,.12,'ply'); b=Image.new('L',(520,700)); d=ImageDraw.Draw(b); d.text((260,280),str(c),font=ft,fill=255,anchor='mm'); d.text((260,480),'БР',font=ft.font_variant(size=110),fill=255,anchor='mm'); b=np.array(b,np.float32)/255
    def ex(C,P,N,mt,b=b): u=(P[:,0]-3)*np.cos(.12)+(P[:,1]+30)*np.sin(.12); w=-(P[:,0]-3)*np.sin(.12)+(P[:,1]+30)*np.cos(.12); k=(P[:,2]>5.5)&(N[:,2]>.5); x=np.clip((u/26+.5)*520,0,519).astype(int); y=np.clip((.5-w/35)*700,0,699).astype(int); al=np.where(k,b[y,x],0)*(.55+.5*ss(.35,.6,vn(P,1.1,4,3))); return C*(1-al[:,None]*.8)+np.array([188,196,200])*al[:,None]*.8
    x,_,_=ic(t,3000,dict(ply=col),extra=ex); cv2.imwrite(I+f'plates_{c}.png',x); j(f'plates_{c}',dict(parent='item/generated',textures=dict(layer0=f'stalarmor:item/plates_{c}'))); ov.append(dict(predicate={'stalarmor:n':c/100},model=f'stalarmor:item/plates_{c}'))
j('part_plates',dict(parent='item/generated',textures=dict(layer0='stalarmor:item/plates_4'),overrides=ov))
t=V_()                                                             # ремни: скатки и пряжки
for i,(x,y,z,r) in enumerate(((-9,-22,0,8.),(8,-34,3,6.6))): f=lambda g,x=x,y=y,z=z:np.sqrt((g.X-x)**2+(g.Y-y)**2); t.put('web',(x-r-3,y-r-3,z-6),(x+r+3,y+r+3,z+6),lambda g,x=x,y=y,z=z,r=r:np.maximum(np.maximum(f(g,x,y,z)-r,3.-f(g,x,y,z)),np.abs(g.Z-z)-2.8)+.32*np.cos((f(g,x,y,z)+np.arctan2(g.Y-y,g.X-x)/np.pi*.8)*3.9)); t.seam[-1]=(None,None)
t.put('web',(-10,-52,-6),(30,-24,8),lambda g:np.maximum(np.abs(g.Z-3-.4*np.sin(g.X*.3))-2.8,np.abs((g.Y+42.)+.1*g.X-1.6*np.sin(g.X*.22))-.55)+np.where((g.X>-4)&(g.X<24),0,9)); t.put('bright',(18,-54,-4),(34,-34,10),lambda g:smax(np.abs((g.Y+45.2)+.1*(g.X-22))-.6,np.abs(rr(g.X,g.Z,25,3,3.4,3.9,.6))-.75,.2)); t.put('plastic',(-20,-54,-4),(6,-40,10),lambda g:box(g,(-7,-48,3),(4.6,1.4,3.4),.7))
x,_,_=ic(t,5000,dict(web='#6a6348')); cv2.imwrite(I+'part_straps.png',x); j('part_straps',dict(parent='item/generated',textures=dict(layer0='stalarmor:item/part_straps')))
t=V_(); a=np.array([0,-50,0]); d=np.array([0,1.,0]); n=[(0,22,13.)]+[(q,q+1.2,13.6) for q in (.8,7.2,14.,20.)]; t.put('can',(-16,-54,-16),(16,-18,16),lambda g:lat(g,a,d,n,.4)); t.put('steel',(-16,-54,-16),(16,-18,16),lambda g:np.minimum(lat(g,a+d*21,d,[(0,3,8.)],.4),lat(g,a+d*23,d,[(0,5.5,4.6),(.8,1.5,5.1),(2.4,3.1,5.1),(4.,4.7,5.1)],.15))); t.put('dark',(-16,-54,-16),(16,-18,16),lambda g:cyl(g,a+d*28.4,d,.4,3.4,.05)); t.put('white',(-16,-54,-16),(16,-18,16),lambda g:np.maximum(np.abs(np.sqrt(g.X**2+g.Z**2)-13.1)-.35,np.maximum(np.abs(g.Y+39)-2.2,-g.Z)))
x,_,_=ic(t,3000,e=(.4,.55,1.)); cv2.imwrite(I+'filter.png',x); j('filter',dict(parent='item/generated',textures=dict(layer0='stalarmor:item/filter')))
r=[cv2.imread(I+f,-1) for f in ('shell_plate_olive.png','shell_stone_black.png','plates_2.png','plates_3.png','plates_4.png','plates_5.png','plates_6.png','part_straps.png','filter.png','gp5.png','pmk.png','pano.png','resp.png','baff.png','steel.png','ratnik.png','fast.png','heavy.png')]; r=[(x[...,:3]*(x[...,3:]/255.)+22*(1-x[...,3:]/255.)).astype(np.uint8) for x in r]; cv2.imwrite('/tmp/vparts.jpg',np.vstack([np.hstack(r[:9]),np.hstack(r[9:])]))
