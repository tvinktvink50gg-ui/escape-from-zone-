package ru.tvink.stalface.client;

import net.minecraftforge.fml.loading.FMLPaths;
import ru.tvink.stalface.StalFace;

import java.nio.file.Files;
import java.util.Properties;

/** config/stalface.properties */
final class Conf {
    /** cube — скруглённая рисованная голова (toon.py) */
    static boolean cube = true;
    static boolean self = true, body = true, on = true, playerOpen = true; static float size = 1.03f, round = 1; static int npcOpen = 60, count = 1;
    static String open = "loner_.*|bandit_.*|merc_[13]|skvoznyak";
    static boolean open(String s) { return s.replace("suit_", "").matches(open); }
    static {
        var f = FMLPaths.CONFIGDIR.get().resolve("stalface.properties"); Properties p = new Properties();
        try {
            if (Files.exists(f)) try (var r = Files.newBufferedReader(f)) { p.load(r); }
            if (Files.exists(f) && !p.containsKey("version")) {                  // прежний файл: подробное тело (как на значках костюмов) и рисованная голова, остальное — как было
                p.setProperty("body", "true"); p.setProperty("head", "cube"); Files.writeString(f, Files.readString(f).replaceAll("(?m)^body=.*\\R?", "").replaceAll("(?m)^head=.*\\R?", "").stripTrailing() + "\n# голова: cube — скруглённая рисованная голова, human — обычная\nhead=cube\n# true — подробное тело, как на значках костюмов, false — коробочное\nbody=true\nversion=9\n");
            }
            on = Boolean.parseBoolean(p.getProperty("enabled", "true")); cube = !"human".equals(p.getProperty("head", "cube").trim()); body = Boolean.parseBoolean(p.getProperty("body", "true")); self = Boolean.parseBoolean(p.getProperty("firstPersonBody", "true")); Gpu.off |= !Boolean.parseBoolean(p.getProperty("gpu", "true")); Gpu.power = Float.parseFloat(p.getProperty("skinDetail", "1")); size = Math.max(.8f, Math.min(1.4f, Float.parseFloat(p.getProperty("size", "1.03")))); round = Math.max(0, Math.min(1.3f, Float.parseFloat(p.getProperty("bodyRound", "1")))); playerOpen = Boolean.parseBoolean(p.getProperty("playerMaskOff", "true")); npcOpen = Integer.parseInt(p.getProperty("npcMaskOffPercent", "60")); open = p.getProperty("suits", open);
            if (!Files.exists(f)) Files.writeString(f, "# Лица Зоны\nenabled=true\n# голова: cube — скруглённая рисованная голова, human — обычная\nhead=cube\n# человек в одежде вместо прежнего коробочного тела\nbody=true\nversion=9\n# своё тело, если посмотреть вниз от первого лица\nfirstPersonBody=true\n# людей и броню рисует видеокарта (false — процессор)\ngpu=true\n# сила мелкого рельефа кожи и ткани, 0 — выключен\nskinDetail=1\n# рост: 1.03 — чуть выше обычного (около 2 блоков), 1.3 — около 2,5 (двери станут малы, верх головы пули не заденут)\nsize=1.03\n# насколько скруглены торс, руки и ноги: 0 — как в файлах костюмов\nbodyRound=1\n# мой персонаж без маски (только костюмы из списка suits)\nplayerMaskOff=true\n# сколько процентов НПС ходят без маски\nnpcMaskOffPercent=60\nsuits=" + open + "\n");
        } catch (Exception e) { StalFace.LOG.warn("настройки лиц", e); }
        try { int n = 0; while (StalFace.class.getResource("/assets/stalface/heads/" + n + ".bin") != null) n++; count = Math.max(1, n); } catch (Exception ignored) {}
    }
    private Conf() {}
}
