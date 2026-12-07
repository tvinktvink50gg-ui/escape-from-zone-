package ru.tvink.stalcrys;

import net.minecraftforge.fml.common.Mod;
import ru.tvink.stalarts.Art;
import ru.tvink.stalarts.anomaly.Anomaly;

import java.lang.reflect.Field;
import java.util.Arrays;

@Mod("stalcrys")
public class StalCrys {
    public StalCrys() {
        add(Anomaly.VORONKA, Crys.GRAVI);
        add(Anomaly.KARUSEL, Crys.PSI);
    }

    private static void add(Anomaly an, Art art) {
        if (art == null) return;
        try {
            Field f = Anomaly.class.getField("arts"); f.setAccessible(true);
            Art[] cur = (Art[]) f.get(an);
            if (Arrays.asList(cur).contains(art)) return;
            Art[] n = Arrays.copyOf(cur, cur.length + 1); n[cur.length] = art;
            f.set(an, n);
        } catch (Throwable t) { System.err.println("[stalcrys] " + t); }
    }
}
