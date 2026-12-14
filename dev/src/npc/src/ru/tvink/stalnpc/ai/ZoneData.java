package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Зоны патруля отрядов. Хранятся в мире (data/stalnpc_zones.dat), ключ — имя отряда (поле «отряд» в настройках НПС).
 * У НПС без отрядной зоны есть «дом» — место, где он впервые появился (persistentData stal_home), и поводок AiConfig.leash.
 */
public final class ZoneData extends SavedData {
    public final Map<String, Zone> squads = new LinkedHashMap<>();

    public static ZoneData get(MinecraftServer s) {
        return s.overworld().getDataStorage().computeIfAbsent(ZoneData::load, ZoneData::new, "stalnpc_zones");
    }

    static ZoneData load(CompoundTag t) {
        ZoneData d = new ZoneData();
        CompoundTag z = t.getCompound("squads");
        for (String k : z.getAllKeys()) d.squads.put(k, Zone.load(z.getCompound(k)));
        return d;
    }

    @Override public CompoundTag save(CompoundTag t) {
        CompoundTag z = new CompoundTag();
        squads.forEach((k, v) -> z.put(k, v.save()));
        t.put("squads", z);
        return t;
    }

    // ------------------------------------------------------------------------------------------------

    /** к какой территории привязан НПС: зона отряда → дом командира отряда → свой дом. null — поводка нет. */
    public static Zone forNpc(NpcEntity n) {
        if (n.level().isClientSide || n.getServer() == null) return null;
        String sq = n.getSquad() == null ? "" : n.getSquad();
        if (!sq.isEmpty()) {
            Zone z = get(n.getServer()).squads.get(sq);
            if (z != null && z.sameDim(n.level())) return z;
            if (!n.isLeader()) {                                    // зоны нет — весь отряд держится дома командира
                NpcEntity l = leaderOf(n.level(), sq, n.position(), 64);
                if (l == null) { List<NpcEntity> m = members(n.level(), sq, n.position(), 64); if (!m.isEmpty()) l = m.get(0); }
                if (l != null && l != n) return home(l);
            }
        }
        return home(n);
    }

    /** «дом» НПС: где поставили (запоминается при первом вызове) */
    public static Zone home(NpcEntity n) {
        if (AiConfig.leash <= 0) return null;
        CompoundTag pd = n.getPersistentData();
        String dim = n.level().dimension().location().toString();
        if (!pd.contains("stal_home") || !dim.equals(pd.getString("stal_home_dim"))) setHome(n, n.blockPosition());
        return new Zone(dim, BlockPos.of(pd.getLong("stal_home")), Math.round(AiConfig.leash), true);
    }

    public static void setHome(NpcEntity n, BlockPos p) {
        n.getPersistentData().putLong("stal_home", p.asLong());
        n.getPersistentData().putString("stal_home_dim", n.level().dimension().location().toString());
    }

    /** живые подвижные НПС отряда рядом с точкой, по порядку id (порядок стабилен — места в строю не скачут) */
    public static List<NpcEntity> members(Level lv, String squad, Vec3 around, double r) {
        List<NpcEntity> l = new ArrayList<>(lv.getEntitiesOfClass(NpcEntity.class, new AABB(around, around).inflate(r, 32, r),
                e -> e.isAlive() && squad.equals(e.getSquad()) && !ru.tvink.stalnpc.NpcAccess.stationary(e)));
        l.sort(Comparator.comparingInt(NpcEntity::getId));
        return l;
    }

    /** командир отряда (галочка «командир»); если такого нет — null */
    public static NpcEntity leaderOf(Level lv, String squad, Vec3 around, double r) {
        NpcEntity best = null; double bd = 1e18;
        for (NpcEntity e : lv.getEntitiesOfClass(NpcEntity.class, new AABB(around, around).inflate(r, 32, r),
                e -> e.isAlive() && e.isLeader() && squad.equals(e.getSquad()))) {
            double d = e.position().distanceToSqr(around);
            if (d < bd) { bd = d; best = e; }
        }
        return best;
    }
}
