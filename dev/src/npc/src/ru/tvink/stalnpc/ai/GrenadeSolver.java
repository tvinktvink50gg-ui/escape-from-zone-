package ru.tvink.stalnpc.ai;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

import java.util.ArrayList;
import java.util.List;

/**
 * Расчёт броска гранаты.
 * 1) Перебираем скорость × угол (6 × 14 вариантов) и считаем полёт БЕЗ столкновений — это дёшево (просто арифметика);
 *    оставляем те, что падают в пределах 1.5 блока от цели.
 * 2) Лучшие 4 проверяем лучами по шагам полёта (как летит настоящая граната) — первое касание должно быть рядом с целью.
 * 3) Безопасность: точка падения дальше радиуса взрыва + 2 от себя и + 1.5 от любого союзника.
 * Физика та же, что в GrenadeEntity (ThrowableProjectile): pos += v; v *= 0.99; v.y -= GRAVITY.
 */
public final class GrenadeSolver {
    private GrenadeSolver() {}

    public static final float GRAVITY = 0.05f;
    public record Throw(Vec3 from, Vec3 velocity, Vec3 landing, int time) {}

    private record Cand(Vec3 v, double miss, int time) {}

    public static Throw solve(NpcEntity npc, Vec3 target) {
        double blast = AiConfig.grenadePower * 2 + 1;
        return solve(npc, target, blast + 2, blast + 1.5);
    }

    /**
     * selfSafe — ближе к себе не бросать; allySafe — ближе к союзникам не бросать (0 — не проверять, для светошумовой:
     * свои знают и отворачиваются).
     */
    public static Throw solve(NpcEntity npc, Vec3 target, double selfSafe, double allySafe) {
        Level lv = npc.level();
        Vec3 from = npc.getEyePosition().add(0, -0.1, 0);
        Vec3 aim = target.add(0, 0.2, 0);
        double dx = aim.x - from.x, dz = aim.z - from.z;
        float yaw = (float) Math.atan2(dz, dx);
        List<Cand> cands = new ArrayList<>();
        for (double speed = 0.25; speed <= 1.31; speed += speed < 0.5 ? 0.1 : 0.15) {   // 0.25–0.45 — закатить в дверь с пары шагов
            for (int deg = -15; deg <= 65; deg += 5) {
                double p = Math.toRadians(deg);
                Vec3 v = new Vec3(Math.cos(yaw) * Math.cos(p), Math.sin(p), Math.sin(yaw) * Math.cos(p)).scale(speed);
                Vec3 pos = from, vel = v;
                for (int i = 0; i < 120; i++) {
                    Vec3 next = pos.add(vel);
                    if (vel.y < 0 && next.y <= aim.y) {                   // пересекли высоту цели на спуске
                        double k = (pos.y - aim.y) / Math.max(1e-4, pos.y - next.y);
                        Vec3 hit = pos.add(next.subtract(pos).scale(k));
                        double miss = Math.hypot(hit.x - aim.x, hit.z - aim.z);
                        if (miss < 1.5) cands.add(new Cand(v, miss, i));
                        break;
                    }
                    pos = next; vel = vel.scale(0.99).add(0, -GRAVITY, 0);
                }
            }
        }
        // точнее и быстрее (меньше времени у цели убежать) — лучше
        cands.sort((a, b) -> Double.compare(a.miss + a.time * 0.02, b.miss + b.time * 0.02));
        for (int c = 0; c < Math.min(6, cands.size()); c++) {
            Vec3 land = trace(lv, npc, from, cands.get(c).v);
            if (land == null || land.distanceTo(aim) > 2.5) continue;      // упрётся в стену/потолок раньше
            if (land.distanceTo(npc.position()) < selfSafe) continue;      // заденет себя
            if (allySafe > 0) {
                boolean allyRisk = !lv.getEntitiesOfClass(NpcEntity.class, new net.minecraft.world.phys.AABB(land, land).inflate(allySafe),
                        e -> e != npc && e.isAlive() && npc.isFriend(e)).isEmpty();
                if (allyRisk) continue;                                     // заденет своих
            }
            return new Throw(from, cands.get(c).v, land, cands.get(c).time);
        }
        return null;
    }

    /** куда упадёт уже летящая граната (для «уйти от гранаты» по месту падения, а не по тому, где она сейчас в воздухе) */
    public static Vec3 landing(Level lv, net.minecraft.world.entity.Entity g) {
        Vec3 v = g.getDeltaMovement();
        if (v.lengthSqr() < 0.0225 || g.isNoGravity()) return g.position();
        Vec3 l = trace(lv, null, g.position(), v);
        return l == null ? g.position() : l;
    }

    /** полёт с проверкой блоков — точка первого касания */
    private static Vec3 trace(Level lv, LivingEntity who, Vec3 from, Vec3 v) {
        Vec3 pos = from, vel = v;
        for (int i = 0; i < 120; i++) {
            Vec3 next = pos.add(vel);
            BlockHitResult h = lv.clip(new ClipContext(pos, next, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, (net.minecraft.world.entity.Entity) who));
            if (h.getType() != HitResult.Type.MISS) return h.getLocation();
            pos = next; vel = vel.scale(0.99).add(0, -GRAVITY, 0);
            if (pos.y < lv.getMinBuildHeight()) return null;
        }
        return null;
    }

    static float clampPitch(float p) { return Mth.clamp(p, -89, 89); }
}
