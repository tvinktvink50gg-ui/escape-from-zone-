package ru.tvink.stalarts;

import java.util.LinkedHashSet;
import java.util.Map;

/** Оставляем в спавне только артефакты с 3D-моделью: остальные заменяются близкими по смыслу. */
public final class Only3D {
    public static final Map<String, String> REPL = Map.ofEntries(
            Map.entry("MEDUSA", "GRAVI"), Map.entry("NIGHT_STAR", "GRAVI"), Map.entry("GOLDEN_FISH", "GRAVI"), Map.entry("WRENCHED", "GRAVI"),
            Map.entry("MOMS_BEADS", "GRAVI"), Map.entry("SPRING", "BATTERY"), Map.entry("COMPASS", "EYE"), Map.entry("STONE_FLOWER", "DROPLETS"),
            Map.entry("FILM", "CRYSTAL"), Map.entry("MOONLIGHT", "FLASH"), Map.entry("SHELL", "SPARKLER"), Map.entry("FIREFLY", "HEART_OASIS"),
            Map.entry("SLUG", "SLIME"), Map.entry("BUBBLE", "STONE_BLOOD"), Map.entry("THORN", "CRYSTAL_THORN"), Map.entry("URCHIN", "CRYSTAL_THORN"),
            Map.entry("KOLOBOK", "HEART_OASIS"), Map.entry("MEAT_CHUNK", "STONE_BLOOD"), Map.entry("SOUL", "HEART_OASIS"));
    private Only3D() {}
    public static Art[] fix(Art[] in) {
        if (in == null) return null;
        LinkedHashSet<Art> out = new LinkedHashSet<>();
        for (Art a : in) out.add(REPL.containsKey(a.name()) ? Art.valueOf(REPL.get(a.name())) : a);
        return out.toArray(new Art[0]);
    }
}
