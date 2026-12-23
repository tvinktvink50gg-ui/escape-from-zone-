package ru.tvink.stalarms;

import net.minecraftforge.fml.loading.FMLPaths;

import java.io.Reader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

/**
 * Подбор поз на ходу (только для разработки): config/stalarms-dev.properties.
 * Без файла все значения — из кода. Ключи: force.sprint, force.phase, … — застыть в состоянии; pose.<имя>=x,y,z,rx,ry,rz — поза.
 */
final class Dev {
    private Dev() {}
    static Properties P;
    private static long check, stamp;

    static void poll() {
        long now = System.currentTimeMillis();
        if (now < check) return;
        check = now + 400;
        Path f = FMLPaths.CONFIGDIR.get().resolve("stalarms-dev.properties");
        try {
            if (!Files.exists(f)) { P = null; return; }
            long st = Files.getLastModifiedTime(f).toMillis();
            if (P != null && st == stamp) return;
            stamp = st;
            Properties p = new Properties();
            try (Reader r = Files.newBufferedReader(f)) { p.load(r); }
            P = p;
        } catch (Exception ignored) {}
    }
    static float f(String k, float def) {
        if (P == null) return def;
        String v = P.getProperty(k);
        if (v == null) return def;
        try { return Float.parseFloat(v.trim()); } catch (Exception e) { return def; }
    }
    static float[] a(String k, float[] def) {
        if (P == null) return def;
        String v = P.getProperty(k);
        if (v == null) return def;
        float[] o = def.clone();
        ArmsRender.arr(v, o);
        return o;
    }
}
