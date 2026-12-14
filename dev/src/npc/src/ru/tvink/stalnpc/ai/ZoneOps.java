package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

/** Правка зон патруля — общая для меню (ZoneNet) и команд (/stalnpc zone). Каждая операция возвращает текст для игрока. */
public final class ZoneOps {
    private ZoneOps() {}

    static String dim(ServerLevel lv) { return lv.dimension().location().toString(); }

    public static String create(ServerLevel lv, String squad, BlockPos at, int r) {
        ZoneData d = ZoneData.get(lv.getServer());
        Zone old = d.squads.get(squad);
        Zone z = new Zone(dim(lv), at, r, false);
        if (old != null && old.dim.equals(z.dim)) z.points.addAll(old.points);
        d.squads.put(squad, z); d.setDirty();
        return "§aЗона отряда «" + squad + "»: центр " + at.toShortString() + ", радиус " + r;
    }

    public static String center(ServerLevel lv, String squad, BlockPos at) {
        ZoneData d = ZoneData.get(lv.getServer());
        Zone z = d.squads.get(squad);
        if (z == null || !z.dim.equals(dim(lv))) return create(lv, squad, at, 24);
        z.center = at; d.setDirty();
        return "§aЦентр зоны «" + squad + "» перенесён: " + at.toShortString();
    }

    public static String radius(ServerLevel lv, String squad, int r) {
        ZoneData d = ZoneData.get(lv.getServer());
        Zone z = d.squads.get(squad);
        if (z == null) return "§cУ отряда «" + squad + "» нет зоны";
        z.radius = Math.max(4, Math.min(256, r)); d.setDirty();
        return "§aРадиус зоны «" + squad + "» = " + z.radius;
    }

    public static String point(ServerLevel lv, String squad, BlockPos p) {
        ZoneData d = ZoneData.get(lv.getServer());
        Zone z = d.squads.get(squad);
        if (z == null || !z.dim.equals(dim(lv))) { z = new Zone(dim(lv), p, 16, false); d.squads.put(squad, z); }
        z.points.add(p);
        String grow = "";
        if (z.points.size() > 1) {
            double need = 0;
            for (BlockPos q : z.points) need = Math.max(need, z.distXZ(q));
            if (need + 6 > z.radius) {                                 // точка за границей — центр в середину маршрута, радиус побольше
                long x = 0, y = 0, zz = 0;
                for (BlockPos q : z.points) { x += q.getX(); y += q.getY(); zz += q.getZ(); }
                int n = z.points.size();
                z.center = new BlockPos((int) (x / n), (int) (y / n), (int) (zz / n));
                need = 0;
                for (BlockPos q : z.points) need = Math.max(need, z.distXZ(q));
                z.radius = Math.max(z.radius, (int) Math.ceil(need + 6));
                grow = ", зона расширена до радиуса " + z.radius;
            }
        }
        d.setDirty();
        return "§aТочка маршрута №" + z.points.size() + " отряда «" + squad + "»: " + p.toShortString() + grow;
    }

    public static String delPoint(ServerLevel lv, String squad, int idx) {
        ZoneData d = ZoneData.get(lv.getServer());
        Zone z = d.squads.get(squad);
        if (z == null || z.points.isEmpty()) return "§cТочек маршрута у «" + squad + "» нет";
        if (idx < 0 || idx >= z.points.size()) idx = z.points.size() - 1;
        z.points.remove(idx); d.setDirty();
        return "§eТочка №" + (idx + 1) + " убрана, осталось " + z.points.size();
    }

    public static String camp(ServerLevel lv, String squad, BlockPos at, boolean remove) {
        ZoneData d = ZoneData.get(lv.getServer());
        Zone z = d.squads.get(squad);
        if (z == null || !z.dim.equals(dim(lv))) return "§cСначала создайте зону отряда «" + squad + "»";
        if (remove) { z.camp = null; d.setDirty(); return "§eНочлег отряда «" + squad + "» убран — ночью патрулируют как днём"; }
        z.camp = at; d.setDirty();
        String fire = "";
        for (BlockPos p : BlockPos.betweenClosed(at.offset(-6, -2, -6), at.offset(6, 2, 6)))
            if (lv.getBlockState(p).getBlock() instanceof net.minecraft.world.level.block.CampfireBlock) { fire = " (рядом костёр — сядут вокруг него)"; break; }
        return "§aНочлег отряда «" + squad + "»: " + at.toShortString() + fire;
    }

    public static String clear(ServerLevel lv, String squad) {
        ZoneData d = ZoneData.get(lv.getServer());
        if (d.squads.remove(squad) == null) return "§cУ отряда «" + squad + "» нет зоны";
        d.setDirty();
        return "§eЗона отряда «" + squad + "» удалена — отряд держится у дома командира (радиус " + Math.round(AiConfig.leash) + ")";
    }

    public static String home(ServerLevel lv, Vec3 at, int r) {
        int n = 0;
        for (NpcEntity e : lv.getEntitiesOfClass(NpcEntity.class, new AABB(BlockPos.containing(at)).inflate(r))) { ZoneData.setHome(e, e.blockPosition()); n++; }
        return "§aДом (центр поводка, радиус " + Math.round(AiConfig.leash) + ") запомнен на текущем месте у " + n + " НПС";
    }

    /** настройки поводка и патруля (их видно в меню зон) */
    public static final String[] CFG = { "leash", "leashChase", "engage", "patrolPause", "patrolSpeed", "memory", "detect", "reaction" };

    public static float cfgGet(String k) {
        AiConfig.ensure();
        return switch (k) {
            case "leash" -> AiConfig.leash; case "leashChase" -> AiConfig.leashChase; case "engage" -> AiConfig.engage;
            case "patrolPause" -> AiConfig.patrolPause; case "patrolSpeed" -> AiConfig.patrolSpeed;
            case "memory" -> AiConfig.memory; case "detect" -> AiConfig.detect; case "reaction" -> AiConfig.reaction; default -> 0;
        };
    }

    public static void cfgSet(String k, float v) {
        AiConfig.ensure();
        switch (k) {
            case "leash" -> AiConfig.leash = clamp(v, 0, 256);
            case "leashChase" -> AiConfig.leashChase = clamp(v, 0, 64);
            case "engage" -> AiConfig.engage = clamp(v, 4, 96);
            case "patrolPause" -> AiConfig.patrolPause = clamp(v, 0, 60);
            case "patrolSpeed" -> AiConfig.patrolSpeed = clamp(v, 0.3f, 1.5f);
            case "memory" -> AiConfig.memory = clamp(v, 5, 600);
            case "detect" -> AiConfig.detect = clamp(v, 10, 500);
            case "reaction" -> AiConfig.reaction = clamp(v, 0, 3);
            default -> { return; }
        }
        AiConfig.save();
    }

    private static float clamp(float v, float lo, float hi) { return Math.max(lo, Math.min(hi, v)); }
}
