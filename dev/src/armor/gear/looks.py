"""как выглядит костюм на человеке: одежда; броник, если он часть костюма (тогда свои броник и разгрузку не надеть); шлем целиком (встроенный — маску и каску надеть нельзя); на спине → stalarmor_looks.json"""
import json; R0='/home/claude/escape-from-zone-/dev/src/'
T="""
skvoznyak chem_dark carrier_olive seva_green tanks_g
taran digital assault_digital - -
bastion black stone_black exo_black exo_b
karkas camo assault_green exo_green exo_g
polyn chem_tan - seva_tan tanks
guard_blue guard - - -
heavy_blue guard sapper_grey - -
heavy_green green stone_olive - -
heavy_digital digital stone_olive - -
loner_1 olive - - pack_olive
loner_2 snow assault_snow - -
loner_3 camo - - -
loner_4 denim - - pack_brown
loner_5 green - - -
loner_6 brown - - pack_brown
loner_7 olive - - pack_black
bandit_1 bandit - - -
bandit_2 brown - - -
bandit_3 telnik - - -
bandit_4 black - - -
bandit_5 plaid - - -
bandit_6 worker - - -
duty_1 duty - - -
duty_2 duty stone_black - -
duty_3 duty - - pack_black
duty_4 duty - - pack_olive
heavy_1 green stone_olive - -
merc_1 navy - - pack_black
merc_2 navy assault_black - -
merc_3 sweater - - -
merc_4 tan - - -
monolith_1 snow assault_snow - -
sci_guard_1 guard assault_black - -
sci_guard_2 guard - - pack_black
sci_guard_3 guard sapper_grey exo_grey exo_s
sci_guard_4 birch assault_green - -
ssp_orange chem_orange - sphere_orange tanks
ssp_green chem_green - sphere_green tanks_g
ssp_blue chem_blue - sphere_blue tanks
ssp_grey chem_grey - sphere_grey tanks_g
hoodie sweater - - -
hoodresp camo - - pack_brown
ozk chem_dark - seva_green -
army digital - - -
veterheavy camo assault_green - pack_olive
psz5 duty - - -
psz9md duty stone_black exo_black pack_black
dolgexo duty assault_black exo_black exo_b
dolghood duty - - pack_brown
stalkersuit olive - - pack_brown
hoodcoat brown - - -
zaryaheavy camo assault_tan - pack_olive
banditjacket bandit - - -
banditheavy brown - - pack_black
freedomlight camo - - pack_olive
freedomexo camo assault_green exo_green exo_g
mercheavy navy assault_digital - -
mercexo navy assault_black exo_grey exo_s
spetsnaz black assault_black - -
taktik camo - - pack_black
taktikg digital assault_digital - -
milpatrol birch - - -
milscout digital - - pack_digital
milsignal digital - - pack_digital
milmedic digital - - pack_digital
milsapper digital sapper_lite - -
milofficer green - - -
milchem chem_dark carrier_olive seva_green tanks_g
milstorm digital assault_digital - -
milnight black - - -
milwinter snow - - pack_olive
armygas digital - - -
ecolog chem_green - sphere_green tanks_g
monolithexo snow assault_snow exo_grey exo_s
scilab worker - - -
scihazorange chem_orange - seva_grey -
scihazblue chem_blue - sphere_blue tanks
ecologm chem_tan - seva_tan tanks
scirad chem_grey sapper_grey seva_grey tanks_g
scifield olive - - pack_brown
exoscout camo - - exo_g
exoheavy digital stone_olive exo_green exo_g
exorust brown scrap_rust exo_rust exo_r
juggernaut green stone_olive exo_green -
strizh black assault_black exo_black exo_b
apostol green stone_olive exo_green exo_g
hvyloner olive stone_olive exo_green -
hvybandit brown scrap_dark exo_rust -
sxbandit brown scrap_rust exo_rust exo_r
hvyfreedom camo stone_olive exo_green pack_olive
sxfreedom camo stone_olive exo_green exo_g
hvyduty duty stone_black exo_black -
sxduty duty stone_black exo_black exo_b
sxmerc navy stone_black exo_grey exo_s
hvymil digital stone_olive exo_green -
sxmil digital stone_olive exo_green exo_g
hvymono snow sapper_grey exo_grey -
sxmono snow sapper_grey exo_grey exo_s
leather brown - - -
bandit bandit - - -
zarya camo - - -
berill digital assault_green - -
veter camo - - pack_olive
psz duty assault_black - -
merc navy - - -
scisampler chem_blue - seva_grey -
scianomaly chem_orange - sphere_orange tanks
scigranit chem_grey assault_green sphere_grey tanks_g
scipsilab worker - - -
sciradiolog chem_tan carrier_olive seva_tan tanks
scibio sweater - - pack_brown
seva chem_green - seva_green tanks_g
monolith snow - - -
exo camo assault_green exo_green exo_g
servoexo tan assault_tan exo_green exo_g
exokremen digital stone_olive exo_green exo_g
exomolot duty stone_black exo_black exo_b
exogranit camo stone_olive exo_green exo_g
brodyaga olive - - pack_brown
"""
TINT=dict(chem_orange='#c0642a',chem_green='#6d7d3a',chem_blue='#4a7c99',chem_grey='#6a6e60',chem_tan='#9a8860',chem_dark='#3f4a35')
o={}
for l in T.strip().split('\n'):
    i,w,v,h,b=l.split(); d=dict(wear=w)
    if v!='-': d['vest']=v
    if h!='-': d['own']=h
    if b!='-': d['back']=b
    if w in TINT: d['tint']=TINT[w]
    o[i]=d
import os
for k in o.values():
    assert os.path.exists(R0+f"face/pkg/assets/stalface/textures/body/{k['wear']}.jpg"),k
    for a in ('own','back'): assert a not in k or os.path.exists(R0+f"armor/pkg/assets/stalarmor/textures/gear/{k[a]}.jpg"),k
    assert 'vest' not in k or os.path.exists(R0+f"armor/pkg/assets/stalarmor/textures/vest/{k['vest']}.jpg"),k
json.dump(o,open(R0+'armor/pkg/stalarmor_looks.json','w'),indent=0); print(len(o))
Z=dict(armor_6b2='slim_olive',armor_6b23_1='plate_olive',armor_6b23_2='storm_green',jpc_armor='plate_multi',armor_defender_2='plate_black')
for k,v in Z.items(): o['zerocontact:'+k]=dict(wear='camo',vest=v)
for k,v in dict(stalker_vest='chest_khaki',granit_vest='plate_olive').items(): o['stalvest:'+k]=dict(wear='olive',vest=v)
for k in ('ghillie',): o.pop(k,None)
# защита от заражения у герметичных костюмов stalmil (у stalarts свои цифры): био, радиация
S=dict(skvoznyak=(65,45),bastion=(55,40),karkas=(50,35),polyn=(80,65),sci_guard_3=(55,40),ssp_orange=(80,60),ssp_green=(80,60),ssp_blue=(80,60),ssp_grey=(85,70))
for k,(b,r) in S.items(): o[k]['bio']=b; o[k]['rad']=r
json.dump(o,open(R0+'armor/pkg/stalarmor_looks.json','w'),indent=0)
# фильтр
