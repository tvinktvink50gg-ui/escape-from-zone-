package ru.tvink.stalzone;

import ru.tvink.stalarts.Rad;

/** Виды заражения: совпадают с видами из «Артефактов Зоны». */
public enum Contam {
    RAD("rad", "радиация", 0xE8D21E),
    BIO("bio", "биозаражение", 0x55D02A),
    THERMO("thermo", "термозаражение", 0xFF7A1E),
    PSY("psy", "пси-излучение", 0xB84CFF);

    public final String id, title;
    public final int color;

    Contam(String id, String title, int color) { this.id = id; this.title = title; this.color = color; }

    public Rad.Kind kind() {
        return switch (this) { case RAD -> Rad.Kind.RAD; case BIO -> Rad.Kind.BIO; case THERMO -> Rad.Kind.THERMO; case PSY -> Rad.Kind.PSY; };
    }

    /** Доза в секунду в самом очаге для уровня 1..3. */
    public static final float[] DOSE = {0f, 0.6f, 1.5f, 3.2f};
    /** Радиус действия очага (блоков) для уровня 1..3. */
    public static final int[] RADIUS = {0, 4, 6, 8};
}
