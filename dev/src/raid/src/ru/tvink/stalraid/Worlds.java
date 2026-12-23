package ru.tvink.stalraid;

import java.io.IOException;
import java.nio.file.*;
import java.nio.file.attribute.FileTime;
import java.util.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.*;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.LevelResource;

/** Два рейдовых мира — копии карты основного: ПвЕ и ПвП.
 *  Регионы локаций копируются при запуске сервера, пока миры ещё не открыты: так карта после рейдов снова целая. */
public final class Worlds {
    public static final ResourceKey<Level> PVE = ResourceKey.create(Registries.DIMENSION, new ResourceLocation(StalRaid.ID, "pve")), PVP = ResourceKey.create(Registries.DIMENSION, new ResourceLocation(StalRaid.ID, "pvp"));
    static final String[] DIRS = {"region", "entities", "poi"};
    static final Set<String> READY = new HashSet<>();                      // регионы, которые уже лежат в копиях

    static boolean isRaid(Level l) { return l.dimension() == PVE || l.dimension() == PVP; }
    static ServerLevel level(MinecraftServer s, boolean pvp) { return s.getLevel(pvp ? PVP : PVE); }
    static Path root(MinecraftServer s) { return s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize(); }
    static Path list(MinecraftServer s) { return root(s).resolve("stalraid_regions.txt"); }

    static Set<String> regions(RaidData.Loc l) {
        Set<String> r = new TreeSet<>(); if (!l.hasArea()) return r;
        for (int x = (l.x0 - 160) >> 9; x <= (l.x1 + 160) >> 9; x++) for (int z = (l.z0 - 160) >> 9; z <= (l.z1 + 160) >> 9; z++) r.add("r." + x + "." + z + ".mca"); return r;
    }
    static boolean ready(RaidData.Loc l) { return READY.containsAll(regions(l)); }

    /** список нужных регионов — чтобы при следующем запуске знать, что копировать */
    static void remember(MinecraftServer s) {
        Set<String> r = new TreeSet<>(); for (RaidData.Loc l : RaidData.get(s).locs.values()) r.addAll(regions(l));
        try { Files.write(list(s), r); } catch (IOException e) { StalRaid.LOG.error("[рейды] не записал список регионов", e); }
    }

    static void sync(MinecraftServer s) {
        READY.clear(); TOUCHED.clear(); Path root = root(s); long t0 = System.currentTimeMillis(); int copied = 0; long bytes = 0;
        try {
            if (!Files.exists(list(s))) return;
            Properties rec = new Properties(); Path rp = root.resolve("stalraid_copies.properties"); if (Files.exists(rp)) try (var in = Files.newInputStream(rp)) { rec.load(in); }
            int[] c = new int[1]; for (String r : Files.readAllLines(list(s))) { bytes += copy(root, rec, r, c); READY.add(r); } copied = c[0];
            try (var out = Files.newOutputStream(rp)) { rec.store(out, null); }
            StalRaid.LOG.info("[рейды] копии карты готовы: регионов {}, обновлено файлов {} ({} МБ) за {} мс", READY.size(), copied, bytes >> 20, System.currentTimeMillis() - t0);
        } catch (IOException e) { StalRaid.LOG.error("[рейды] не смог скопировать карту", e); }
    }
    static long copy(Path root, Properties rec, String r, int[] n) throws IOException {
        long bytes = 0;
        for (String dim : new String[]{"pve", "pvp"}) for (String d : DIRS) {
            Path a = root.resolve(d).resolve(r), b = root.resolve("dimensions").resolve(StalRaid.ID).resolve(dim).resolve(d).resolve(r); String k = dim + "/" + d + "/" + r;
            if (!Files.exists(a)) { Files.deleteIfExists(b); continue; }
            if ((stamp(a) + "|" + stamp(b)).equals(rec.getProperty(k))) continue;                 // карту с прошлого раза не трогали
            Files.createDirectories(b.getParent()); Files.copy(a, b, StandardCopyOption.REPLACE_EXISTING); Files.setLastModifiedTime(b, FileTime.fromMillis(System.currentTimeMillis()));
            rec.setProperty(k, stamp(a) + "|" + stamp(b)); n[0]++; bytes += Files.size(b);
        }
        return bytes;
    }
    static final Set<String> TOUCHED = new HashSet<>();                     // регионы, которые рейдовые миры уже открывали
    static void touched(int cx, int cz) { TOUCHED.add("r." + (cx >> 5) + "." + (cz >> 5) + ".mca"); }
    /** новая локация — скопировать её карту сразу, без перезапуска (файлы ещё никто не открывал) */
    static boolean prepare(MinecraftServer s, RaidData.Loc l) {
        if (ready(l)) return true; Set<String> need = regions(l); need.removeAll(READY); for (String r : need) if (TOUCHED.contains(r)) return false;
        try { long t0 = System.currentTimeMillis(); s.overworld().save(null, true, false); Path root = root(s), rp = root.resolve("stalraid_copies.properties"); Properties rec = new Properties(); if (Files.exists(rp)) try (var in = Files.newInputStream(rp)) { rec.load(in); }
            for (String r : need) { copy(root, rec, r, new int[1]); READY.add(r); } try (var out = Files.newOutputStream(rp)) { rec.store(out, null); } remember(s); StalRaid.LOG.info("[рейды] карта для «{}» скопирована за {} мс", l.name, System.currentTimeMillis() - t0); return true;
        } catch (IOException e) { StalRaid.LOG.error("[рейды] не смог скопировать карту", e); return false; }
    }
    static String stamp(Path p) throws IOException { return Files.exists(p) ? Files.size(p) + ":" + Files.getLastModifiedTime(p).toMillis() : "-"; }
}
