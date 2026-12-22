# Модели и источники

- **АС «Вал»** — "AS Val" by Adrian Kozioł, CC BY 4.0
  https://sketchfab.com/3d-models/as-val-19866d2cb0bb45099185c93fee408f0a
  Скачать glTF и распаковать в `ref/asval/` (в git не кладём, 136 МБ). `zone_guns.py` раскладывает детали по костям TACZ
  (`VAL_PARTS`), масштабирует под фото сбоку и собирает атлас 4096×2048 (рельеф из карт нормалей запечён в цвет).
  Если папки нет — собирается запасной `val_traced()` (контуры по фото).

- **«Изделие № 62»** (гаусс-винтовка) — своя модель: `gauss.py` на наборе `mk.py` (примитивы с развёрткой + процедурные материалы), звук — `gauss_snd.py`.
- **ВСС «Винторез»** — "VSS Vintorez" by Artem Goyko, CC BY 4.0, https://sketchfab.com/3d-models/18e1f60286d346728f650984f4ae70aa (ref/vss/)
- **LR-300** — "LR-300 ML-A Assault Rifle" by Icaro Arrigoni, CC BY 4.0, https://sketchfab.com/3d-models/ac375d2498bd4a59a23a878312b6ac43 (ref/lr300/)
- **ОЦ-14 «Гроза»** — "OC-14 GROZA | Free lowpoly" by Vlasov Daniil, CC BY 4.0, https://sketchfab.com/3d-models/237825414bd341e798a0a09321935e60 (ref/groza/)
- **Гаусс-винтовка «Зона»** — "STALKER Gauss Rifle" by badams3D, CC BY 4.0, https://sketchfab.com/3d-models/d047d4fa034b4f7c9f4ae58960d159ae (ref/sgauss/; внешний вид — по мотивам S.T.A.L.K.E.R., GSC)
- **ПКП «Печенег»** — "PKP_pecheneg" by chipmunkman, CC BY 4.0, https://sketchfab.com/3d-models/ee7b308b1a7d45479776aa1ca57faf0f (ref/pkp/)
- **Bren Mk1** — "Bren Mk1 LMG" by maximiliaanmaene, CC BY 4.0, https://sketchfab.com/3d-models/df74f7e3720d469e8bf425407e7ddc34 (ref/bren/)
- **MG 42** — "MG42" by AxelK, CC BY 4.0, https://sketchfab.com/3d-models/f00a231e6fd046ecb4defb48c8dcd817 (ref/mg42/)
- **M249 SAW** — "Low-Poly M249 SAW" by TastyTony, CC BY 4.0, https://sketchfab.com/3d-models/76011c365636451c90a8e3a46c2d8ca5 (ref/m249/)
- **АК-74М** — "AK-74M" by Igor Pakov, CC BY 4.0, https://sketchfab.com/3d-models/677e001779844eb785b1695ae01e00bf (ref/ak74m/)
- **АН-94** — "AN-94 with scope" by duyvl12, CC BY 4.0, https://sketchfab.com/3d-models/b179411a2c0e40bead03d17868f53585 (ref/an94/; прицел снят)
- **РПК** — "RPK" by Homie, CC BY 4.0, https://sketchfab.com/3d-models/6e35e0e2bf6b41899436a63e4c493d11 (ref/rpk/)
- **SIG SG 550** — "low-poly SIG SG-550" by D_U, CC BY 4.0, https://sketchfab.com/3d-models/b3d1a00822d848f0b091ad4805918de8 (ref/sg550/)
- **L85A1** — "low-poly L85A1" by D_U, CC BY 4.0, https://sketchfab.com/3d-models/64ad08c4615c4b1982cb14496ed9c07a (ref/l85a1/)
- **M4A1** — "M4A1 rifle" by Tymon Kasprzak, CC BY 4.0, https://sketchfab.com/3d-models/8094386874c84ef395844b3e38a9e790 (ref/m4a1/)
- **HK G36** — "G36" by Siedh, CC BY 4.0, https://sketchfab.com/3d-models/2700edb07df64df094253fd60821396a (ref/g36/; оптика снята, гранатомёт AG36 — куски gl, отдельной модификацией потом)
- **HK416** — "HK416" by tzq7, CC BY 4.0, https://sketchfab.com/3d-models/328c8274c1e1473d9baff4c14a0a6d47 (ref/hk416/; прицел и фонарь сняты)
- **Steyr AUG** — "Steyr AUG" by quick_loop, CC BY 4.0, https://sketchfab.com/3d-models/5d6189495ac4406f82eca848bbb6fa95 (ref/aug/)
- **FN SCAR-L** — "FN-SCAR L" by wertat, CC BY 4.0, https://sketchfab.com/3d-models/5951c446c76343e2a03bee582881e417 (ref/scarl/)
- **FN SCAR-H** — "FN SCAR-H" by Alex_Z, CC BY 4.0, https://sketchfab.com/3d-models/ba1c338e87fa45c99be0baef5aa8ccd7 (ref/scarh/)
- **Beretta 92FS** — "low-poly Beretta 92FS" by D_U, CC BY 4.0, https://sketchfab.com/3d-models/587075dd58aa41d583d70d942af1d100 (ref/beretta/)
- **HK USP** — "HK USP" by sh4m4n, CC BY 4.0, https://sketchfab.com/3d-models/677eccfc47004ac7a174c499e154118c (ref/usp/)
- **L96A1** — "Accuracy International L96A1 / Arctic Warfare" by ruslanzod, CC BY 4.0, https://sketchfab.com/3d-models/9a7ae8a6d5164b34bf7d0e83e6721f1d (ref/l96a1/)
- **CZ Scorpion EVO 3** — "CZ Scorpion EVO 3 GameReady" by Plaxa, CC BY 4.0, https://sketchfab.com/3d-models/2e18d602a3ce413890071291b74b5244 (ref/evo3/)
- **FN P90** — "FN P90 - LowPoly model" by Ivan.Konrad, CC BY 4.0, https://sketchfab.com/3d-models/af2274dbed31422eb7142d354424bcba (ref/p90/)
- **HK417** — "Heckler & Koch HK417" by Shamil_228, CC BY 4.0, https://sketchfab.com/3d-models/b0d7dd576c5c472a90e4d0e335d45a80 (ref/hk417/)
- **HK MP7** — "H&K MP7 A1" by Steve Henry, CC BY 4.0, https://sketchfab.com/3d-models/27cd4b48fb14451c86adad4c559082d6 (ref/mp7/)
- **KRISS Vector** — "Kriss Vector" by Robin Vandenberghe, CC BY 4.0, https://sketchfab.com/3d-models/47e55aeceb8d441493f77330a33d28b8 (ref/vector/)
- **Mossberg 500** — "Mossberg 500" by dolon56, CC BY 4.0, https://sketchfab.com/3d-models/fba61dc7d03b44a783cad615bdca6c59 (ref/mossberg/)
- **ПП-19 «Бизон»** — "PP-19 Bizon" by 42manako, CC BY 4.0, https://sketchfab.com/3d-models/384b7eb873f6438ca135a20dc67579eb (ref/bizon/)
- **ПП-19-01 «Витязь»** — "PP-19-01 Vityaz-SN" by 42manako, CC BY 4.0, https://sketchfab.com/3d-models/43fce0b509a241a8aedb4471758dc5e9 (ref/vityaz/)
- **Remington 870** — "Remington 870" by Jazavac, CC BY 4.0, https://sketchfab.com/3d-models/d7cd704167ee4ed8a3b266bfd2db6623 (ref/r870/)
- **Сайга-12** — "Saiga-12" by 42manako, CC BY 4.0, https://sketchfab.com/3d-models/2f2cce6204f14a9e8f7812141e8d63a4 (ref/saiga/)
- **СР-25** — "SR-25 (Low-Poly)" by GoldbergR, CC BY 4.0, https://sketchfab.com/3d-models/e66b6868673743cfaa5ede6b31d8f0cc (ref/sr25/)
- **СВ-98** — "SV-98 Sniper Rifle" by Mateusz Woliński, CC BY 4.0, https://sketchfab.com/3d-models/9167543c8cee476a9c027dd9e6f5aee4 (ref/sv98/)
- **СВД** — "SVD «Dragunov»" by Sergei3D, CC BY 4.0, https://sketchfab.com/3d-models/7e5c38ec11b54b08b14e49843ad04ed5 (ref/svd/)
- **Franchi SPAS-12** — "The Franchi SPAS-12" by Ecler, CC BY 4.0, https://sketchfab.com/3d-models/dfb4e1671b5b49e7b8a54cd120fc4d9f (ref/spas/)
- **USAS-12** — "USAS-12" by Greebly_, CC BY 4.0, https://sketchfab.com/3d-models/e9403ad693774c8da756273a49c7a404 (ref/usas/)
- **АКМ** — "AKM Assault Rifle | Game Ready Model" by kennethtzh, CC BY 4.0, https://sketchfab.com/3d-models/8b6ce77441f8446786e0680d61d327db (ref/akm/)
- **АКС-74У** — "Animated AKs-74u" by Vlasov Daniil, CC BY 4.0, https://sketchfab.com/3d-models/34220aaa62e44b34b7d5ac30701f2b5f (ref/aks74u/; руки из модели не используются)
- **Desert Eagle** — "Desert Eagle" by ELIZION, CC BY 4.0, https://sketchfab.com/3d-models/cabde59f5cf24effaf80536e35d04e95 (ref/deagle/)
- **HK G28** — "HK G28 Sniper Rifle" by trolosqlfod, CC BY 4.0, https://sketchfab.com/3d-models/hk-g28-sniper-rifle-997840668e1e4c1384c7220563323085 (ref/g28/; заменил MR762)
- **HK MR762** (больше не в паке) — "low-poly HK MR762" by D_U, CC BY 4.0, https://sketchfab.com/3d-models/46e569f1a43244bd94743c05f9c7016f (ref/mr762/; заменил HK417)
- **ППШ-41** — "PPSh-41" by Artem Goyko, CC BY 4.0, https://sketchfab.com/3d-models/089bdfb09ada407da3e75cfcbe2180fe (ref/ppsh/)
- **РПД** — "RPD Hand Machinegun" by Polly Hermiston, CC BY 4.0, https://sketchfab.com/3d-models/6e6b6f55c3544bb6a817b51b82a42a76 (ref/rpd/)
- **РПК-16** — "RPK-16" by 42manako, CC BY 4.0, https://sketchfab.com/3d-models/700a3bdda1c1464db970b0f5555ba07d (ref/rpk16/)
- **Анимации Beretta и Desert Eagle, доставание/убирание пистолетов, магазин с патронами Beretta и USP** — "animated pistol" by DJMaesen, CC BY 4.0, https://sketchfab.com/3d-models/animated-pistol-bd896167e7ca44f19597d3afe6a8d83f (изменено, руки не используются)
- **Анимации перезарядки USP** — "FPS pistol animations" by Cransh, CC BY 4.0, https://sketchfab.com/3d-models/fps-pistol-animations-0d7a343dcb6f401197a73c91aee93f6d (изменено, руки не используются)
- **Анимации АК-74М, АКМ, РПК, РПК-16, «Сайга», «Витязь», АН-94** — "AK-74M Animations (BLENDER)" by LokitoBlu (модель оружия — FJH), CC BY 4.0, https://sketchfab.com/3d-models/ak-74m-animations-blender-effd52406532433eaac9454740572c57 (изменено, руки и модель не используются)

Позы рук (static_idle) — свои, считает `handpose.py` под каждую пушку (кисть на рукояти, левая — под цевьём).
