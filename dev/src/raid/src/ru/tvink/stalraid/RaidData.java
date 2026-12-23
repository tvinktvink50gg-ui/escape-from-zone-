package ru.tvink.stalraid;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.*;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;

/** Локации, высадки, выходы и база. Хранится в основном мире: data/stalraid.dat */
public class RaidData extends SavedData {
    public static final String[] TYPES = {"open", "pay", "chance", "switch"};
    public static final String[] TYPE_NAMES = {"Всегда открыт", "Платный", "Не в каждом рейде", "С рубильником"};

    /** точка: высадка или выход */
    public static class Pt {
        public BlockPos p = BlockPos.ZERO; public float yaw; public String name = "";
        public String type = "open"; public int param = 0, r = 3; public BlockPos sw;      // только для выходов
        public String what = "any"; public int n = 1, chance = 100;                                         // только для врагов: кто, сколько, вероятность
        public CompoundTag save() {
            CompoundTag t = new CompoundTag(); t.putLong("p", p.asLong()); t.putFloat("yaw", yaw); t.putString("name", name); t.putString("type", type); t.putInt("param", param); t.putInt("r", r); t.putString("what", what); t.putInt("n", n); t.putInt("ch", chance);
            if (sw != null) t.putLong("sw", sw.asLong()); return t;
        }
        public static Pt load(CompoundTag t) {
            Pt q = new Pt(); q.p = BlockPos.of(t.getLong("p")); q.yaw = t.getFloat("yaw"); q.name = t.getString("name"); q.type = t.getString("type").isEmpty() ? "open" : t.getString("type");
            q.param = t.getInt("param"); q.r = Math.max(1, t.getInt("r")); if (t.contains("what")) { q.what = t.getString("what"); q.n = Math.max(1, t.getInt("n")); q.chance = t.getInt("ch"); } if (t.contains("sw")) q.sw = BlockPos.of(t.getLong("sw")); return q;
        }
    }

    public static class Loc {
        public String id, name = "Новая локация", desc = ""; public int diff = 1, minutes = 40, join = 10; public boolean pve = true, pvp = true, open = true;
        public int x0, z0, x1, z1; public final List<Pt> spawns = new ArrayList<>(), exits = new ArrayList<>(), foes = new ArrayList<>(); public int blow = 40, heli = 40; public boolean wander = true;
        public boolean hasArea() { return x1 > x0 && z1 > z0; }
        public boolean inside(double x, double z, int m) { return !hasArea() || x >= x0 - m && x <= x1 + 1 + m && z >= z0 - m && z <= z1 + 1 + m; }
        public String problem() {
            if (!hasArea()) return "не задана граница"; if (spawns.isEmpty()) return "нет высадок"; if (exits.isEmpty()) return "нет выходов"; return null;
        }
        public CompoundTag save(boolean full) {
            CompoundTag t = new CompoundTag(); t.putString("id", id); t.putString("name", name); t.putString("desc", desc); t.putInt("diff", diff); t.putInt("min", minutes); t.putInt("join", join);
            t.putBoolean("pve", pve); t.putBoolean("pvp", pvp); t.putBoolean("open", open); t.putIntArray("a", new int[]{x0, z0, x1, z1}); t.putInt("blow", blow); t.putInt("heli", heli); t.putBoolean("wander", wander);
            if (full) { t.put("spawns", list(spawns)); t.put("exits", list(exits)); t.put("foes", list(foes)); } return t;
        }
        public static Loc load(CompoundTag t) {
            Loc l = new Loc(); l.id = t.getString("id"); l.name = t.getString("name"); l.desc = t.getString("desc"); l.diff = t.getInt("diff"); l.minutes = t.getInt("min"); l.join = t.getInt("join");
            l.pve = t.getBoolean("pve"); l.pvp = t.getBoolean("pvp"); l.open = t.getBoolean("open"); int[] a = t.getIntArray("a"); if (a.length == 4) { l.x0 = a[0]; l.z0 = a[1]; l.x1 = a[2]; l.z1 = a[3]; }
            for (Tag q : t.getList("spawns", 10)) l.spawns.add(Pt.load((CompoundTag) q)); for (Tag q : t.getList("exits", 10)) l.exits.add(Pt.load((CompoundTag) q)); for (Tag q : t.getList("foes", 10)) l.foes.add(Pt.load((CompoundTag) q)); if (t.contains("blow")) { l.blow = t.getInt("blow"); l.heli = t.getInt("heli"); l.wander = t.getBoolean("wander"); } return l;
        }
        static ListTag list(List<Pt> l) { ListTag t = new ListTag(); for (Pt p : l) t.add(p.save()); return t; }
    }

    public final LinkedHashMap<String, Loc> locs = new LinkedHashMap<>();
    public boolean hasBase, locked; public BlockPos base = BlockPos.ZERO; public float baseYaw; public int bx0, bz0, bx1, bz1;   // база: точка появления и мирная зона

    public boolean inBase(double x, double z) { return bx1 > bx0 && bz1 > bz0 && x >= bx0 && x <= bx1 + 1 && z >= bz0 && z <= bz1 + 1; }

    public CompoundTag toNbt(boolean full) {
        CompoundTag t = new CompoundTag(); ListTag l = new ListTag(); for (Loc q : locs.values()) l.add(q.save(full)); t.put("locs", l);
        t.putBoolean("hasBase", hasBase); t.putBoolean("locked", locked); t.putLong("base", base.asLong()); t.putFloat("baseYaw", baseYaw); t.putIntArray("ba", new int[]{bx0, bz0, bx1, bz1}); return t;
    }
    public static RaidData read(CompoundTag t) {
        RaidData d = new RaidData(); for (Tag q : t.getList("locs", 10)) { Loc l = Loc.load((CompoundTag) q); d.locs.put(l.id, l); }
        d.hasBase = t.getBoolean("hasBase"); d.locked = t.getBoolean("locked"); d.base = BlockPos.of(t.getLong("base")); d.baseYaw = t.getFloat("baseYaw"); int[] a = t.getIntArray("ba"); if (a.length == 4) { d.bx0 = a[0]; d.bz0 = a[1]; d.bx1 = a[2]; d.bz1 = a[3]; } return d;
    }
    @Override public CompoundTag save(CompoundTag t) { return t.merge(toNbt(true)); }
    public static RaidData get(MinecraftServer s) { return s.overworld().getDataStorage().computeIfAbsent(RaidData::read, RaidData::new, "stalraid"); }
    public String newId() { int i = 1; while (locs.containsKey("loc" + i)) i++; return "loc" + i; }
}
