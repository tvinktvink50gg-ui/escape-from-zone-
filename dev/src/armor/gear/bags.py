"""Рюкзаки, которые носят: python3 bags.py [форма…] → gear/<форма>.bin, textures/gear/<вид>.jpg, textures/item/bag_*.png, silhouette; список — stalarmor_bags.json
Потом: сетки в SRC (~/w/round) → face/block.py gear sidor raidbag trek → armor/build.sh. Единицы — как в bodygear.py."""
import sys; sys.argv,ARGS=sys.argv[:1],sys.argv[1:]
import bodygear as BG; from bodygear import *; import json
bz=-11.9
def straps(t,m='strap',w=2.2,lo=-32,hi=-20): t.both(m,(3,-46,-24),(24,6,24),lambda g:np.maximum(np.maximum(np.abs(g.D()-.9)-.8,np.abs(g.X-11.2)-w),np.where(g.Z>0,-g.Y+lo,-g.Y+hi)))
def sidor():
    """вещмешок: мягкий мешок, горловина стянута петлёй лямки, складки от затяжки вниз"""
    t=Item(); R=lambda g:np.hypot(g.X,(g.Z-bz+7.5)*1.25); an=lambda g:np.arctan2(g.X,(g.Z-bz+7.5)*1.25)
    def sack(g):
        k=ss(-46,-8,g.Y); r=11.6+1.9*np.sin(np.clip((g.Y+49)/37,0,1)*np.pi)-9.6*ss(-15,-5.5,g.Y)+3.4*ss(-5.,.5,g.Y); fold=(.25+.95*ss(-26,-7,g.Y))*np.sin(an(g)*11+np.sin(g.Y*.35)*.7)*ss(1,6,R(g)); sag=.5*np.sin(g.Y*.42+np.sin(an(g)*2)*1.6)*(1-ss(-18,-8,g.Y))
        return smax(R(g)-r+fold*.75+sag*.6,np.abs(g.Y+24.5)-26.,3.2)*.8
    t.add('cloth',(-20,-54,-38),(20,5,-4),sack); t.add('strap',(-8,-10,-30),(8,0,-10),lambda g:np.minimum(tor(g,(0,-5.2,bz-7.5),(0,1,0),4.0,1.0),tor(g,(0,-6.9,bz-7.3),(.08,1,.05),4.3,.95)))
    t.both('strap',(0,-12,-26),(16,6,-8),lambda g:cap(g,curve([(1.5,-5.6,bz-4.2),(6,-2.,bz-2.),(10.6,0.5,bz+.5)],10),1.2)); straps(t,w=1.9); t.both('steel',(8,-34,-26),(15,-24,-8),lambda g:box(g,(11.2,-29,bz-.6),(1.7,1.1,.8),.3))
    t.add('strap',(-16,-46,-34),(16,-20,-10),lambda g:np.maximum(np.abs(sack(g)-.25)-.4,np.abs(np.abs(g.X)-7.6)-1.05)); t.add('cloth',(-10,-42,-36),(10,-20,-14),lambda g:smax(sack(g)-1.1,box(g,(0,-32,-26),(5.6,6.4,12),1.2),.5)); t.add('strap',(-10,-32,-38),(10,-24,-14),lambda g:smax(sack(g)-1.9,box(g,(0,-27.2,-26),(6.1,1.7,12),.8),.4)); return {1:t}
def raidbag():
    """рейдовый: жёсткий, ряды строп, два подсумка, стяжки, ручка, нашивка"""
    t=Item(); c=(0,-27,bz-8.2); w=lambda g:.22*np.sin(g.Y*.5+np.sin(g.X*.35)*1.2)
    body=lambda g:box(g,c,(13.2,23.5,7.6),3.4)+w(g); front=lambda g:box(g,(0,-29,bz-17.),(11.2,17.5,2.8),2.0)+w(g)*.5
    t.add('cloth',(-20,-56,-40),(20,4,-8),lambda g:smin(body(g),front(g),1.2)); t.add('cloth',(-18,-52,-42),(18,-30,-22),lambda g:smax(box(g,(0,-39.5,bz-20.4),(9.4,7.2,2.4),1.6),-9*np.ones_like(g.X),.1))
    t.add('strap',(-14,-34,-36),(14,-8,-26),lambda g:np.minimum.reduce([box(g,(0,y,bz-20.1),(10.2,.95,.55),.25) for y in (-28.4,-24.0,-19.6,-15.2)])); t.both('strap',(-1,-34,-36),(12,-10,-26),lambda g:np.minimum.reduce([box(g,(x,-21.8,bz-20.35),(.45,8.2,.6),.2) for x in (.0,3.4,6.8,10.2)]))
    t.add('black',(-16,-34,-38),(16,-31,-22),lambda g:box(g,(0,-32.1,bz-21.6),(9.3,.55,1.5),.25)); t.both('black',(6,-50,-34),(16,-4,-14),lambda g:np.maximum(np.abs(np.hypot(g.X-3.,g.Y*0)*0+box(g,(0,-29,bz-14.6),(11.9,18.2,.1),2.2)-.9)-.45,np.abs(g.Z-bz+14.4)-.6))
    t.both('strap',(8,-44,-36),(17,-14,-10),lambda g:np.minimum.reduce([np.maximum(np.abs(body(g)-.25)-.45,np.maximum(np.abs(g.Y-y)-1.,11-g.X)) for y in (-38.,-19.)])); t.both('black',(12,-42,-26),(17,-14,-14),lambda g:np.minimum.reduce([box(g,(13.9,y,bz-8),(.7,1.5,2.0),.3) for y in (-38.,-19.)]))
    t.both('cloth',(10,-54,-30),(21,-34,-10),lambda g:box(g,(15.,-44,bz-7.2),(2.9,6.6,4.8),2.0)+w(g)*.5); t.add('black',(-7,-6,-22),(7,6,-8),lambda g:np.maximum(np.abs(np.hypot(g.X*.8,(g.Y+4))-5.2)-.75,np.abs(g.Z-bz+4.4)-1.2)); t.add('foam',(-16,-52,-16),(16,0,-6),lambda g:box(g,(0,-26,bz+.5),(10.5,20,1.6),1.2))
    t.add('red',(-6,-16,-36),(6,-9,-26),lambda g:box(g,(0,-12.6,bz-20.0),(3.4,1.7,.5),.25)); straps(t,w=2.9); t.both('black',(8,-34,8),(15,-26,24),lambda g:np.maximum(np.abs(g.D()-1.7)-.7,box(g,(11.2,-29,16),(2.7,1.3,8),.4))); t.add('strap',(-14,-24,6),(14,-16,24),lambda g:np.maximum(np.abs(g.D()-.7)-.5,np.maximum(np.abs(g.Y+20)-.9,np.abs(g.X)-10.5))); return {1:t}
def trek():
    """экспедиция: высокий мешок на трубчатой раме, клапан, карманы по бокам, пенка снизу, котелок и верёвка"""
    t=Item(); w=lambda g:.35*np.sin(g.Y*.45+np.sin(g.X*.4)*1.5); b0=bz-2.6
    main=lambda g:smin(box(g,(0,-24,b0-8.2),(12.6,21.5,7.4),4.0)+w(g),box(g,(0,-6,b0-7.4),(12.8,8.5,7.2),4.2)+w(g),2.5); t.add('cloth',(-20,-52,-40),(20,8,-10),main)
    lid=lambda g:smax(box(g,(0,4.6,b0-8.2),(13.2,3.9,8.6),2.9)+w(g)*.5,-9*np.ones_like(g.X),.1); t.add('paint',(-20,-4,-40),(20,11,-8),lambda g:np.minimum(lid(g),smax(box(g,(0,-.6,b0-16.2),(11.4,4.6,1.0),.8),-9*np.ones_like(g.X),.1)))
    t.both('steel',(8,-62,-22),(17,12,-8),lambda g:np.minimum(cap(g,[(13.2,-58,bz-.8),(13.2,7.5,bz-.8)],.95),cap(g,curve([(13.2,7.5,bz-.8),(12.2,10.2,bz-.8),(8.5,10.8,bz-.8)],6),.95))); t.add('steel',(-16,-60,-18),(16,12,-8),lambda g:np.minimum.reduce([cap(g,[(-13,y,bz-.8),(13,y,bz-.8)],.8) for y in (-56,-34,-10,10.8)]))
    t.both('cloth',(11,-48,-34),(22,-8,-12),lambda g:np.minimum(box(g,(15.6,-38,b0-7.6),(3.2,8.6,5.0),2.3)+w(g)*.5,box(g,(15.3,-17,b0-7.6),(2.8,8.0,4.6),2.1)+w(g)*.5)); t.both('strap',(13,-32,-30),(21,-8,-14),lambda g:np.minimum(box(g,(18.3,-32.5,b0-7.6),(.6,3.2,1.0),.3),box(g,(17.7,-12,b0-7.6),(.6,3.2,1.0),.3)))
    t.add('cloth',(-14,-42,-42),(14,-12,-22),lambda g:box(g,(0,-29,b0-16.6),(8.8,9.2,2.8),2.0)+w(g)*.5); t.both('strap',(3,-46,-42),(9,8,-20),lambda g:np.minimum(box(g,(6.,-13,b0-16.9),(1.0,11,.7),.3),box(g,(6.,-30,b0-19.7),(1.0,8.2,.6),.3))); t.both('steel',(3,-26,-42),(10,-16,-20),lambda g:box(g,(6.,-20.6,b0-19.2),(1.6,1.2,.9),.3))
    t.add('wool',(-26,-66,-38),(26,-48,-12),lambda g:(lambda q:np.maximum(q-5.2+.18*np.sin(g.X*1.1),np.abs(g.X)-18))(np.hypot(g.Y+56.4,g.Z-b0+7.2))); t.both('strap',(6,-66,-38),(13,-46,-10),lambda g:np.maximum(np.abs(np.hypot(g.Y+56.4,g.Z-b0+7.2)-5.4)-.5,np.abs(g.X-9.4)-1.05)); t.both('wool',(16,-63,-32),(20,-50,-14),lambda g:np.maximum(np.abs((np.hypot(g.Y+56.4,g.Z-b0+7.2)%1.9)-.95)-.45,np.maximum(np.abs(g.X-18)-.5,np.hypot(g.Y+56.4,g.Z-b0+7.2)-5)))
    t.add('can',(16,-34,-34),(28,-18,-16),lambda g:np.minimum(cyl(g,(22.,-32.5,b0-7.6),(0,1,0),8.5,3.4,.5),tor(g,(22.,-24.4,b0-7.6),(0,1,0),3.4,.45))); t.add('orange',(-25,-30,-34),(-15,-4,-14),lambda g:np.minimum.reduce([tor(g,(-20.2,-14,b0-7.6+d),(0,0,1),5.0,.62) for d in (-1.6,-.5,.6,1.7)])); t.add('orange',(-23,-18,-30),(-17,-8,-16),lambda g:box(g,(-20.2,-9.4,b0-7.6),(1.1,2.6,2.9),.8))
    straps(t,w=2.7); t.add('strap',(-26,-62,-24),(26,-48,24),lambda g:np.maximum(np.abs(g.D()-.9)-.8,np.abs(g.Y+54.5)-2.3)); t.add('black',(-5,-60,6),(5,-50,26),lambda g:smax(g.D()-2.6,box(g,(0,-54.5,14),(3.2,2.2,12),.7),.3)); return {1:t}
# форма → граней, виды: ид картинки, цвета, камуфляж
F={'sidor':(sidor,2000,[('sidor_khaki',dict(cloth='#6b6345',strap='#57503a'),None),('sidor_grey',dict(cloth='#55574f',strap='#3f403a'),None)]),
 'raidbag':(raidbag,3200,[('raid_coyote',dict(cloth='#7a6748',strap='#665539',red='#3d4a2c'),None),('raid_black',dict(cloth='#2d2f32',strap='#232528'),None),('raid_multi',dict(strap='#5a5038',red='#3d4a2c'),('cloth','multi'))]),
 'trek':(trek,3400,[('trek_olive',dict(cloth='#4b5236',paint='#3f4630',strap='#3a3526'),None),('trek_blue',dict(cloth='#2f4a62',paint='#8a3b22',strap='#25282b',orange='#c9b458'),None)])}
# ид вещи, вид, форма, название, вместимость, клетки снятого, вес, запас кг
BAGS=[('bag_sidor','sidor_khaki','sidor','Рюкзак «Сидор»','5x4','3x3',.6,3),('bag_sidor_grey','sidor_grey','sidor','Рюкзак «Сидор» серый','5x4','3x3',.6,3),
 ('bag_tour','pack_olive','pack','Рюкзак «Турист»','6x5','3x4',1.4,6),('bag_tour_brown','pack_brown','pack','Рюкзак «Турист» рыжий','6x5','3x4',1.4,6),('bag_tour_black','pack_black','pack','Рюкзак «Турист» чёрный','6x5','3x4',1.4,6),
 ('bag_raid','raid_coyote','raidbag','Рюкзак «Рейд»','7x6','4x4',2.1,10),('bag_raid_black','raid_black','raidbag','Рюкзак «Рейд» чёрный','7x6','4x4',2.1,10),('bag_raid_multi','raid_multi','raidbag','Рюкзак «Рейд» лес','7x6','4x4',2.1,10),
 ('bag_trek','trek_olive','trek','Рюкзак «Экспедиция»','8x7','4x5',3.2,15),('bag_trek_blue','trek_blue','trek','Рюкзак «Экспедиция» туристский','8x7','4x5',3.2,15)]
def soup_of(geo):
    d=open(GR.OUT+f'gear/{geo}.bin','rb').read(); n,=struct.unpack('>i',d[8:12]); o=12; r=[]
    for _ in range(n): b,c=struct.unpack('>ii',d[o:o+8]); x=np.frombuffer(d,'>f4',c*8,o+8).reshape(-1,8).astype(np.float32).copy(); x[:,:3]+=np.array(BG.REST[b])/16; r.append(x); o+=8+c*32
    return np.vstack(r)
if __name__=='__main__':
    icons_only=ARGS==['icons']
    if not icons_only:
        for k in ARGS or F: f,n,v=F[k]; build(k,f(),{1:n},v,1024)
    rows=[]; js=[]
    for id,tex,geo,name,store,cells,kg,cr in BAGS:
        X=soup_of(geo); im=cv2.imread(GR.OUT+f'textures/gear/{tex}.jpg'); ic=GR.icon(X,im,160,e=(.55,.12,-1.)); cv2.imwrite(GR.OUT+f'textures/item/{id}.png',ic); GR.item_json(id); js.append(dict(id=id,look=tex,geo=geo,name=name,store=store,cells=cells,kg=kg,carry=cr)); a=ic[...,3:]/255.; rows.append((ic[...,:3]*a+40*(1-a)).astype(np.uint8))
    json.dump(js,open(GR.OUT+'../../stalarmor_bags.json','w'),ensure_ascii=False,indent=0); cv2.imwrite('/tmp/bags.jpg',np.vstack([np.hstack(rows[:5]),np.hstack(rows[5:])]))
