package ru.tvink.stalgraf;

import net.minecraftforge.fml.loading.FMLPaths;

import java.nio.file.*;
import java.util.*;

/** config/stalgraf.properties */
public final class Cfg {
    static final Path F = FMLPaths.CONFIGDIR.get().resolve("stalgraf.properties");
    static final String[] KEYS = {"ground", "reflect", "air", "haze", "clouds", "particles", "relief", "gloom", "bright", "color"};
    private static final String[] NOTE = {"земля: плавные переходы травы, грунта и камня (0 — прежние текстуры)", "отражения: вода, лужи, мокрый асфальт, стекло (0 — выключить)", "воздух: небо, дымка, цвет неба по солнцу (0 — как в игре)", "густота дымки 0..2", "облака 0 или 1", "пыль, листья и туман у земли: доля от обычного числа 0..2", "рельеф стен и вещей 0..1", "пасмурность в ясную погоду 0..1", "яркость мира 0.5..2", "цвет: 0 — как раньше (болотный), 1 — свежая зелень и чистые тона, 2 — сочно"};
    private static final float[] V = {1, 1, 1, 1, 1, 1, 1, .42f, 1.16f, 1}; public static volatile boolean off; private static final Map<String, Integer> IX = new HashMap<>(); static { for (int i = 0; i < KEYS.length; i++) IX.put(KEYS[i], i); }
    public static float ground() { return off ? 0 : V[0]; } public static float reflect() { return off ? 0 : V[1]; } public static float air() { return off ? 0 : V[2]; } public static float haze() { return V[3]; } public static float clouds() { return V[4]; } public static float particles() { return off ? 0 : V[5]; } public static float relief() { return off ? 0 : V[6]; } public static float gloom() { return V[7]; } public static float bright() { return off ? 1 : V[8]; } public static float color() { return off ? 0 : V[9]; }
    static void set(String k, float v) { V[IX.get(k)] = v; }
    static void load() {
        Properties p = new Properties(); try (var r = Files.newBufferedReader(F)) { p.load(r); } catch (Exception e) { }
        for (int i = 0; i < KEYS.length; i++) try { String s = p.getProperty(KEYS[i]); if (s != null) V[i] = Float.parseFloat(s.trim()); } catch (Exception e) { } if (p.getProperty("bright") == null) V[7] = .42f; if (Boolean.getBoolean("zone.lowpc") && p.isEmpty()) { V[5] = .4f; V[6] = 0; } save();
    }
    static String text() { StringBuilder b = new StringBuilder("/graf"); for (int i = 0; i < KEYS.length; i++) b.append("  ").append(KEYS[i]).append('=').append(V[i]); return b.toString(); }
    static void save() { StringBuilder b = new StringBuilder("# Картинка Зоны (stalgraf). В игре: /graf <ключ> <число>, /graf off и /graf on — сравнить\n"); for (int i = 0; i < KEYS.length; i++) b.append("# ").append(NOTE[i]).append('\n').append(KEYS[i]).append('=').append(V[i]).append('\n'); try { Files.writeString(F, b); } catch (Exception e) { } }
}
