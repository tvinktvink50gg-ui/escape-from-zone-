package ru.tvink.stalzone;

import it.unimi.dsi.fastutil.longs.Long2ObjectOpenHashMap;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.level.ChunkEvent;
import net.minecraftforge.event.server.ServerAboutToStartEvent;
import net.minecraftforge.event.server.ServerStoppedEvent;
import net.minecraftforge.server.ServerLifecycleHooks;
import ru.tvink.stalarts.anomaly.AnomalyConfig;

import java.util.*;
import java.util.concurrent.ConcurrentLinkedQueue;

/** Генерация Зоны: размещение деревень и НИИ по сетке, аномальные поля по биомам. */
public final class ZoneGen {
    private ZoneGen() {}

    public static final int VILLAGE = 0, NII = 1;
    static final int[] RADIUS = {52, 36};

    public record Site(int type, int rx, int rz, int x, int z) {
        long id() { return ((long) type << 60) | (((long) rx & 0x3FFFFFFFL) << 30) | ((long) rz & 0x3FFFFFFFL); }
        int radius() { return RADIUS[type]; }
    }

    record Ev(ServerLevel level, ChunkPos pos, boolean fresh) {}
    private static final ConcurrentLinkedQueue<Ev> EVENTS = new ConcurrentLinkedQueue<>();
    private static final Deque<Runnable> JOBS = new ArrayDeque<>();
    private static final Long2ObjectOpenHashMap<Site> PENDING = new Long2ObjectOpenHashMap<>();

    // ---------------------------------------------------------------- сетка мест
    static int spacing(int type) { return type == VILLAGE ? ZoneConfig.villageSpacing : ZoneConfig.niiSpacing; }

    public static Site candidate(long seed, int type, int rx, int rz) {
        if (type == VILLAGE && !ZoneConfig.villages || type == NII && !ZoneConfig.nii) return null;
        RandomSource r = RandomSource.create(seed ^ (rx * 341873128712L + rz * 132897987541L) ^ ((type + 1) * 0x5DEECE66DL));
        double ch = type == VILLAGE ? ZoneConfig.villageChance : ZoneConfig.niiChance;
        if (r.nextDouble() >= ch) return null;
        int s = spacing(type), margin = RADIUS[type] / 16 + 2;
        int cx = rx * s + margin + r.nextInt(Math.max(1, s - 2 * margin));
        int cz = rz * s + margin + r.nextInt(Math.max(1, s - 2 * margin));
        Site site = new Site(type, rx, rz, cx * 16 + 8, cz * 16 + 8);
        if (type == NII) {   // НИИ не ставим вплотную к деревне
            int vs = spacing(VILLAGE);
            int vx = Math.floorDiv(cx, vs), vz = Math.floorDiv(cz, vs);
            for (int dx = -1; dx <= 1; dx++) for (int dz = -1; dz <= 1; dz++) {
                Site v = candidate(seed, VILLAGE, vx + dx, vz + dz);
                if (v != null && Math.hypot(v.x - site.x, v.z - site.z) < 200) return null;
            }
        }
        return site;
    }

    public static List<Site> near(long seed, int type, int bx, int bz, int regions) {
        int s = spacing(type);
        int rx = Math.floorDiv(bx >> 4, s), rz = Math.floorDiv(bz >> 4, s);
        List<Site> out = new ArrayList<>();
        for (int dx = -regions; dx <= regions; dx++) for (int dz = -regions; dz <= regions; dz++) {
            Site c = candidate(seed, type, rx + dx, rz + dz);
            if (c != null) out.add(c);
        }
        out.sort(Comparator.comparingDouble(c -> Math.hypot(c.x - bx, c.z - bz)));
        return out;
    }

    // ---------------------------------------------------------------- события
    static void aboutToStart(ServerAboutToStartEvent e) {
        if (ZoneConfig.replaceArtsWorldgen) {
            AnomalyConfig.worldgen = false;
            StalZone.LOG.info("Случайная расстановка аномалий «Артефактов Зоны» заменена полями по биомам");
        }
    }

    static void stopped(ServerStoppedEvent e) { EVENTS.clear(); JOBS.clear(); PENDING.clear(); }

    static void chunkLoad(ChunkEvent.Load e) {
        if (e.getLevel() instanceof ServerLevel sl && sl.dimension() == Level.OVERWORLD)
            EVENTS.add(new Ev(sl, e.getChunk().getPos(), e.isNewChunk()));
    }

    static void serverTick(TickEvent.ServerTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return;
        MinecraftServer srv = ServerLifecycleHooks.getCurrentServer();
        if (srv == null) return;
        Ev ev;
        int n = 0;
        while (n++ < 400 && (ev = EVENTS.poll()) != null) onChunk(ev);
        for (int i = 0; i < 12 && !JOBS.isEmpty(); i++) {
            try { JOBS.poll().run(); } catch (Exception ex) { StalZone.LOG.warn("Мир Зоны: ошибка генерации", ex); }
        }
        if (!PENDING.isEmpty() && srv.getTickCount() % 10 == 0) {
            ServerLevel ow = srv.overworld();
            Iterator<Site> it = PENDING.values().iterator();
            while (it.hasNext()) {
                Site s = it.next();
                if (!loaded(ow, s)) continue;
                it.remove();
                Data d = Data.get(ow);
                if (d.placed.contains(s.id())) continue;
                d.placed.add(s.id()); d.setDirty();
                build(ow, s, true);
                break;   // не больше одной постройки за раз
            }
        }
    }

    static void onChunk(Ev ev) {
        ServerLevel sl = ev.level();
        ChunkPos cp = ev.pos();
        if (ev.fresh() && ZoneConfig.fields) Fields.plan(sl, cp, JOBS);
        Data d = null;
        for (int type = 0; type < 2; type++) {
            int s = spacing(type);
            int rx = Math.floorDiv(cp.x, s), rz = Math.floorDiv(cp.z, s);
            for (int dx = -1; dx <= 1; dx++) for (int dz = -1; dz <= 1; dz++) {
                Site c = candidate(sl.getSeed(), type, rx + dx, rz + dz);
                if (c == null) continue;
                int R = c.radius() + 16;
                if (Math.abs(cp.getMiddleBlockX() - c.x) > R || Math.abs(cp.getMiddleBlockZ() - c.z) > R) continue;
                if (d == null) d = Data.get(sl);
                long id = c.id();
                if (d.placed.contains(id)) continue;
                if (ev.fresh() && d.eligible.add(id)) d.setDirty();
                if (d.eligible.contains(id)) PENDING.put(id, c);
            }
        }
    }

    static boolean loaded(ServerLevel l, Site s) {
        int R = s.radius();
        for (int x = (s.x - R) >> 4; x <= (s.x + R) >> 4; x++)
            for (int z = (s.z - R) >> 4; z <= (s.z + R) >> 4; z++)
                if (!l.hasChunk(x, z)) return false;
        return true;
    }

    /** Строит место. Возвращает false, если местность не подошла. */
    public static boolean build(ServerLevel l, Site s, boolean checkTerrain) {
        RandomSource r = RandomSource.create(l.getSeed() ^ s.id() * 0x9E3779B97F4A7C15L);
        boolean ok;
        try {
            ok = s.type() == VILLAGE ? Village.build(l, s.x(), s.z(), r, checkTerrain) : Nii.build(l, s.x(), s.z(), r, checkTerrain);
        } catch (Exception ex) {
            StalZone.LOG.error("Мир Зоны: не удалось построить " + s, ex);
            return false;
        }
        StalZone.LOG.info("Мир Зоны: {} {} в {} {}", s.type() == VILLAGE ? "деревня" : "НИИ", ok ? "построена" : "пропущена (местность)", s.x(), s.z());
        return ok;
    }

    // ---------------------------------------------------------------- сохранение
    public static final class Data extends SavedData {
        final Set<Long> placed = new HashSet<>(), eligible = new HashSet<>();

        static Data get(ServerLevel l) {
            return l.getDataStorage().computeIfAbsent(Data::load, Data::new, "stalzone_sites");
        }

        static Data load(CompoundTag t) {
            Data d = new Data();
            for (long v : t.getLongArray("placed")) d.placed.add(v);
            for (long v : t.getLongArray("eligible")) d.eligible.add(v);
            return d;
        }

        @Override
        public CompoundTag save(CompoundTag t) {
            t.putLongArray("placed", placed.stream().mapToLong(Long::longValue).toArray());
            t.putLongArray("eligible", eligible.stream().mapToLong(Long::longValue).toArray());
            return t;
        }

        public boolean isPlaced(Site s) { return placed.contains(s.id()); }
    }
}
