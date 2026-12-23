package ru.tvink.stalface.client;

import net.minecraftforge.fml.loading.FMLPaths;
import ru.tvink.stalface.StalFace;

import java.nio.file.Files;
import java.util.Properties;

/** config/stalface.properties */
final class Conf {
    static boolean on = true, playerOpen = true; static int npcOpen = 60, count = 1;
    static String open = "loner_.*|bandit_.*|merc_[13]|skvoznyak";
    static boolean open(String s) { return s.replace("suit_", "").matches(open); }
    static {
        var f = FMLPaths.CONFIGDIR.get().resolve("stalface.properties"); Properties p = new Properties();
        try {
            if (Files.exists(f)) try (var r = Files.newBufferedReader(f)) { p.load(r); }
            on = Boolean.parseBoolean(p.getProperty("enabled", "true")); playerOpen = Boolean.parseBoolean(p.getProperty("playerMaskOff", "true")); npcOpen = Integer.parseInt(p.getProperty("npcMaskOffPercent", "60")); open = p.getProperty("suits", open);
            if (!Files.exists(f)) Files.writeString(f, "# Лица Зоны\nenabled=true\n# мой персонаж без маски (только костюмы из списка suits)\nplayerMaskOff=true\n# сколько процентов НПС ходят без маски\nnpcMaskOffPercent=60\nsuits=" + open + "\n");
        } catch (Exception e) { StalFace.LOG.warn("настройки лиц", e); }
        try { int n = 0; while (StalFace.class.getResource("/assets/stalface/heads/" + n + ".bin") != null) n++; count = Math.max(1, n); } catch (Exception ignored) {}
    }
    private Conf() {}
}
