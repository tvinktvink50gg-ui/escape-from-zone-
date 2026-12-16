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

Позы рук (static_idle) — свои, считает `handpose.py` под каждую пушку (кисть на рукояти, левая — под цевьём).
