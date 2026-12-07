package ru.tvink.stalcrys;

import ru.tvink.stalarts.Art;
import ru.tvink.stalarts.ArtStats;

/** Два новых кристалла: гравитационный и пси. */
public final class Crys {
    private Crys() {}
    public static Art GRAVI, PSI;

    private static void put(float[] v, String k, float x) { try { v[ArtStats.Stat.valueOf(k).ordinal()] = x; } catch (Throwable ignored) {} }

    public static float[] stats(Art a) {
        float[] v = new float[ArtStats.N];
        if (a == GRAVI) { put(v, "FALL", 70f); put(v, "BULLET", 10f); put(v, "SPEED", 1f); put(v, "RAD", 1f); }
        else { put(v, "PSY_PROT", 60f); put(v, "NIGHT", 1f); put(v, "RAD", 1f); }
        return v;
    }
}
