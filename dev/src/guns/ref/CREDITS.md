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

Позы рук (static_idle) — свои, считает `handpose.py` под каждую пушку (кисть на рукояти, левая — под цевьём).
