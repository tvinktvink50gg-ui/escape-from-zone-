# настройки пушек для onegun.py (номера кусков — tools/sideview.py). lev — выровнять модель по куску-стволу; move — сдвинуть куски (система glTF)
R = lambda a, b: list(range(a, b + 1))
OLD_CREDIT = {'svd': '7e5c38ec11b54b08b14e49843ad04ed5', 'ppsh': '089bdfb09ada407da3e75cfcbe2180fe', 'aks74u': '34220aaa62e44b34b7d5ac30701f2b5f', 'mossberg': 'fba61dc7d03b44a783cad615bdca6c59', 'hk416': '328c8274c1e1473d9baff4c14a0a6d47',
              'spas': 'dfb4e1671b5b49e7b8a54cd120fc4d9f', 'm4a1': '8094386874c84ef395844b3e38a9e790', 'l96a1': '9a7ae8a6d5164b34bf7d0e83e6721f1d', 'sr25': 'e66b6868673743cfaa5ede6b31d8f0cc', 'pkp': 'ee7b308b1a7d45479776aa1ca57faf0f'}
ONE = {
    'svd': dict(B, dir='svdn', fwd='+z', up='+y', mm=1376, mats=['SVD_Mat'], barrel=[0], drop=[0], front=[22, 15], rear=[20, 16], mag=[40, 24, 23, 26, 27], bolt=[14], grip_px=(395, 150), stock=[34, 11, 19, 29, 39, 37, 38, 6, 12, 13, 18, 43, 45],
                credit=CC('SVD (Dragunov) *Updated*', 'WillyG99', 'd4a9412275aa4974b146ad8ce9dc5fc2')),
    'ppsh': dict(B, dir='ppshn', bake=dict(metal=50, edge=1.0), fwd='+z', up='+y', mm=843, mats=['Scene_-_Root'], barrel=[34], front=[26, 38], rear=[22], mag=[10, 12, 13, 2, 37, 41, 43, 44], bolt=[3, 4], grip_px=(520, 180), stock=[24],
                 credit=CC('PPSH-41', 'Austin Crane (Euclid)', 'e1a2b53b0acd447ea66bd6d07efa0b31')),
    'pkp': dict(anim='tacz:ak74m', center=True, auto_sy=False, dir='pkm', bake=dict(metal=50, sat=.5, warm=.62, edge=.8), kind='belt', eject_side='left', idle_up=1.2, idle_back=2, fwd='+z', up='+y', mm=1192, mats=['BODY'], barrel=[92], front=[84], rear=[101, 104], grip=[21], stock=[17, 4, 88, 2, 3, 86], mag=R(125, 132) + R(22, 36) + [39, 40], bolt=[37, 38, 50], post=.05,
                credit=CC('PKM Machine Gun', 'Li Zheng', '79bc67a78b434e65950f0257fe5f09a5')),
    'aks74u': dict(B, dir='aksun', bake=dict(metal=55, sat=.8), fwd='-z', up='+y', mm=730, mats=['AKS_Material', 'AKS_dtk'], layout={'AKS_Material': (0, 0, 2048), 'AKS_dtk': (2048, 0, 512)}, atlas_wh=(2560, 2048), barrel=[94], front=[82], rear=[72, 74, 70, 75, 71, 76], mag=[61, 62, 63], bolt=[0, 65], grip=[64],
                   stock=R(6, 11) + [15, 16, 17, 18, 19], credit=CC('AKS-74U/АКС-74У (free 3d model)', 'chyzhykov.roman', '5670ee6abc1d4a81acb27a49a5f2c9af')),
    'mossberg': dict(B, dir='m590', bake=dict(metal=48, edge=.8), kind='tube', action='pump', fwd='-z', up='+y', mm=1010, mats=['m590_furniture', 'm590_receiver'], barrel=[26], axis_u=None, front=[12, 16], rail=[6], bolt=[33, 31, 41, 7, 27], stock=[36, 38, 39, 40, 35], grip_px=(1100, 130), post=.02,
                     credit=CC('Mossberg 590 Mariner', '8sianDude', 'dc5b2d69587344229b60b1a7dbe07a81')),
    'hk416': dict(anim='tacz:ak74m', center=True, auto_sy=False, post=.0, dir='hk416n', fwd='-x', up='+y', mm=900, mats=['material', 'Sights'], layout={'material': (0, 0, 2048), 'Sights': (2048, 0, 512)}, atlas_wh=(2560, 2048), barrel=[0], front=[4], rear=[110, 111], rail=[9], drop=[29, 31, 32, 54, 58, 60, 62, 82], mag=[30, 35], bolt=[75, 77, 78],
                  grip=[74, 76, 81], stock=R(83, 107), credit=CC('HK 416 A7 (free download)', 'r4m', 'a16768f0ffa24737a4fe324a411cfbd9')),
    'spas': dict(anim='tacz:ak74m', center=True, auto_sy=False, dir='spasn', eye=15.0, kind='tube', fwd='+z', up='+y', mm=790, mats=['canon', 'corps', 'crosse', 'reste'], barrel=[59], front=[9], rear=[7, 31], bolt=[64], grip=[57], credit=CC('SPAS 12 shotgun', 'quick_loop', 'a0f118ec8a984f09b602fb3a54f56a9e')),
    'm4a1': dict(anim='tacz:ak74m', center=True, auto_sy=False, dir='m4n', bake=dict(metal=48, edge=.7, mats={'colt_m4_main': dict(erase=[(.525, .39, .613, .478, .616, .42, .627, .475)])}), fwd='+z', up='+y', mm=840, lev=(24, 79, 10), mats=['colt_m4_main', 'colt_m4_furniture', 'matech_rear_sight', 'stanag_mag'], layout={'colt_m4_main': (0, 0, 2048), 'colt_m4_furniture': (2048, 0, 1024), 'stanag_mag': (2048, 1024, 768), 'matech_rear_sight': (3072, 0, 512)}, atlas_wh=(3584, 2048),
                 barrel=[35], drop=R(85, 116) + [8], front=[24], rear=[79], post=.02, mag=[68, 69, 70, 71], bolt=[32, 44, 27, 36], grip=[60, 59], stock_px=1, px=[('stock', 40, 0, 480, 400)], rail=[65], credit=CC('Colt M4A1 Carbine', '8sianDude', 'fa4a73faf4234e5db4066335074a7655')),
    'l96a1': dict(B, dir='awm', action='bolt', fwd='-x', up='+y', mm=1180, mats=['lambert3'], barrel=[0], rail=[13], sy_rail=.6, irons='rail', drop=R(34, 46), mag=[49, 50], bolt=R(27, 33), grip_px=(1160, 225), stock=[24, 25, 26],
                  credit=CC('AWM', 'ErhanMatur', 'bacc05ad5c074c9daa3aa7ca02766a6c')),
    'sr25': dict(anim='tacz:ak74m', center=True, auto_sy=False, post=.02, dir='ar10', bake=dict(metal=40, edge=.8, gain=.85), fwd='+z', up='+y', mm=1016, lev=(36, 33, 8), mats=['ar-10t_receivers', 'ar-10t_furniture', 'ar-10b_magazine', 'kac_flip_sights'], layout={'ar-10t_receivers': (0, 0, 2048), 'ar-10t_furniture': (2048, 0, 1024), 'ar-10b_magazine': (2048, 1024, 768), 'kac_flip_sights': (3072, 0, 512)}, atlas_wh=(3584, 2048),
                 barrel=[65], drop=R(0, 22) + R(43, 50) + [54], front=[36], rear=[33], mag=[23, 24, 27], bolt=[72, 60, 82, 69, 71], grip=[95], stock=[57, 85, 87, 89, 90, 93, 94, 96, 97], rail=[63],
                 credit=CC('Armalite AR-10(T) Battle Rifle', '8sianDude', '415a20e0f50c4e1a9c2da542857c4737')),
}
ONE['mossberg'].pop('axis_u'); ONE['m4a1'].pop('stock_px')

P_SND = lambda n: Z.snd(n, file=n)
ONE.update({
    'pm': dict(B, dir='pm', kind='pistol', fwd='+x', up='+y', mm=161, mats=['Makarov'], bake=dict(metal=50), barrel=[8], front=[16], rail=[16], post=.05, grip=[14], mag=[2, 3], bolt=[16, 9, 10, 12, 13, 17], credit=CC('Makarov pistol', 'FractalStructure', '706d9e315ed44f8ab140beb9c8325b4b'),
               spec=dict(name='ПМ', desc='Пистолет Макарова: простой и надёжный, первый ствол сталкера. Магазин на 8 патронов.', rounds=8, modes=['semi'], rpm=350, dmg=4.6, aimacc=.05, kind='pistol', en='Makarov PM', ammo='tacz:9mm', sounds=P_SND('m9a4'), shell='9x19', weight=.7, recipe_iron=10, recipe_logs=0)),
    'tt33': dict(B, dir='tt33', kind='pistol', fwd='+z', up='+y', mm=285, mats=['TT_checker_4096x4096_UV_GRID'], bake=dict(metal=52, edge=1.1), barrel=[11], front=[30], rail=[30], post=.05, grip=[0, 28], mag=[7] + R(13, 26), bolt=[30, 3, 27, 12], drop=[5, 6, 8, 9], move_px=[([7] + R(13, 26), (-548, 644))],
                 credit=CC('Tulsky Tokarev(TT)', 'egorbelous', '525134dace5646f282b7ce727e787fe2'),
                 spec=dict(name='ТТ-33', desc='Пистолет Токарева под 7,62×25: плоский, быстрая пуля хорошо пробивает броню. 8 патронов.', rounds=8, modes=['semi'], rpm=340, dmg=5.6, aimacc=.05, kind='pistol', en='Tokarev TT-33', ammo='tacz:762x25', sounds=P_SND('m9a4'), shell='762x25', weight=.8, recipe_iron=12, recipe_logs=0)),
    'nagant': dict(anim='tacz:ak74m', center=True, auto_sy=False, dir='nagant', kind='pistol', fwd='+x', up='+y', mm=234, lev=8, mats=['Body.001', 'Drum.001', 'Bullet.001'], layout={'Body.001': (0, 0, 2048), 'Drum.001': (2048, 0, 1024), 'Bullet.001': (2048, 1024, 512)}, atlas_wh=(3072, 2048), bake=dict(metal=50), barrel=[8], front=[7], rail=[1], post=.03,
                   grip_px=(300, 285), drop=[0] + R(17, 45), bolt=[9] + R(46, 59), mag=[], credit=CC('Nagant M1895 Revolver', 'Mateusz Woliński', 'd8ce5431c53c4f32af9c82fbd2ffeac6'),
                   spec=dict(name='Наган М1895', desc='Револьвер Нагана: семь патронов в барабане, заряжается по одному через дверцу. Не боится грязи.', rounds=7, modes=['semi'], rpm=170, dmg=6.4, aimacc=.04, kind='pistol', en='Nagant M1895', ammo='tacz:762x25', sounds=P_SND('m9a4'), shell=None, weight=.8, recipe_iron=12, recipe_logs=1)),
})
