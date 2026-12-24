package ru.tvink.stalstyle;
import net.minecraftforge.fml.loading.FMLPaths;
import java.nio.file.*;
import java.util.*;
/** config/stalstyle.properties */
public final class Cfg {
    static final Path F = FMLPaths.CONFIGDIR.get().resolve("stalstyle.properties");
    public static boolean decor = true, spans = true; public static float sat = .62F, dirt = 1F, sky = .7F, haze = .35F, tint = 1F; public static int cap = 256; public static Set<String> extra = new LinkedHashSet<>();
    public static void load() {
        Properties p = new Properties(); try (var r = Files.newBufferedReader(F)) { p.load(r); } catch (Exception e) { }
        decor = !"0".equals(p.getProperty("decor", "1").trim()); spans = !"0".equals(p.getProperty("spans", "1").trim());
        sat = f(p, "saturation", .62F); dirt = f(p, "dirt", 1); sky = f(p, "sky", .7F); haze = f(p, "haze", .35F); tint = f(p, "tint", 1); cap = (int) f(p, "max_texture", 256);
        extra.clear(); for (String s : p.getProperty("span_extra", "").split("[,; ]+")) if (s.contains(":")) extra.add(s.trim());
        Grade.SAT = sat; Grade.DIRT = dirt; Grade.CAP = Math.max(64, cap); save();
    }
    static float f(Properties p, String k, float d) { try { return Float.parseFloat(p.getProperty(k, "" + d).trim()); } catch (Exception e) { return d; } }
    public static void save() {
        try { Files.writeString(F, "# Стиль Зоны (stalstyle). После правки: F3+T в игре. Небо и дымку можно менять командой /zstyle\n"
            + "# декор модов в одном стиле (0 = исходные текстуры)\ndecor=" + (decor ? 1 : 0) + "\n# насыщенность чужих текстур 0..1\nsaturation=" + sat + "\n# грязь на декоре 0..1.5\ndirt=" + dirt
            + "\n# предел размера текстур декора (меньше = меньше видеопамяти)\nmax_texture=" + cap + "\n# большие стены без сетки блоков (0 = выключить)\nspans=" + (spans ? 1 : 0)
            + "\n# добавить свои блоки-стены: текстуры через запятую, например sbm:block/kirpich_1\nspan_extra=" + String.join(",", extra) + "\n# пятна темнее/светлее по стенам 0..1\ntint=" + tint
            + "\n# пасмурное небо 0..1 (0 = обычное голубое)\nsky=" + sky + "\n# лёгкая дымка вдали 0..1 (0 = выключить)\nhaze=" + haze + "\n"); } catch (Exception e) { }
    }
}
