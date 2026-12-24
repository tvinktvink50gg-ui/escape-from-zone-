package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;

/**
 * Поиск укрытий.
 * Укрытие — клетка, где сидящего НПС цель НЕ видит (твёрдый блок между ними, и он рядом — не «гора вдали»),
 * а выглянуть можно: встать (peek == null) или шагнуть вбок на соседнюю клетку (peek != null).
 * Поиск дорогой (десятки лучей), поэтому:
 *  • на весь сервер не больше AiConfig.coverBudget поисков за тик (остальные НПС подождут тик-другой);
 *  • выборка случайная — 28 точек в кольце, а не перебор всех блоков.
 */
public final class CoverFinder {
    private CoverFinder() {}

    /** найденное укрытие */
    public static final class Spot {
        public final BlockPos pos;      // где сидеть
        public final BlockPos peek;     // куда шагнуть, чтобы выстрелить (null — просто встать)
        public final Vec3 peekAt;       // точка выхода: ровно столько, чтобы глаза увидели врага (а не весь корпус наружу)
        public boolean full;            // закрывает сидящего с головой (стена в два блока), а не по грудь
        public final Vec3 threat;       // от кого прячемся (точка, для проверки «нас обошли»)
        Spot(BlockPos pos, Vec3 peekAt, Vec3 threat) { this.pos = pos; this.peekAt = peekAt; this.peek = peekAt == null ? null : BlockPos.containing(peekAt); this.threat = threat; }
    }

    // ---- общий на сервер бюджет поисков ----
    private static long budgetTick = -1;
    private static int budgetUsed;
    static boolean takeBudget(Level lv) {
        long t = lv.getGameTime();
        if (t != budgetTick) { budgetTick = t; budgetUsed = 0; }
        if (budgetUsed >= AiConfig.coverBudget) return false;
        budgetUsed++; return true;
    }

    public enum Mode { NEAR, AWAY, FORWARD }

    /**
     * @param self    кто ищет
     * @param threat  глаза угрозы (цели)
     * @param mode    NEAR — ближайшее; AWAY — подальше от цели (отход/лечение); FORWARD — ближе к цели (перебежка в атаке)
     * @param bb      память — чтобы не идти туда, где уже застревали, и не толпиться
     * @return укрытие или null (нет бюджета или ничего не нашли)
     */
    public static Spot find(Entity self, Vec3 threat, Mode mode, int minR, int maxR, Blackboard bb, double wantDist) {
        Level lv = self.level();
        if (!takeBudget(lv)) return null;
        RandomSource r = self.level().getRandom();
        Spot best = null; double bestScore = -1e9;
        Vec3 me = self.position();
        Vec3 toThreat = threat.subtract(me).multiply(1, 0, 1).normalize();
        for (int i = 0; i < 28; i++) {
            double ang = r.nextDouble() * Math.PI * 2, rad = minR + r.nextDouble() * (maxR - minR);
            BlockPos p = ground(lv, Mth.floor(me.x + Math.cos(ang) * rad), self.getBlockY(), Mth.floor(me.z + Math.sin(ang) * rad));
            if (p == null || bb.isBad(p) || !bb.allowed(p)) continue;       // за границей своей территории не прячемся
            Vec3 low = new Vec3(p.getX() + 0.5, p.getY() + 0.9, p.getZ() + 0.5);
            if (!blocked(lv, low, threat, self)) continue;                       // сидя видно — не укрытие
            Vec3 dir = threat.subtract(low).normalize();
            if (!blocked(lv, low, low.add(dir.scale(2.5)), self)) continue;     // преграда не вплотную — это не укрытие, а просто «за горой»
            // как выглянуть: встать или шагнуть вбок
            Vec3 peek = null;
            boolean standSees = !blocked(lv, new Vec3(low.x, p.getY() + 1.62, low.z), threat, self);
            if (!standSees) {
                Vec3 side = new Vec3(-dir.z, 0, dir.x);
                for (double o = 0.55; o < 1.4 && peek == null; o += 0.2)
                    for (int s = -1; s <= 1 && peek == null; s += 2) {
                        Vec3 q = new Vec3(low.x + side.x * s * o, p.getY(), low.z + side.z * s * o);
                        BlockPos g = ground(lv, Mth.floor(q.x), p.getY(), Mth.floor(q.z));
                        if (g != null && g.getY() == p.getY() && !blocked(lv, q.add(0, 1.55, 0), threat, self)
                                && lv.noCollision(self, new AABB(q.x - 0.3, q.y + 0.05, q.z - 0.3, q.x + 0.3, q.y + 1.8, q.z + 0.3))) peek = q;
                    }
            }
            double dMe = Math.sqrt(p.distToCenterSqr(me));
            double dT = Math.sqrt(p.distToCenterSqr(threat));
            boolean full = blocked(lv, new Vec3(low.x, p.getY() + 1.35, low.z), threat, self);
            double score = (standSees || peek != null ? 5 : 0) + (full ? mode == Mode.AWAY ? 4 : 1.2 : 0) - dMe * 0.45;     // хорошее укрытие — откуда можно стрелять
            switch (mode) {
                case NEAR -> score -= Math.abs(dT - wantDist) * 0.12;
                case AWAY -> score += dT * 0.5;
                case FORWARD -> score -= dT * 0.35;
            }
            // путь к укрытию не должен идти прямо на цель (иначе «укрытие» за её спиной)
            Vec3 toP = new Vec3(p.getX() + 0.5 - me.x, 0, p.getZ() + 0.5 - me.z);
            if (mode != Mode.FORWARD && toP.lengthSqr() > 1 && toP.normalize().dot(toThreat) > 0.6) score -= 4;
            // не толпиться: союзник в 2.5 блоках или уже занял — минус
            score -= 4 * lv.getEntitiesOfClass(self.getClass(), new AABB(p).inflate(2.5), e -> e != self).size();
            if (score > bestScore) { bestScore = score; best = new Spot(p, peek, threat); best.full = full; }
        }
        return best;
    }

    /** укрытие всё ещё прикрывает от угрозы (дешёвая проверка: один луч) */
    public static boolean stillCovers(Entity self, Spot s, Vec3 threat) {
        Vec3 low = new Vec3(s.pos.getX() + 0.5, s.pos.getY() + 0.9, s.pos.getZ() + 0.5);
        return blocked(self.level(), low, threat, self);
    }

    public static boolean blocked(Level lv, Vec3 a, Vec3 b, Entity who) {
        return lv.clip(new ClipContext(a, b, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, who)).getType() != HitResult.Type.MISS;
    }

    /**
     * Точка на верху препятствия — ящика, низкой стенки, мешков: под ногами блок, а по обе стороны от него земля на блок ниже.
     * Такое обходят, а не перелезают (SafeNav), и стоять наверху не выбирают (ground). Обычный подъём рельефа (с одной стороны
     * выше, с другой ниже), ступени, полублоки и мостики над ямой — не препятствие, по ним ходят как раньше.
     */
    public static boolean obstacle(net.minecraft.world.level.BlockGetter lv, int x, int y, int z) {
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos(x, y - 1, z);
        var f = lv.getBlockState(m);
        if (f.getBlock() instanceof net.minecraft.world.level.block.StairBlock || f.getBlock() instanceof net.minecraft.world.level.block.SlabBlock) return false;
        var sh = f.getCollisionShape(lv, m);
        if (sh.isEmpty() || sh.max(net.minecraft.core.Direction.Axis.Y) < 0.7) return false;
        return (low(lv, m, x, y, z, 1, 0) && low(lv, m, x, y, z, -1, 0)) || (low(lv, m, x, y, z, 0, 1) && low(lv, m, x, y, z, 0, -1));
    }
    /** в эту сторону не дальше 2 блоков — спуск ровно на блок */
    private static boolean low(net.minecraft.world.level.BlockGetter lv, BlockPos.MutableBlockPos m, int x, int y, int z, int dx, int dz) {
        for (int k = 1; k <= 2; k++) {
            m.set(x + dx * k, y, z + dz * k);
            if (!lv.getBlockState(m).getCollisionShape(lv, m).isEmpty()) return false;       // дальше ещё выше — это склон или стена
            m.setY(y - 1);
            if (lv.getBlockState(m).getCollisionShape(lv, m).isEmpty()) {
                m.setY(y - 2);
                return !lv.getBlockState(m).getCollisionShape(lv, m).isEmpty();
            }
        }
        return false;
    }

    /** ближайшая точка, где можно стоять (не на ящике и не на стенке — см. obstacle) */
    public static BlockPos ground(Level lv, int x, int y, int z) {
        BlockPos p = groundAny(lv, x, y, z);
        return p != null && obstacle(lv, p.getX(), p.getY(), p.getZ()) ? null : p;
    }

    /** ближайшая точка, где можно стоять: твёрдо под ногами и два блока свободно */
    public static BlockPos groundAny(Level lv, int x, int y, int z) {
        for (int dy = 3; dy >= -4; dy--) {
            BlockPos p = new BlockPos(x, y + dy, z);
            if (lv.getBlockState(p.below()).isFaceSturdy(lv, p.below(), net.minecraft.core.Direction.UP)
                    && lv.getBlockState(p).getCollisionShape(lv, p).isEmpty()
                    && lv.getBlockState(p.above()).getCollisionShape(lv, p.above()).isEmpty()
                    && lv.getFluidState(p).isEmpty()) return p;
        }
        return null;
    }
}
