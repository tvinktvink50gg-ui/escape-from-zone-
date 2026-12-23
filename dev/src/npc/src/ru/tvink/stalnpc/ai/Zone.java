package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.util.Mth;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;

import java.util.ArrayList;
import java.util.List;

/**
 * Территория, к которой привязан НПС или отряд: круг (центр + радиус) и, по желанию, маршрут патруля (точки по порядку).
 *  • в мирное время НПС ходят только внутри radius;
 *  • в бою могут выйти за край не дальше чем на AiConfig.leashChase (limit());
 *  • цели дальше limit() + AiConfig.engage не берут и бросают — бегать за ними не будут.
 */
public final class Zone {
    public final String dim;
    public BlockPos center;
    public int radius;
    public final List<BlockPos> points = new ArrayList<>();
    /** точка ночлега (костёр): ночью отряд собирается вокруг неё; null — ночуют, где патрулируют */
    public BlockPos camp;
    /** true — это не отрядная зона, а «дом» одиночки (место, где его поставили) */
    public final boolean home;

    public Zone(String dim, BlockPos center, int radius, boolean home) { this.dim = dim; this.center = center; this.radius = radius; this.home = home; }

    /** граница, дальше которой нельзя отходить в бою */
    public double limit() { return radius + AiConfig.leashChase; }

    public double distXZ(Vec3 p) { double dx = p.x - (center.getX() + 0.5), dz = p.z - (center.getZ() + 0.5); return Math.sqrt(dx * dx + dz * dz); }
    public double distXZ(BlockPos p) { return distXZ(Vec3.atBottomCenterOf(p)); }

    public boolean inside(Vec3 p, double r) { return distXZ(p) <= r; }

    public boolean sameDim(Level lv) { return lv.dimension().location().toString().equals(dim); }

    /**
     * Точка «to», подтянутая внутрь круга радиуса r (если она снаружи): на луче от центра к точке, чуть внутри края,
     * на ближайшей твёрдой земле. null — если земли там нет (тогда лучше остаться на месте).
     */
    public Vec3 clamp(Level lv, Vec3 to, double r) {
        double d = distXZ(to);
        if (d <= r) return to;
        double cx = center.getX() + 0.5, cz = center.getZ() + 0.5;
        for (double rr = r - 1.5; rr >= 0; rr -= 3) {                    // у края нет земли (стена, яма) — чуть ближе к центру
            double k = Math.max(0, rr) / Math.max(d, 1e-3);
            double x = cx + (to.x - cx) * k, z = cz + (to.z - cz) * k;
            BlockPos g = CoverFinder.groundAny(lv, Mth.floor(x), Mth.floor(to.y), Mth.floor(z));
            if (g == null) g = CoverFinder.groundAny(lv, Mth.floor(x), center.getY(), Mth.floor(z));
            if (g != null) return Vec3.atBottomCenterOf(g);
            if (rr < r - 10) break;
        }
        return null;
    }

    CompoundTag save() {
        CompoundTag t = new CompoundTag();
        t.putString("dim", dim);
        t.putLong("c", center.asLong());
        t.putInt("r", radius);
        ListTag l = new ListTag();
        for (BlockPos p : points) { CompoundTag q = new CompoundTag(); q.putLong("p", p.asLong()); l.add(q); }
        t.put("pts", l);
        if (camp != null) t.putLong("camp", camp.asLong());
        return t;
    }

    static Zone load(CompoundTag t) {
        Zone z = new Zone(t.getString("dim"), BlockPos.of(t.getLong("c")), t.getInt("r"), false);
        for (Tag q : t.getList("pts", Tag.TAG_COMPOUND)) z.points.add(BlockPos.of(((CompoundTag) q).getLong("p")));
        if (t.contains("camp")) z.camp = BlockPos.of(t.getLong("camp"));
        return z;
    }
}
