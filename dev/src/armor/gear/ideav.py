"""Идейные броники: «Зварник» (фартук сварщика, вырезка из дорожного знака, наплечники из шин), «Шиномонтаж» (протектор), подключается из vests.py."""
from idea import *
def forms(v):
    g_=v; put=None; V_,rr,F_,B_,straps,K=v.V_,v.rr,v.F_,v.B_,v.straps,v.K
    MT.update(tyre=('#232425',.22,.12,('#4b4b49',.45),.45), signw=('#d3d0c4',.12,.5,('#7c5a42',.85),.35), chain=('#7d7f80',.25,.95,('#b0b0ae',.4),.25), split=('#5f4a35',.35,.06,('#8f7354',.45),.35))
    def tread(o0,o1,q,ax='y',z=None):
        """кусок шины: ёлочка протектора, грунтозацепы по краю; q — выкройка, y0 — середина"""
        def f(g):
            u=g.X if ax=='y' else g.Z; w=g.Y; a=np.abs(((w*1.0+np.abs(u)*.55)/3.3)%1-.5); b=np.abs(np.abs(u)-5.6)-.0; gr=np.maximum(ss(.30,.40,a),ss(.55,.25,b)); mid=ss(.75,.35,np.abs(u)); return smax(smax(g.D()-(o1-1.1*np.maximum(gr,mid)*ss(-1.2,-2.4,q(g))),o0-g.D(),.25),q(g),.6)
        return f
    def bolt(t,x,y,o,z,m='bright',r=.95): t.put(m,(x-3,y-3,0 if z is F_ else -36),(x+3,y+3,37 if z is F_ else 0),lambda g:np.maximum(smax(smax(g.D()-o,o-1.6-g.D(),.1),np.maximum(np.abs(g.X-x),np.abs(g.X-x)*.5+np.abs(g.Y-y)*.866)-r,.15),z(g)))
    def sheet(t,m,x,y,hx,hy,a,z,o=1.3,h=1.15,r=1.4,bolts=True,wave=0):
        c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); u=lambda g:((g.X-x)*c+(g.Y-y)*s,-(g.X-x)*s+(g.Y-y)*c); lo,hi=(x-hx-4,y-hy-4,-1 if z is F_ else -36),(x+hx+4,y+hy+4,37 if z is F_ else 1)
        t.put(m,lo,hi,lambda g:np.maximum(smax(smax(g.D()-o-h-wave*np.sin(u(g)[0]*.9)-.35*ss(-1.1,-.2,rr(*u(g),0,0,hx,hy,r)),o-.6-g.D(),.1),rr(*u(g),0,0,hx,hy,r),.22),z(g)))
        if bolts:
            for i in (-1,1):
                for j in (-1,1): bolt(t,x+i*(hx-1.7)*c-j*(hy-1.7)*s,y+i*(hx-1.7)*s+j*(hy-1.7)*c,o+h+.95,z)
    def bead(t,P,o,z):
        """сварной шов: чешуйчатый валик"""
        P=curve(P,max(6,int(sum(np.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(P,P[1:]))/.75))); lo=P.min(0)-2; hi=P.max(0)+2; t.put('bright',(lo[0],lo[1],0 if z is F_ else -36),(hi[0],hi[1],37 if z is F_ else 0),lambda g:np.maximum(np.minimum.reduce([np.sqrt((g.X-a)**2+(g.Y-b)**2+((g.D()-o)*1.1)**2)-.78 for a,b,_ in P]),z(g)))
    def rod(t,x0,y0,x1,y1,o,z,r=.75):
        L=np.hypot(x1-x0,y1-y0); d=((x1-x0)/L,(y1-y0)/L); t.put('rust',(min(x0,x1)-2,min(y0,y1)-2,0 if z is F_ else -37),(max(x0,x1)+2,max(y0,y1)+2,37 if z is F_ else 0),lambda g:(lambda p:np.maximum(np.sqrt((g.X-x0-d[0]*np.clip(p,0,L))**2+(g.Y-y0-d[1]*np.clip(p,0,L))**2+(g.D()-o)**2)-r-.16*(np.sin(p*4.2)>.35),z(g)))((g.X-x0)*d[0]+(g.Y-y0)*d[1]))
    def shoulder(n=2,big=True):
        v.arm(1); a=V_()
        for i in range(n):
            y=-3.6-i*8.2; q=lambda g,y=y:np.maximum(np.abs(g.Y-y)-5.6,18.4+.30*np.abs(g.Y+7)-g.X); a.put('tyre',(14,y-9,-21),(39,y+9,21),tread(.9-.0*i,4.9-.9*i,q,'z'),None)
        for zz in (-5.5,5.5): a.put('bright',(18,-9,zz-2.5),(39,2,zz+2.5),lambda g,zz=zz:smax(smax(g.D()-5.6,3.-g.D(),.1),np.sqrt((g.Z-zz)**2+(g.Y+3.6)**2)-1.0,.2))
        a.lay('web',lambda g:np.maximum(np.abs(g.Y+19.5)-1.3,17-g.X),.4,1.5,(13,-26,-18),(36,-12,18)); v.arm(0); return a
    def zvar():
        t=V_(); ap=lambda g:np.maximum(np.maximum(np.where(g.Y>-15,np.abs(g.X)-10.5-.0*g.Y,np.abs(g.X)-np.minimum(17.5,10.5+(-15-g.Y)*.9)),-68-g.Y+.03*g.X**2),np.maximum(g.Y+6.,-(g.Z-.5)))
        t.lay('split',ap,.4,1.7,(-22,-71,0),(22,-2,34),k=.7); t.lay('split',lambda g:np.maximum(np.maximum(np.abs(g.X)-13.,np.abs(g.Y+29)-18.),B_(g)),.3,1.4,(-16,-50,-32),(16,-8,0),k=.7); straps(t,'split',8.8,2.7,.4,1.7,-9,-12)
        for y in (-27.,-45.): t.lay('web',lambda g,y=y:np.maximum(np.abs(g.Y-y)-1.6,10.-np.abs(g.X)),1.3,2.5,(-28,y-4,-28),(28,y+4,30)); t.put('chain',(11,y-3,0),(27,y+3,28),lambda g,y=y:smax(np.abs(g.D()-2.9)-.45,np.abs(rr(g.Z,g.Y,7.,y,2.2,2.1,.5))-.5,.12),None,True)
        sheet(t,'signw',0,-20.5,14.2,8.2,-2.5,F_,1.7,1.15,1.6)                                                                      # кусок знака «Прип'ять»
        sheet(t,'rust',-6.2,-38.6,7.6,7.0,4,F_,1.6,1.3,.6,False,.18); sheet(t,'ply',8.2,-39.2,6.6,7.4,-3,F_,1.5,1.3,.6,False)
        bead(t,[(1.4,-32.0,0),(1.9,-38.,0),(1.3,-45.6,0)],3.2,F_); bead(t,[(-13.2,-31.4,0),(-6.,-30.7,0),(.6,-31.2,0),(7.,-31.6,0),(14.2,-31.8,0)],3.1,F_); rod(t,-15.6,-29.5,-14.6,-47.,3.0,F_); rod(t,15.8,-30.,15.0,-47.5,2.9,F_)
        sheet(t,'rust',0,-19,11.4,9.2,2,B_,1.4,1.3,.8,True,.2); sheet(t,'signw',.6,-36.5,10.2,4.6,-3,B_,1.6,.9,1.); rod(t,-12.,-10.5,-11.6,-29.,2.9,B_); rod(t,12.2,-10.5,11.4,-29.,2.9,B_); bead(t,[(-11.,-29.2,0),(0,-28.8,0),(11.,-28.6,0)],2.9,B_)
        for x in (-12.5,12.5): t.lay('split',lambda g,x=x:np.maximum(np.maximum(np.abs(g.X-x)-3.6,np.abs(g.Y+57.)-4.6),F_(g)),1.5,3.6,(x-6,-64,0),(x+6,-50,34),k=.9)                    # карманы под электроды
        for i in range(4): t.put('steel',(9+i*1.6,-56,4),(13+i*1.6,-44,34),lambda g,i=i:np.maximum(np.maximum(np.sqrt((g.X-10.4-i*1.35)**2+(g.D()-2.6)**2)-.34,np.abs(g.Y+51.5-.4*i)-4.4),F_(g)))
        return {1:t,3:shoulder(2)}
    def tyrev():
        t=V_(); hd=lambda s:lambda g:np.maximum(np.maximum(-50-g.Y,np.abs(g.X)-np.where(g.Y>-18,12.6,18.5)),s*g.Z); nk=lambda g:-(np.sqrt((g.X/7.6)**2+((g.Y-1.)/9.5)**2)-1)*6.5
        t.lay('canvas',lambda g:np.maximum(hd(-1)(g),nk(g)),.3,1.4,(-23,-53,-1),(23,8,32),k=.6); t.lay('canvas',lambda g:np.maximum(hd(1)(g),nk(g)+np.where(g.Y>-7,0,-9)),.3,1.4,(-23,-53,-30),(23,8,1),k=.6); straps(t,'web',9.0,2.6,.9,2.0,-9,-9)
        for i,(y,h,w) in enumerate(((-17.5,5.6,12.6),(-29.5,5.6,14.6),(-41.5,5.6,14.6))):
            for z in (F_,B_): q=lambda g,y=y,h=h,w=w,z=z:np.maximum(rr(g.X,g.Y+.0*g.X,0,y,w,h,1.6),z(g)); t.put('tyre',(-18,y-9,0 if z is F_ else -36),(18,y+9,37 if z is F_ else 0),tread(1.2,5.0,q),None)
            for z in (F_,B_):
                for x in (-w+1.9,w-1.9): bolt(t,x,y,5.4,z,'bright',1.05)
        for y in (-29.5,-41.5): t.lay('web',lambda g,y=y:np.maximum(np.abs(g.Y-y)-1.9,12.6-np.abs(g.X)),1.3,2.6,(-28,y-4,-28),(28,y+4,30)); t.put('plastic',(13,y-4,0),(27,y+4,28),lambda g,y=y:smax(smax(g.D()-3.5,1.4-g.D(),.15),rr(g.Z,g.Y,6.,y,2.2,2.3,.5),.25),None,True)
        L=curve([(-10.5,-10.5,0),(-5,-13.8,0),(0,-15.2,0),(5,-13.8,0),(10.5,-10.5,0)],20)                                               # цепь от «Урала» поперёк груди
        for i in range(len(L)-1):
            m=(L[i]+L[i+1])/2; e=nrm(L[i+1]-L[i]); fl=i%2; t.put('chain',(m[0]-3,m[1]-3,0),(m[0]+3,m[1]+3,38),lambda g,m=m,e=e,fl=fl:(lambda p,q,w:(np.sqrt((np.sqrt(np.maximum(np.abs(p)-.62,0)**2+(q if fl else w)**2)-.72)**2+(w if fl else q)**2)-.30))((g.X-m[0])*e[0]+(g.Y-m[1])*e[1],-(g.X-m[0])*e[1]+(g.Y-m[1])*e[0],g.D()-6.1))
        return {1:t,3:shoulder(2)}
    return dict(zvar=zvar,tyrev=tyrev)
# ------------------------------------------------------------------ рисунки
def city(name,strike=False):
    def f():
        im=canvas(); d=ImageDraw.Draw(im); K=(24,26,30,255); d.rounded_rectangle((26,226,998,798),60,outline=K,width=26); text(d,name,512,512,200,K,840)
        if strike: d.line((70,760,954,264),fill=(176,30,28,255),width=44)
        return brushy(im,11,False,.42)
    return f
def plate_no():
    im=canvas(); d=ImageDraw.Draw(im); d.rounded_rectangle((16,290,1008,734),40,fill=(216,214,204,255),outline=(24,26,30,255),width=18); d.rectangle((40,330,150,690),fill=(36,86,170,255)); d.rectangle((40,510,150,690),fill=(226,186,44,255)); text(d,"086-26 KA",590,512,230,(24,26,30,255),800); return brushy(im,12,False,.4)
def yellow():
    im=canvas(); d=ImageDraw.Draw(im); Y=(224,178,38,255); K=(24,24,24,255); d.rounded_rectangle((10,210,1014,814),50,fill=Y,outline=K,width=22); trefoil(d,226,512,180,K); d.ellipse((226-190,512-190,226+190,512+190),outline=K,width=10); text(d,"СТІЙ!",690,410,190,K,540); text(d,"РАДІАЦІЯ",690,610,140,K,560); return brushy(im,13,False,.5)
def decal(pic,mat,x,y,hx,back=False,a=0):
    im=pic()
    def f(C,P,N,mt): c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); u=((P[:,0]-x)*c+(P[:,1]-y)*s)*(-1 if back else 1); w=-(P[:,0]-x)*s+(P[:,1]-y)*c; q,al=samp(im,u/(2*hx)+.5,-w/(2*hx)+.5); k=(mt==mat)&((P[:,2]<0) if back else (P[:,2]>0))&(np.abs(N[:,2])>.25)&(np.abs(w)<hx*.62); return lay(C,al*k,q,.94)
    return f
VESTS=[ # как VV в vests.py
 ('zvar_pripyat','zvar','Броня «Зварник» — Прип\'ять',4,9.5,190,{},None),
 ('zvar_rad','zvar','Броня «Зварник» — Радіація',4,9.5,190,dict(split='#4a3a30',rust='#5d3f2e',ply='#3e4a52'),None),
 ('zvar_black','zvar','Броня «Зварник» закопчённая',4,9.5,190,dict(split='#2f2a27',rust='#46362e',signw='#8d8c84',ply='#34363a'),None),
 ('tyre_black','tyrev','Броня «Шиномонтаж»',3,8.0,170,{},None),
 ('tyre_khaki','tyrev','Броня «Шиномонтаж» на брезенте',3,8.0,170,dict(canvas='#77704e',web='#5a5439',tyre='#2b2a28'),None)]
PAINTV={'zvar_pripyat':lambda:chain_(decal(city("ПРИП'ЯТЬ"),'signw',0,-20.5,14.2,a=-2.5),decal(plate_no,'signw',.6,-36.5,10.2,True,-3)),
 'zvar_rad':lambda:chain_(decal(yellow,'signw',0,-20.5,14.2,a=-2.5),decal(plate_no,'signw',.6,-36.5,10.2,True,-3)),
 'zvar_black':lambda:chain_(decal(city("ЧОРНОБИЛЬ",True),'signw',0,-20.5,14.2,a=-2.5),decal(plate_no,'signw',.6,-36.5,10.2,True,-3))}
