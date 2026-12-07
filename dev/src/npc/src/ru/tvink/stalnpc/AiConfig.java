package ru.tvink.stalnpc;

import net.minecraftforge.fml.loading.FMLPaths;

import java.io.Reader;
import java.io.Writer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

/** Настройки боевого ИИ НПС. Хранятся в config/stalnpc-ai.properties, меняются из меню мода. */
public final class AiConfig {
    private AiConfig() {}

    public static float accuracy = 55;      // меткость, %
    public static float reaction = 0.6f;    // реакция, сек
    public static float range = 40;         // дальность боя, блоков
    public static boolean cover = true;     // искать укрытия
    public static boolean crouch = true;    // приседать
    public static float reposition = 7;     // смена позиции, сек
    public static float hideTime = 1.6f;    // сидеть в укрытии, сек
    public static float burst = 5;          // выстрелов в очереди
    public static float burstPause = 0.8f;  // пауза между очередями, сек
    public static boolean suppression = true; // ранение сбивает прицел и загоняет в укрытие
    public static float lead = 60;          // упреждение, %
    public static boolean coverAllies = true; // прикрывать союзников огнём
    public static float retreatHp = 25;     // отступать при здоровье ниже, %
    // --- оценка обстановки ---
    public static boolean assault = true;   // штурм при численном перевесе
    public static float squadRadius = 24;   // радиус оценки отряда, блоков
    public static float pushMin = 3;        // минимум НПС в отряде для штурма
    public static float pursuit = 40;       // радиус преследования при штурме, блоков
    public static float cautiousDist = 18;  // дистанция в осторожном бою, блоков
    public static boolean doors = true;     // открывать двери

    private static boolean loaded;

    static Path file() { return FMLPaths.CONFIGDIR.get().resolve("stalnpc-ai.properties"); }

    public static void ensure() { if (!loaded) load(); }

    public static void load() {
        loaded = true;
        Properties p = new Properties();
        try (Reader r = Files.newBufferedReader(file())) { p.load(r); } catch (Exception ignored) { save(); return; }
        accuracy = f(p, "accuracy", accuracy, 5, 100);
        reaction = f(p, "reaction", reaction, 0, 3);
        range = f(p, "range", range, 8, 96);
        cover = b(p, "cover", cover);
        crouch = b(p, "crouch", crouch);
        reposition = f(p, "reposition", reposition, 2, 30);
        hideTime = f(p, "hideTime", hideTime, 0.3f, 6);
        burst = f(p, "burst", burst, 1, 30);
        burstPause = f(p, "burstPause", burstPause, 0.1f, 4);
        suppression = b(p, "suppression", suppression);
        lead = f(p, "lead", lead, 0, 100);
        coverAllies = b(p, "coverAllies", coverAllies);
        retreatHp = f(p, "retreatHp", retreatHp, 0, 90);
        assault = b(p, "assault", assault);
        squadRadius = f(p, "squadRadius", squadRadius, 8, 64);
        pushMin = f(p, "pushMin", pushMin, 2, 10);
        pursuit = f(p, "pursuit", pursuit, 10, 96);
        cautiousDist = f(p, "cautiousDist", cautiousDist, 6, 48);
        doors = b(p, "doors", doors);
    }

    public static void save() {
        Properties p = new Properties();
        p.setProperty("accuracy", "" + accuracy); p.setProperty("reaction", "" + reaction); p.setProperty("range", "" + range);
        p.setProperty("cover", "" + cover); p.setProperty("crouch", "" + crouch); p.setProperty("reposition", "" + reposition);
        p.setProperty("hideTime", "" + hideTime); p.setProperty("burst", "" + burst); p.setProperty("burstPause", "" + burstPause);
        p.setProperty("suppression", "" + suppression); p.setProperty("lead", "" + lead); p.setProperty("coverAllies", "" + coverAllies);
        p.setProperty("retreatHp", "" + retreatHp);
        p.setProperty("assault", "" + assault); p.setProperty("squadRadius", "" + squadRadius); p.setProperty("pushMin", "" + pushMin);
        p.setProperty("pursuit", "" + pursuit); p.setProperty("cautiousDist", "" + cautiousDist); p.setProperty("doors", "" + doors);
        try (Writer w = Files.newBufferedWriter(file())) { p.store(w, "StalNPC: настройки боевого ИИ (меняются в меню мода)"); } catch (Exception ignored) {}
    }

    private static float f(Properties p, String k, float d, float lo, float hi) {
        try { return Math.max(lo, Math.min(hi, Float.parseFloat(p.getProperty(k)))); } catch (Exception e) { return d; }
    }
    private static boolean b(Properties p, String k, boolean d) {
        String v = p.getProperty(k); return v == null ? d : Boolean.parseBoolean(v);
    }
}
