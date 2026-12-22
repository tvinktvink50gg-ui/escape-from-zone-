package ru.tvink.stalnpc.ai;

import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

import java.util.Locale;

/**
 * Выучка (как дикий / рейдер / босс в Tarkov) — насколько хорошо НПС стреляет и думает; характер (Persona) — как он себя ведёт.
 * По умолчанию следует из характера: ветеран — рейдер, осторожный/фанатик/обычный — боец, новичок/трус/отморозок — дикий;
 * командир — на ступень выше. Вручную: /stalnpc rank <тип> (persistentData stal_rank).
 *
 *  react   — секунд до первого выстрела по замеченному врагу;
 *  settle  — за сколько секунд прицел «сходится» на цели (ошибка падает в e раз);
 *  err     — начальная ошибка прицела, градусов, если ствол смотрел в другую сторону (на «удержанном» угле — в разы меньше);
 *  disp    — разброс сведённого оружия, градусов;
 *  lag     — на сколько тиков прицел отстаёт от бегущей вбок цели;
 *  head / legs — доля очередей в голову / по ногам;
 *  steady  — 0..1, насколько попадание НЕ сбивает прицел;
 *  smart   — 0..1, шанс умных решений (не лезть в пристрелянный угол, ложный выход, давить на перезарядке).
 */
public enum Rank {
    //       react  settle err   disp   lag   head   legs   steady smart
    SCAV   (0.50f, 1.05f, 6.5f, 1.20f, 2.3f, 0.05f, 0.18f, 0.10f, 0.15f, "дикий"),
    FIGHTER(0.32f, 0.65f, 4.5f, 0.72f, 1.5f, 0.12f, 0.10f, 0.35f, 0.50f, "боец"),
    RAIDER (0.20f, 0.42f, 3.3f, 0.48f, 1.0f, 0.24f, 0.06f, 0.60f, 0.85f, "рейдер"),
    BOSS   (0.15f, 0.32f, 2.8f, 0.40f, 0.8f, 0.34f, 0.05f, 0.80f, 1.00f, "босс");

    public final float react, settle, err, disp, lag, head, legs, steady, smart;
    public final String title;

    Rank(float react, float settle, float err, float disp, float lag, float head, float legs, float steady, float smart, String title) {
        this.react = react; this.settle = settle; this.err = err; this.disp = disp; this.lag = lag;
        this.head = head; this.legs = legs; this.steady = steady; this.smart = smart; this.title = title;
    }

    /** «кошмар» (difficulty 3) — всё заметно быстрее и точнее */
    static float hard() { return AiConfig.difficulty >= 3 ? 0.7f : 1f; }

    public static Rank of(NpcEntity n) {
        String s = n.getPersistentData().getString("stal_rank");
        for (Rank r : values()) if (r.name().equals(s)) return r;
        Rank r = switch (Persona.of(n)) {
            case VETERAN -> RAIDER;
            case ROOKIE, COWARD, MANIAC -> SCAV;
            default -> FIGHTER;
        };
        return n.isLeader() && r != BOSS ? values()[r.ordinal() + 1] : r;
    }

    public static void set(NpcEntity n, Rank r) { n.getPersistentData().putString("stal_rank", r.name()); }

    public static Rank byTitle(String s) {
        s = s.toLowerCase(Locale.ROOT).trim();
        for (Rank r : values()) if (r.title.equals(s) || r.name().equalsIgnoreCase(s)) return r;
        return null;
    }
}
