package ru.tvink.stalzone;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.Properties;

/** config/stalzone.properties */
public final class ZoneConfig {
    private ZoneConfig() {}
    public static boolean villages = true, nii = true, fields = true, replaceArtsWorldgen = true;
    public static int villageSpacing = 36, niiSpacing = 60;          // в чанках
    public static double villageChance = 0.8, niiChance = 0.75;
    public static double fieldChance = 0.045, hotspotChance = 0.03;  // на новый чанк

    static void init(File f) {
        Properties p = new Properties();
        if (f.exists()) try (Reader r = new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8)) { p.load(r); } catch (IOException e) { StalZone.LOG.warn("config", e); }
        villages = b(p, "villages", villages); nii = b(p, "nii", nii); fields = b(p, "anomalyFields", fields);
        replaceArtsWorldgen = b(p, "replaceArtsRandomAnomalies", replaceArtsWorldgen);
        villageSpacing = Math.max(12, i(p, "villageSpacingChunks", villageSpacing));
        niiSpacing = Math.max(20, i(p, "niiSpacingChunks", niiSpacing));
        villageChance = d(p, "villageChance", villageChance); niiChance = d(p, "niiChance", niiChance);
        fieldChance = d(p, "anomalyFieldChancePerChunk", fieldChance); hotspotChance = d(p, "radHotspotChancePerChunk", hotspotChance);
        try (Writer w = new OutputStreamWriter(new FileOutputStream(f), StandardCharsets.UTF_8)) {
            w.write("# Мир Зоны (stalzone)\n");
            w.write("# Заброшенные деревни и НИИ\nvillages=" + villages + "\nnii=" + nii + "\n");
            w.write("# Среднее расстояние между деревнями / НИИ в чанках и шанс, что в ячейке сетки что-то будет\n");
            w.write("villageSpacingChunks=" + villageSpacing + "\nvillageChance=" + villageChance + "\n");
            w.write("niiSpacingChunks=" + niiSpacing + "\nniiChance=" + niiChance + "\n");
            w.write("# Аномальные поля по биомам и скрытые радиационные пятна (шанс на каждый новый чанк)\n");
            w.write("anomalyFields=" + fields + "\nanomalyFieldChancePerChunk=" + fieldChance + "\nradHotspotChancePerChunk=" + hotspotChance + "\n");
            w.write("# Отключать случайную расстановку аномалий из «Артефактов Зоны» (вместо неё — поля по биомам)\n");
            w.write("replaceArtsRandomAnomalies=" + replaceArtsWorldgen + "\n");
        } catch (IOException e) { StalZone.LOG.warn("config", e); }
    }
    private static boolean b(Properties p, String k, boolean d) { String v = p.getProperty(k); return v == null ? d : Boolean.parseBoolean(v.trim()); }
    private static int i(Properties p, String k, int d) { try { return Integer.parseInt(p.getProperty(k, "" + d).trim()); } catch (Exception e) { return d; } }
    private static double d(Properties p, String k, double d) { try { return Double.parseDouble(p.getProperty(k, "" + d).trim()); } catch (Exception e) { return d; } }
}
