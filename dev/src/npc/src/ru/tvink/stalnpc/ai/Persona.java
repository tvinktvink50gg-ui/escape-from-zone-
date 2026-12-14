package ru.tvink.stalnpc.ai;

import net.minecraft.util.RandomSource;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcAccess;
import ru.tvink.stalnpc.NpcEntity;

import java.util.Locale;

/**
 * Характер НПС — выпадает один раз при первом появлении (persistentData stal_persona) по весам стиля его фракции.
 * Задаёт поправки к общим настройкам (AiConfig), поэтому два одинаковых боя проходят по-разному:
 *  reaction / spread — множители реакции и разброса; retreat — множитель порога отступления по здоровью;
 *  aggr — базовая злость (−1..1, к ней «остывает» Blackboard.aggression); grenade — охота кидать гранаты;
 *  cover — тяга к укрытиям; assault — с какой дистанции готов идти на штурм (× 24 блока);
 *  surrender — склонность сдаваться; panic — шанс запаниковать при низкой морали; ambush — любит засады.
 * Сменить вручную: /stalnpc persona <тип> (на НПС, на которого смотришь).
 */
public enum Persona {
    //            реакц. разброс отступ. злость гранаты укрыт. штурм сдача паника засада  название
    VETERAN (0.60f, 0.70f, 0.8f,  0.10f, 1.0f, 1.0f, 1.0f, 0.3f, 0.00f, true,  "ветеран"),
    ROOKIE  (1.50f, 1.40f, 1.3f, -0.10f, 0.6f, 1.1f, 0.8f, 1.2f, 0.25f, false, "новичок"),
    COWARD  (1.20f, 1.25f, 2.0f, -0.50f, 0.5f, 1.4f, 0.4f, 1.8f, 0.60f, false, "трус"),
    MANIAC  (0.80f, 1.15f, 0.4f,  0.70f, 1.8f, 0.5f, 1.6f, 0.0f, 0.00f, false, "отморозок"),
    CAREFUL (1.00f, 0.85f, 1.2f, -0.30f, 1.2f, 1.3f, 0.6f, 0.8f, 0.10f, true,  "осторожный"),
    FANATIC (0.75f, 0.95f, 0.0f,  0.50f, 1.3f, 0.8f, 1.4f, 0.0f, 0.00f, false, "фанатик"),
    NEUTRAL (1.00f, 1.00f, 1.0f,  0.00f, 1.0f, 1.0f, 1.0f, 1.0f, 0.00f, false, "обычный"); // без характера (personas=false)

    public final float reaction, spread, retreat, aggr, grenade, cover, assault, surrender, panic;
    public final boolean ambush;
    public final String title;

    Persona(float reaction, float spread, float retreat, float aggr, float grenade, float cover, float assault,
            float surrender, float panic, boolean ambush, String title) {
        this.reaction = reaction; this.spread = spread; this.retreat = retreat; this.aggr = aggr; this.grenade = grenade;
        this.cover = cover; this.assault = assault; this.surrender = surrender; this.panic = panic; this.ambush = ambush; this.title = title;
    }

    /** характер НПС (выключены характеры — у всех NEUTRAL, все поправки ×1) */
    public static Persona of(NpcEntity n) {
        if (!AiConfig.personas) return NEUTRAL;
        var pd = n.getPersistentData();
        String s = pd.getString("stal_persona");
        for (Persona p : values()) if (p.name().equals(s)) return p;
        Persona p = roll(NpcAccess.faction(n), n.getRandom());
        pd.putString("stal_persona", p.name());
        return p;
    }

    public static void set(NpcEntity n, Persona p) { n.getPersistentData().putString("stal_persona", p.name()); }

    public static Persona byTitle(String s) {
        s = s.toLowerCase(Locale.ROOT).trim();
        for (Persona p : values()) if (p.title.equals(s) || p.name().equalsIgnoreCase(s)) return p;
        return null;
    }

    /** веса характеров по стилю фракции (название фракции из настроек НПС, по куску слова) */
    static Persona roll(String faction, RandomSource r) {
        String f = faction == null ? "" : faction.toLowerCase(Locale.ROOT);
        int[] w; // VETERAN ROOKIE COWARD MANIAC CAREFUL FANATIC
        if (has(f, "монолит", "monolith")) w = new int[] { 20, 0, 0, 0, 0, 80 };
        else if (has(f, "воен", "армия", "солдат", "mil", "army", "долг", "duty", "спецназ", "спн"))
            w = new int[] { 30, 20, 5, 0, 45, 0 };                  // дисциплина: осторожные и опытные
        else if (has(f, "бандит", "гоп", "урк", "банд", "bandit", "ренегат"))
            w = new int[] { 10, 25, 30, 35, 0, 0 };                 // толпой и с криком, но легко бегут
        else if (has(f, "наём", "наем", "merc", "чвк"))
            w = new int[] { 55, 0, 0, 15, 30, 0 };
        else if (has(f, "свобод", "freedom", "анарх"))
            w = new int[] { 20, 30, 10, 25, 15, 0 };
        else if (has(f, "учён", "учен", "эколог", "scien"))
            w = new int[] { 5, 40, 45, 0, 10, 0 };
        else w = new int[] { 15, 30, 15, 15, 25, 0 };              // одиночки и прочие — всех понемногу
        int sum = 0; for (int x : w) sum += x;
        int k = r.nextInt(Math.max(1, sum));
        for (int i = 0; i < w.length; i++) { k -= w[i]; if (k < 0) return values()[i]; }
        return VETERAN;
    }

    private static boolean has(String s, String... keys) { for (String k : keys) if (s.contains(k)) return true; return false; }
}
