from world import W, OPP
S='sbm:'; D='doomsday_decoration:'; Z='zcraft_decorations:'; K='stalkercubedr:'; T='tarkovdayz:'

def furnish_room(w,x0,z0,x1,z1,y,door_side,kind):
    """Обставить комнату (внутренние координаты включительно), y — уровень пола+1."""
    r=w.r
    def put(x,z,n,f=None,yy=0):
        if w.get(x,y+yy,z) in (None,'minecraft:air'):
            w.set(x,y+yy,z,n,**({'facing':f} if f else {}))
    if kind=='living':
        put(x0,z0,S+w.pick('divan','divankorich','divangolub','divanchorn_2'),'south')
        put(x0+1,z0,S+'kover_1','south',1)
        put(x1,z0,S+w.pick('kniznyshkaf_1laktemn_1','kniznyskaf_1laksvetl_1','kniznyshkaf_1golub_1'),'south')
        put(x0+1,z1,S+'stoltv','north'); put(x0+1,z1,S+'televizor','north',1)
        if x1-x0>=3: put(x0+2,z0+2 if z1-z0>=3 else z0+1,S+'kovernapolny_'+str(r.randint(1,5)),'north')
        put(x1,z1,S+w.pick('batareyar','batareyacl'),'west')
        put((x0+x1)//2,(z0+z1)//2,S+w.pick('lustraoff','lustra'),None,1) if w.ch(0.6) else None
    elif kind=='bed':
        put(x0,z0,S+'krovat','south'); put(x0,z0+1,S+'krovat1','south') if z1-z0>=2 and w.ch(0.5) else None
        put(x1,z0,S+'pismennystol','south'); put(x1,z0,S+'nastolnayalampa_'+str(r.randint(1,4)),'south',1)
        put(x1,z0+1,S+w.pick('stul','stulkorich','stul_2'),'north')
        put(x0,z1,D+'radiator','east')
        put(x1,z1,Z+'trash_bag_1','north') if w.ch(0.3) else None
    elif kind=='kitchen':
        put(x0,z0,S+'gazovayaplita','south'); put(x0+1,z0,S+'rakovina','south'); put(x1,z0,S+'holodilnik','south')
        put(x0,z1,S+'kuxoniystolik','north'); put(x0+1,z1,S+w.pick('stulskolny_1derev','stul','stulser'),'west')
        put(x1,z1,D+w.pick('trashbag','indoorgarbagebin'),'north') if w.ch(0.6) else None
    elif kind=='bath':
        put(x0,z0,S+'vanna','south'); put(x1,z0,S+'tualet','south'); put(x1,z1,S+'rakovina','west')
    # разруха
    for _ in range(r.randint(0,2)):
        put(r.randint(x0,x1),r.randint(z0,z1),w.pick(S+'musor',Z+'trash_bag_2','minecraft:cobweb'),'north')

def panel(seed=1, floors=5, ruined=False):
    """Хрущёвка: один подъезд, две квартиры на этаже."""
    w=W(seed); r=w.r
    X,ZL=20,12; H=3
    top=floors*H+1
    w.box(0,-3,0,X,0,ZL,S+'fundament')
    for f in range(floors):
        y=f*H+1
        # перекрытие
        w.box(0,y-1,0,X,y-1,ZL,S+'beton_2') if f>0 else None
        # наружные стены
        for x in range(X+1):
            for z in (0,ZL):
                for dy in range(H):
                    seam = dy==H-1
                    w.set(x,y+dy,z,S+('serayapanelgorizontal' if seam else 'serayapanel'))
        for z in range(ZL+1):
            for x in (0,X):
                for dy in range(H):
                    w.set(x,y+dy,z,S+('serayapanelgorizontal' if dy==H-1 else 'serayapanel'))
        # внутренняя отделка: обои и пол
        wall=S+w.pick('oboi20','oboi24','oboi33','oboi_35','oboi_damask_2')
        wall2=S+w.pick('oboi20','oboi24','oboi33','oboi_35')
        floor=S+w.pick('parket','linolium','linolium_2','pol_5')
        w.box(1,y-1,1,X-1,y-1,ZL-1,floor)
        w.clear(1,y,1,X-1,y+H-2,ZL-1)
        # стены подъезда (x 8..12) и межкомнатные
        for z in range(1,ZL):
            for dy in range(H-1):
                w.set(8,y+dy,z,S+'belayastukaturka'); w.set(12,y+dy,z,S+'belayastukaturka')
        for dy in range(H-1):
            for x in range(1,8): w.set(x,y+dy,6,wall)
            for x in range(13,X): w.set(x,y+dy,6,wall2)
            for z in range(1,6): w.set(4,y+dy,z,wall); w.set(16,y+dy,z,wall2)
            for z in range(7,ZL): w.set(4,y+dy,z,wall); w.set(16,y+dy,z,wall2)
        # двери в комнатах (проёмы)
        for (x,z) in [(2,6),(6,6),(14,6),(18,6),(4,3),(16,3),(4,9),(16,9)]:
            w.clear(x,y,z,x,y+1,z)
        # двери квартир из подъезда
        for (x,f2) in [(8,'west'),(12,'east')]:
            w.set(x,y,8,S+'stalinskayadversruchkoyzakrr',facing=f2)
            w.set(x,y+1,8,'air')
        # окна: юг и север
        for x in (2,6,14,18):
            for z,fc in ((0,'north'),(ZL,'south')):
                if ruined and w.ch(0.35): w.clear(x,y,z,x,y+1,z); continue
                w.set(x,y,z,S+'oknovertikal',facing=fc); w.set(x,y+1,z,S+'oknovertikal',facing=fc)
        # окно подъезда (лестница) на севере
        w.set(10,y+1,0,S+'oknovertikal',facing='north')
        # мебель: запад — гостиная/спальня, восток — то же
        furnish_room(w,1,1,3,5,y,'s','living'); furnish_room(w,5,1,7,5,y,'s','bed')
        furnish_room(w,1,7,3,ZL-1,y,'n','kitchen'); furnish_room(w,5,7,7,ZL-1,y,'n','bath')
        furnish_room(w,13,1,15,5,y,'s','bed'); furnish_room(w,17,1,X-1,5,y,'s','living')
        furnish_room(w,13,7,15,ZL-1,y,'n','bath'); furnish_room(w,17,7,X-1,ZL-1,y,'n','kitchen')
        # подъезд: стены, лампа, почтовые ящики, электрощит
        w.box(9,y-1,1,11,y-1,ZL-1,S+'beton')
        w.set(10,y+H-2,6,S+'lampa1podezdon1') if not ruined or w.ch(0.5) else None
        w.set(11,y+1,1,S+w.pick('elektroshit1','elektroshit2','elektroshitoksin'),facing='south') if f>0 else None
        # балконы на юге
        for x in (2,18):
            if f==0: continue
            if ruined and w.ch(0.3): continue
            w.box(x-1,y-1,ZL+1,x+1,y-1,ZL+2,'smooth_stone_slab',type='top')
            for xx in range(x-1,x+2): w.set(xx,y,ZL+2,'iron_bars')
            w.set(x-1,y,ZL+1,'iron_bars'); w.set(x+1,y,ZL+1,'iron_bars')
            w.set(x,y,ZL,S+'vhodnayadverzakrr',facing='south'); w.set(x,y+1,ZL,'air')
            if w.ch(0.5): w.set(x,y,ZL+1,w.pick(D+'barrel',Z+'trash_bag_1',S+'pokrishka'),facing='south')
    # лестница: марши вдоль x внутри 9..11, z 2..10
    for f in range(floors-1):
        y=f*H+1
        zs=(2,3) if f%2==0 else (9,10)
        for i in range(H):
            zz=zs[0]+i if f%2==0 else zs[1]-i
            for x in (9,10,11):
                w.set(x,y+i,zz,'stone_brick_stairs',facing='south' if f%2==0 else 'north')
                for k in range(1,3): 
                    if w.get(x,y+i+k,zz)!='minecraft:air' and y+i+k<=y+H+1: w.set(x,y+i+k,zz,'air')
        # площадка и проём в перекрытии
        w.clear(9,y+H-1,zs[0],11,y+H-1,zs[1]+1 if f%2==0 else zs[1])
    # крыша с парапетом и выходом
    w.box(0,top-1,0,X,top-1,ZL,S+'beton')
    w.box(0,top,0,X,top,ZL,'gray_concrete_powder' if False else S+'beton_2')
    for x in range(X+1): w.set(x,top+1,0,S+'serayapanel'); w.set(x,top+1,ZL,S+'serayapanel')
    for z in range(ZL+1): w.set(0,top+1,z,S+'serayapanel'); w.set(X,top+1,z,S+'serayapanel')
    w.box(9,top+1,4,11,top+3,7,S+'beton'); w.set(10,top+1,8,'iron_door',facing='south',half='lower'); w.set(10,top+2,8,'iron_door',facing='south',half='upper')
    w.set(15,top+1,3,'lightning_rod'); w.set(4,top+1,8,'lightning_rod')
    for x in (3,7,13,17): w.set(x,top+1,6,'iron_bars') ; w.set(x,top+2,6,'iron_bars')
    # вход: дверь, козырёк, лавка, урна, контейнеры
    w.set(10,1,ZL,S+'vhodnayadverzakrr',facing='south'); w.set(10,2,ZL,'air')
    w.box(9,4,ZL+1,11,4,ZL+2,'smooth_stone_slab',type='bottom')
    w.set(10,3,ZL+1,S+'lampa2podezdon1') if not ruined else None
    w.box(8,0,ZL+1,12,0,ZL+3,S+'beton')
    w.set(9,1,ZL+1,S+'pochtovyyashik',facing='south') if False else None
    w.set(9,1,ZL-1,S+'pochtovyyashik',facing='north')
    w.set(13,1,ZL+2,D+'parkbenches',facing='south'); w.set(7,1,ZL+2,D+'parkbenches',facing='south')
    w.set(15,1,ZL+3,S+'musornykonteyner',facing='south'); w.set(16,1,ZL+3,S+'musornykonteyner_2',facing='south')
    w.set(17,1,ZL+3,Z+'trash_bag_1',facing='south'); w.set(5,1,ZL+3,S+'fonarstolb',facing='south')
    if ruined:
        # обвал угла верхних этажей
        for _ in range(260):
            x=r.randint(13,X); z=r.randint(0,ZL); y=r.randint(top-5,top+1)
            if (x-X)**2+(y-top)**2*0.6+((z-ZL/2)**2)*0.15<40: w.set(x,y,z,'air')
        for _ in range(80):
            x=r.randint(0,X); z=r.randint(0,ZL); y=r.randint(1,top)
            if w.get(x,y,z) and 'panel' in w.get(x,y,z) and w.ch(0.3): w.set(x,y,z,S+'beton_3_293')
        for _ in range(40):
            x=r.randint(13,X+3); z=r.randint(ZL+1,ZL+5); w.set(x,1,z,w.pick('cobblestone','gravel',S+'musor','andesite'))
        for _ in range(60):
            x=r.randint(0,X); z=r.choice((-1,ZL+1)); y=r.randint(1,10)
            if w.get(x,y,z) is None: w.set(x,y,z,'vine',**{'south' if z<0 else 'north':'true'})
    return w

def izba(seed=1, ruined=False):
    """Деревенский дом: сруб, двускатная крыша, крыльцо, двор с забором, сарай, колодец."""
    w=W(seed); r=w.r
    x0,z0,x1,z1=3,3,11,10
    log=w.pick('spruce_log','dark_oak_log'); plank=w.pick('spruce_planks','dark_oak_planks')
    w.box(x0,0,z0,x1,0,z1,'cobblestone'); w.box(x0,-2,z0,x1,-1,z1,'cobblestone')
    for y in (1,2,3):
        for x in range(x0,x1+1): w.set(x,y,z0,log,axis='x'); w.set(x,y,z1,log,axis='x')
        for z in range(z0,z1+1): w.set(x0,y,z,log,axis='z'); w.set(x1,y,z,log,axis='z')
    w.box(x0+1,0,z0+1,x1-1,0,z1-1,plank); w.clear(x0+1,1,z0+1,x1-1,3,z1-1)
    # окна с наличниками и ставнями
    for (x,z,f) in [(x0+2,z1,'south'),(x0+6,z1,'south'),(x0,z0+3,'west'),(x1,z0+4,'east'),(x0+4,z0,'north')]:
        w.set(x,2,z,'air' if ruined and w.ch(0.4) else 'glass_pane')
        dx,dz=(1,0) if f in('south','north') else (0,1)
        ox,oz={'south':(0,1),'north':(0,-1),'east':(1,0),'west':(-1,0)}[f]
        for s in (-1,1):
            w.set(x+dx*s+ox,2,z+dz*s+oz,'spruce_trapdoor',facing=OPP[f] if False else f,open='true',half='bottom') if w.ch(0.8) else None
        w.set(x+ox,3,z+oz,'spruce_stairs',facing=OPP[f],half='top')
        w.set(x+ox,1,z+oz,'spruce_trapdoor',facing=f,half='top')
    # дверь и крыльцо
    dx=x0+4
    w.set(dx,1,z1,'spruce_door',facing='north',half='lower',hinge='left'); w.set(dx,2,z1,'spruce_door',facing='north',half='upper',hinge='left')
    w.box(dx-1,0,z1+1,dx+1,0,z1+2,plank); w.set(dx,0,z1+3,'spruce_stairs',facing='north')
    w.set(dx-1,1,z1+2,'spruce_fence'); w.set(dx+1,1,z1+2,'spruce_fence'); w.set(dx-1,2,z1+2,'spruce_fence'); w.set(dx+1,2,z1+2,'spruce_fence')
    w.box(dx-1,3,z1+1,dx+1,3,z1+2,'spruce_slab',type='bottom')
    w.set(dx+1,2,z1+1,'lantern',hanging='false') if not ruined else None
    # крыша: скаты вдоль x
    for i in range(0,5):
        y=4+i; za=z0-1+i; zb=z1+1-i
        if za>zb: break
        for x in range(x0-1,x1+2):
            if za==zb: w.set(x,y,za,plank)
            else:
                w.set(x,y,za,'dark_oak_stairs',facing='south'); w.set(x,y,zb,'dark_oak_stairs',facing='north')
        for z in range(za+1,zb):
            w.set(x0,y,z,plank); w.set(x1,y,z,plank)
    w.set(x0,6,(z0+z1)//2,'glass_pane'); w.set(x1,6,(z0+z1)//2,'glass_pane')
    # печь с трубой
    w.box(x1-2,1,z0+1,x1-1,2,z0+2,'bricks'); w.set(x1-2,1,z0+3,'furnace',facing='south')
    w.box(x1-2,3,z0+1,x1-2,9,z0+1,'bricks'); w.set(x1-2,10,z0+1,'campfire',lit='false')
    for y in range(4,9):
        if w.get(x1-1,y,z0+1): pass
    # мебель
    w.set(x0+1,1,z0+1,S+'krovat',facing='south'); w.set(x0+1,2,z1-1,S+'kover_2',facing='north')
    w.set(x0+3,1,z0+1,S+'stol',facing='south'); w.set(x0+3,1,z0+2,S+'stul',facing='north'); w.set(x0+4,1,z0+1,S+'stul_2',facing='west')
    w.set(x0+1,1,z1-1,D+'oldtv',facing='east') if w.ch(0.5) else w.set(x0+1,1,z1-1,'chest',facing='east')
    w.set(x0+5,1,z1-1,'barrel',facing='up'); w.set(x0+6,1,z1-1,Z+'curtain_'+str(r.randint(1,5)),facing='north')
    w.set(x0+1,3,z0+3,'cobweb'); w.set(x1-1,3,z1-1,'cobweb')
    w.set(x0+4,3,(z0+z1)//2,'lantern',hanging='true') if not ruined else None
    w.set(x0+2,1,z0+4,S+'kovernapolny_'+str(r.randint(1,5)),facing='north')
    # двор: забор, огород, сарай, колодец
    for x in range(0,15):
        for z in (0,15):
            if w.ch(0.85 if not ruined else 0.55): w.set(x,1,z,Z+'woodenfence_'+str(r.randint(1,4)),facing='south' if z else 'north')
    for z in range(0,16):
        for x in (0,14):
            if w.ch(0.85 if not ruined else 0.55): w.set(x,1,z,Z+'woodenfence_'+str(r.randint(1,4)),facing='east' if x==0 else 'west')
    w.set(dx,1,15,'air'); w.set(dx+1,1,15,'air')
    w.box(0,0,0,14,0,15,'coarse_dirt') if False else None
    for x in range(1,3):
        for z in range(11,15): w.set(x,0,z,'farmland',moisture='0'); w.set(x,1,z,w.pick('dead_bush','air','air'))
    # сарай
    w.box(11,0,11,13,0,14,plank)
    for y in (1,2):
        for x in range(11,14): w.set(x,y,11,plank); w.set(x,y,14,plank)
        for z in range(11,15): w.set(13,y,z,plank)
    w.box(11,3,11,13,3,14,'spruce_slab',type='bottom')
    w.set(12,1,12,'hay_block'); w.set(12,1,13,T+'barrel',facing='west'); w.set(11,1,12,'composter')
    # колодец
    w.box(1,0,4,1,0,4,'water'); 
    for (a,b) in [(0,3),(1,3),(2,3),(0,4),(2,4),(0,5),(1,5),(2,5)]: w.set(a,1,b,'mossy_cobblestone')
    w.set(0,2,3,'spruce_fence'); w.set(2,2,5,'spruce_fence'); w.set(0,3,3,'spruce_slab'); w.set(1,3,4,'spruce_slab'); w.set(2,3,5,'spruce_slab'); w.set(1,2,4,'chain')
    if ruined:
        for _ in range(60):
            x=r.randint(x0-1,x1+1); z=r.randint(z0-1,z1+1); y=r.randint(4,9)
            if w.get(x,y,z) and ('stairs' in w.get(x,y,z) or 'planks' in w.get(x,y,z)) and w.ch(0.5): w.set(x,y,z,'air')
        for _ in range(20):
            x=r.randint(x0,x1); z=r.randint(z0,z1)
            if w.get(x,1,z) in (None,'minecraft:air'): w.set(x,1,z,w.pick('cobweb',S+'musor','dark_oak_slab'))
    return w

def shop(seed=1):
    """Сельмаг «Продукты»: кирпич, витрины, прилавок, полки, склад."""
    w=W(seed); r=w.r
    X,ZL=14,10
    w.box(0,0,0,X,0,ZL,S+'beton'); w.box(0,-2,0,X,-1,ZL,S+'fundament')
    brick=S+w.pick('kirpichpeschany','krasniykirpich','kirpichzolty')
    for y in range(1,5):
        for x in range(X+1): w.set(x,y,0,brick); w.set(x,y,ZL,brick)
        for z in range(ZL+1): w.set(0,y,z,brick); w.set(X,y,z,brick)
    w.box(1,0,1,X-1,0,ZL-1,S+w.pick('belayaplitka4','orangevayaplitka_1'))
    w.box(0,5,0,X,5,ZL,S+'beton_2'); w.box(-1,5,ZL+1,X+1,5,ZL+2,'smooth_stone_slab',type='bottom')
    # витрины
    for x in range(2,X-1):
        if x in (6,7,8): continue
        for y in (1,2,3): w.set(x,y,ZL,'air' if w.ch(0.25) else 'glass_pane')
    w.set(7,1,ZL,S+'vhodnayadverzakrr',facing='south'); w.set(7,2,ZL,'air')
    # вывеска
    for x in range(3,12): w.set(x,4,ZL+1,'red_concrete' if x%2 else 'white_concrete')
    # перегородка склада
    for y in range(1,5):
        for x in range(1,X): w.set(x,y,3,S+'belayastukaturka')
    w.clear(3,1,3,3,2,3)
    # прилавок и полки
    for x in range(2,X-1): w.set(x,1,5,'smooth_stone_slab',type='top') if x!=7 else None
    for x in range(1,X):
        w.set(x,1,4,w.pick(S+'polka1',S+'polka12','barrel','air'),facing='south') if w.get(x,1,4) is None else None
    w.set(1,1,4,S+'holodilnik',facing='south'); w.set(X-1,1,4,'cauldron')
    for x in range(1,X):
        for z in (1,2):
            if w.ch(0.6): w.set(x,1,z,w.pick(Z+'ammobox_'+str(r.randint(1,15)),D+'barrel','barrel',Z+'trash_bag_1'),facing='south')
    for _ in range(14):
        x=r.randint(1,X-1); z=r.randint(6,ZL-1)
        if w.get(x,1,z) is None: w.set(x,1,z,w.pick(S+'musor','cobweb',Z+'trash_bag_2',S+'stul'),facing='north')
    w.set(4,4,7,S+'lustraoff'); w.set(10,4,7,S+'lustraoff')
    w.set(X+1,1,ZL-2,S+'musornykonteyner',facing='west'); w.set(-1,1,ZL,S+'telbudka',facing='south')
    return w

def garages(seed=1):
    """Ряд гаражей: бетон, ворота, покрышки, бочки, мусор."""
    w=W(seed); r=w.r
    n=4; GW=5
    for i in range(n):
        x0=i*GW
        w.box(x0,0,0,x0+GW,0,7,S+'beton'); 
        for y in range(1,4):
            for z in range(0,8): w.set(x0,y,z,S+'beton_2'); w.set(x0+GW,y,z,S+'beton_2')
            for x in range(x0,x0+GW+1): w.set(x,y,0,S+'beton_2')
        w.box(x0,4,0,x0+GW,4,8,S+'shifer')
        if w.ch(0.35):
            for x in range(x0+1,x0+GW):
                for y in (1,2,3): w.set(x,y,7,'air')
        else:
            for x in range(x0+1,x0+GW):
                for y in (1,2,3): w.set(x,y,7,w.pick('iron_block','iron_block','light_gray_concrete') if y<3 or x!=x0+2 else 'iron_bars')
        for _ in range(4):
            x=r.randint(x0+1,x0+GW-1); z=r.randint(1,6)
            if w.get(x,1,z) is None: w.set(x,1,z,w.pick(S+'pokrishka',T+'barrel_'+str(r.randint(2,4)),'chest',D+'barrel',S+'musor','anvil'),facing='south')
        w.set(x0+2,3,3,'lantern',hanging='true') if w.ch(0.3) else None
    for x in range(-2,n*GW+3):
        if w.ch(0.15): w.set(x,1,10,w.pick(S+'pokrishka',S+'musor','gravel'),facing='south')
    return w

def bus_stop(seed=1):
    w=W(seed)
    w.box(0,0,0,6,0,3,S+'beton')
    for y in range(1,4): 
        for x in range(0,7): w.set(x,y,0,S+'beton_2')
        w.set(0,y,1,S+'beton_2'); w.set(6,y,1,S+'beton_2')
    w.box(0,4,0,6,4,3,'smooth_stone_slab',type='bottom')
    for x in range(1,6): w.set(x,1,1,D+'parkbenches',facing='south') if x in (2,4) else None
    w.set(1,2,0,S+'kover_1',facing='south') if False else None
    w.set(7,1,2,S+'fonarstolb',facing='south'); w.set(-1,1,2,S+'musornykonteyner_2',facing='south')
    return w

def transformer(seed=1):
    w=W(seed)
    w.box(0,0,0,4,0,4,S+'beton')
    for y in range(1,6):
        for x in range(5):
            for z in range(5):
                if x in (0,4) or z in (0,4): w.set(x,y,z,S+'kirpichsery' if False else S+'belykirpich_1')
    w.box(0,6,0,4,6,4,S+'shifer')
    w.set(2,1,4,'iron_door',facing='north',half='lower'); w.set(2,2,4,'iron_door',facing='north',half='upper')
    w.set(1,1,1,S+'elektroshitotkritiy',facing='south'); w.set(2,1,1,S+'elektroshit3',facing='south'); w.set(3,1,1,S+'elektroshit1',facing='south')
    for y in (4,5): w.set(0,y,2,'iron_bars'); w.set(4,y,2,'iron_bars')
    w.set(2,7,2,'lightning_rod')
    for x in range(-1,6): w.set(x,1,-2,'chain') if False else None
    return w
