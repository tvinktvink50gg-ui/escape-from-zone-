package ru.tvink.stalmut;

import ru.tvink.stalmut.anim.Pose.Style;

/** Виды мутантов. walk/run — «скорость» майнкрафта (блоков за тик ≈ 2,16·v²) */
public enum Kind {
    RAT("rat", "Крыса", Style.DOG, .55f, .45f, 5, 1.5, .20, .37, 0, 0, 0x4a423a, 0xb98a86, 4, 8),
    BLIND_DOG("blind_dog", "Слепой пёс", Style.DOG, .8f, .95f, 16, 3.5, .21, .40, 0, 0, 0x6a5a50, 0x3a2a24, 3, 6),
    FLESH("flesh", "Плоть", Style.PIG, 1.15f, 1.15f, 34, 5, .19, .32, 1, .3, 0xb0786a, 0x6a3a30, 1, 2),
    BOAR("boar", "Кабан", Style.PIG, 1.15f, 1.2f, 55, 9, .19, .43, 4, .6, 0x3a2e26, 0xc8b898, 1, 3),
    WOLF("wolf", "Пси-волк", Style.DOG, .9f, 1.15f, 45, 7, .21, .42, 0, .1, 0x7a7468, 0xd8e4e8, 1, 1),
    DEER("deer", "Олень-мутант", Style.DEER, 1.15f, 1.9f, 48, 10, .20, .45, 1, .4, 0x6a4a30, 0x55603a, 1, 3),
    SNORK("snork", "Снорк", Style.CRAWL, .9f, 1.05f, 36, 7, .20, .36, 2, .1, 0x4a4a38, 0x9a9a9a, 1, 3),
    BLOODSUCKER("bloodsucker", "Кровосос", Style.MAN, .8f, 2.1f, 85, 10, .19, .39, 3, .3, 0x4a382e, 0x8a2a24, 1, 1),
    CONTROLLER("controller", "Контролёр", Style.MAN, .8f, 1.9f, 75, 6, .16, .26, 2, .4, 0xd0b8ac, 0x8aa0a0, 1, 1),
    CHIMERA("chimera", "Химера", Style.CAT, 1.25f, 1.6f, 170, 13, .22, .46, 6, .5, 0x8a6a4a, 0xe0c8a0, 1, 1),
    PSEUDOGIANT("pseudogiant", "Псевдогигант", Style.GIANT, 2.0f, 2.7f, 280, 18, .18, .30, 10, 1, 0x5a4c40, 0x3a5a78, 1, 1);

    public final String id, title; public final Style style; public final float w, h; public double hp, dmg, walk, run, armor, kb; public final int egg1, egg2, min, max;
    Kind(String id, String title, Style style, float w, float h, double hp, double dmg, double walk, double run, double armor, double kb, int egg1, int egg2, int min, int max) { this.id = id; this.title = title; this.style = style; this.w = w; this.h = h; this.hp = hp; this.dmg = dmg; this.walk = walk; this.run = run; this.armor = armor; this.kb = kb; this.egg1 = egg1; this.egg2 = egg2; this.min = min; this.max = max; }
    public static Kind of(String id) { for (Kind k : values()) if (k.id.equals(id)) return k; return id.equals("tushkan") ? RAT : BLIND_DOG; }
    public boolean four() { return style != Style.MAN; }
}
