"""как выглядит костюм на человеке: одежда; броник (если свой не надет); шлем целиком (встроенный — маску и каску надеть нельзя); на спине → stalarmor_looks.json"""
import json; R0='/home/claude/escape-from-zone-/dev/src/'
T="""
skvoznyak chem_dark carrier_olive seva_green tanks_g
taran digital assault_digital - -
bastion black sapper_black exo_black exo_b
karkas camo assault_green exo_green exo_g
polyn chem_tan - seva_tan tanks
guard_blue guard carrier_navy - -
heavy_blue guard sapper_grey - -
heavy_green green sapper_olive - -
heavy_digital digital sapper_olive - -
loner_1 olive - - pack_olive
loner_2 snow assault_snow - -
loner_3 camo rig_olive - -
loner_4 denim - - pack_brown
loner_5 green carrier_olive - -
loner_6 brown rig_coyote - pack_brown
loner_7 olive - - pack_black
bandit_1 bandit - - -
bandit_2 brown - - -
bandit_3 telnik - - -
bandit_4 black scrap_dark - -
bandit_5 plaid - - -
bandit_6 worker - - -
duty_1 duty carrier_black - -
duty_2 duty sapper_black - -
duty_3 duty old_red - pack_black
duty_4 duty old_red - -
heavy_1 green sapper_olive - -
merc_1 navy rig_black - -
merc_2 navy assault_black - -
merc_3 sweater carrier_black - -
merc_4 tan carrier_coyote - -
monolith_1 snow assault_snow - -
sci_guard_1 guard assault_black - -
sci_guard_2 guard carrier_navy - pack_black
sci_guard_3 guard sapper_grey exo_grey exo_s
sci_guard_4 birch assault_green - -
ssp_orange chem_orange - sphere_orange tanks
ssp_green chem_green - sphere_green tanks_g
ssp_blue chem_blue - sphere_blue tanks
ssp_grey chem_grey - sphere_grey tanks_g
hoodie sweater - - -
hoodresp camo rig_olive - -
ozk chem_dark - seva_green -
army digital old_khaki - -
veterheavy camo assault_green - pack_olive
psz5 duty carrier_black - -
psz9md duty sapper_black exo_black pack_black
dolgexo duty assault_black exo_black exo_b
dolghood duty old_red - -
stalkersuit olive rig_coyote - pack_brown
hoodcoat brown - - -
zaryaheavy camo assault_tan - pack_olive
banditjacket bandit - - -
banditheavy brown scrap_dark - -
freedomlight camo rig_olive - -
freedomexo camo assault_green exo_green exo_g
mercheavy navy assault_digital - -
mercexo navy assault_black exo_grey exo_s
spetsnaz black assault_black - -
taktik camo carrier_multi - -
taktikg digital assault_digital - -
milpatrol birch old_birch - -
milscout digital rig_olive - -
milsignal digital carrier_olive - pack_digital
milmedic digital carrier_olive - pack_digital
milsapper digital sapper_lite - -
milofficer green - - -
milchem chem_dark carrier_olive seva_green tanks_g
milstorm digital assault_digital - -
milnight black carrier_black - -
milwinter snow carrier_snow - pack_olive
armygas digital old_khaki - -
ecolog chem_green - sphere_green tanks_g
monolithexo snow assault_snow exo_grey exo_s
scilab worker - - -
scihazorange chem_orange - seva_grey -
scihazblue chem_blue - sphere_blue tanks
ecologm chem_tan - seva_tan tanks
scirad chem_grey sapper_grey seva_grey tanks_g
scifield olive - - pack_brown
exoscout camo - - exo_g
exoheavy digital sapper_olive exo_green exo_g
exorust brown scrap_rust exo_rust exo_r
juggernaut green sapper_olive exo_green -
strizh black carrier_black exo_black exo_b
apostol green sapper_olive exo_green exo_g
hvyloner olive sapper_olive exo_green -
hvybandit brown scrap_dark exo_rust -
sxbandit brown scrap_rust exo_rust exo_r
hvyfreedom camo sapper_olive exo_green pack_olive
sxfreedom camo sapper_olive exo_green exo_g
hvyduty duty sapper_black exo_black -
sxduty duty sapper_black exo_black exo_b
sxmerc navy sapper_black exo_grey exo_s
hvymil digital sapper_olive exo_green -
sxmil digital sapper_olive exo_green exo_g
hvymono snow sapper_grey exo_grey -
sxmono snow sapper_grey exo_grey exo_s
leather brown - - -
bandit bandit - - -
zarya camo rig_coyote - -
berill digital assault_green - -
veter camo carrier_multi - pack_olive
psz duty assault_black - -
merc navy carrier_navy - -
scisampler chem_blue - seva_grey -
scianomaly chem_orange - sphere_orange tanks
scigranit chem_grey assault_green sphere_grey tanks_g
scipsilab worker - - -
sciradiolog chem_tan old_khaki seva_tan tanks
scibio sweater - - pack_brown
seva chem_green - seva_green tanks_g
monolith snow carrier_snow - -
exo camo assault_green exo_green exo_g
servoexo tan assault_tan exo_green exo_g
exokremen digital sapper_olive exo_green exo_g
exomolot duty sapper_black exo_black exo_b
exogranit camo sapper_olive exo_green exo_g
brodyaga olive rig_coyote - pack_brown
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
Z=dict(armor_6b2='old_khaki',armor_6b23_1='carrier_olive',armor_6b23_2='assault_green',jpc_armor='carrier_coyote',armor_defender_2='carrier_black')
for k,v in Z.items(): o['zerocontact:'+k]=dict(wear='camo',vest=v)
for k,v in dict(stalker_vest='rig_coyote',granit_vest='carrier_olive').items(): o['stalvest:'+k]=dict(wear='olive',vest=v)
for k in ('ghillie',): o.pop(k,None)
# защита от заражения у герметичных костюмов stalmil (у stalarts свои цифры): био, радиация
S=dict(skvoznyak=(65,45),bastion=(55,40),karkas=(50,35),polyn=(80,65),sci_guard_3=(55,40),ssp_orange=(80,60),ssp_green=(80,60),ssp_blue=(80,60),ssp_grey=(85,70))
for k,(b,r) in S.items(): o[k]['bio']=b; o[k]['rad']=r
json.dump(o,open(R0+'armor/pkg/stalarmor_looks.json','w'),indent=0)
# фильтр
