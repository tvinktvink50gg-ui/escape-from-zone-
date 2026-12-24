package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.phys.Vec3;

/**
 * Движение с защитой от застревания.
 * Раз в 20 тиков сравниваем, сколько прошли: если почти стоим, а путь не закончен — «застряли» (угол, дверь, забор).
 * Тогда: прыжок + шаг вбок; после второй неудачи точка попадает в чёрный список, действие получает stuck=true
 * и само выбирает другую позицию.
 */
public final class Nav {
    private final PathfinderMob mob;
    private final Blackboard bb;
    private Vec3 goal;
    private double speed;
    private Vec3 checkPos;
    private int checkT, fails, repathT;
    public boolean stuck;
    private double cur = 0.75;          // темп сейчас: разгоняется и тормозит плавно

    Nav(PathfinderMob mob, Blackboard bb) { this.mob = mob; this.bb = bb; }

    public void go(Vec3 to, double speed) {
        if (bb.zone != null && !bb.zone.inside(to, bb.zone.limit())) {     // поводок: дальше границы зоны не идём
            Vec3 c = bb.zone.clamp(mob.level(), to, bb.zone.limit());
            if (c == null) { stop(); stuck = true; return; }
            to = c;
        }
        if (goal == null || goal.distanceToSqr(to) > 2.25) { fails = 0; stuck = false; checkPos = mob.position(); checkT = 0; }
        if (goal == null) cur = 0.75;
        goal = to; this.speed = speed; repathT = 0; exact = false;
        mob.getNavigation().moveTo(to.x, to.y, to.z, cur);
    }

    /** перебежка: идти ещё далеко и быстро (а не шаг вбок или выход из-за угла) */
    public boolean dash() { return goal != null && speed > 1.12 && mob.position().distanceToSqr(goal) > 6; }

    /** сколько можно сейчас: стреляет на ходу — быстрый шаг, пятится или пригнулся — ещё медленнее, у самого укрытия притормаживает */
    private double limit() {
        double w = Math.min(speed, speed >= 1.4 ? ru.tvink.stalnpc.AiConfig.runSpeed + 0.05 : ru.tvink.stalnpc.AiConfig.runSpeed);
        Brain b = mob instanceof ru.tvink.stalnpc.NpcEntity n ? Brain.of(n) : null;
        Vec3 way = goal.subtract(mob.position()).multiply(1, 0, 1);
        if (b != null && mob.level().getGameTime() - b.gun.lastShot < 12) {
            w = Math.min(w, 1.0);
            if (bb.target != null && way.lengthSqr() > 0.01 && way.normalize().dot(bb.target.position().subtract(mob.position()).multiply(1, 0, 1).normalize()) < -0.3) w = Math.min(w, 0.85);
        }
        if (mob.isCrouching()) w = Math.min(w, 0.8);
        if (way.lengthSqr() < 4 && speed < 1.4) w = Math.min(w, 0.9);
        return w;
    }

    /** встать ровно в точку (укрытие, выход из-за угла): обычный маршрут кончается за метр до неё — боец торчал из-за угла или вовсе не выходил */
    public void goExact(Vec3 to, double speed) { go(to, speed); if (goal != null) { exact = true; exactT = 0; } }
    private boolean exact; private int exactT;
    /** стоит в точке (по горизонтали) */
    public boolean at(Vec3 p, double r) { double dx = mob.getX() - p.x, dz = mob.getZ() - p.z; return dx * dx + dz * dz < r * r && Math.abs(mob.getY() - p.y) < 1.2; }
    /** дошёл до укрытия: точно или маршрут кончился рядом */
    public boolean reached(BlockPos p) { Vec3 c = Vec3.atBottomCenterOf(p); return at(c, 0.4) || (!moving() && at(c, 1.7)); }

    public void go(BlockPos p, double speed) { go(Vec3.atBottomCenterOf(p), speed); }

    public void stop() { goal = null; stuck = false; mob.getNavigation().stop(); }

    public boolean arrived(double r) { return goal == null || mob.position().distanceToSqr(goal) < r * r; }

    public boolean moving() { return goal != null; }

    /** вызывать каждый тик, пока идём */
    void tick() {
        if (goal == null) return;
        Climb.assist(mob);
        if (exact && at(goal, 1.6) && (mob.getNavigation().isDone() || at(goal, 1.1))) {   // последний шаг — прямо в точку
            mob.getNavigation().stop();
            if (at(goal, 0.22) || ++exactT > 30) { goal = null; exact = false; return; }
            mob.getMoveControl().setWantedPosition(goal.x, goal.y, goal.z, Math.min(speed, 0.95));
            return;
        }
        if (arrived(1.1) || (mob.getNavigation().isDone() && arrived(1.7))) { mob.getNavigation().stop(); goal = null; return; }   // маршрут кончился рядом с точкой (угол, товарищ) — дошли
        double w = limit();
        cur += net.minecraft.util.Mth.clamp(w - cur, -0.12, 0.05);
        mob.getNavigation().setSpeedModifier(cur);
        if (++repathT >= 30 && mob.getNavigation().isDone()) {           // путь сбросился (дверь, толкнули) — перестроить
            repathT = 0; mob.getNavigation().moveTo(goal.x, goal.y, goal.z, cur);
        }
        if (++checkT < 20) return;
        checkT = 0;
        double moved = mob.position().distanceToSqr(checkPos);
        checkPos = mob.position();
        if (moved > 0.6) { fails = 0; return; }
        fails++;
        if (fails == 1) {                                                // попытка выбраться: прыжок и шаг вбок
            var path = mob.getNavigation().getPath();                        // прыгать, только если маршрут и правда ведёт вверх: ящик и стенку — обойти
            if (mob.horizontalCollision && path != null && !path.isDone() && path.getNextNodePos().getY() > mob.getY() + 0.5) mob.getJumpControl().jump();
            Vec3 d = goal.subtract(mob.position()).multiply(1, 0, 1).normalize();
            Vec3 side = new Vec3(-d.z, 0, d.x).scale(mob.getRandom().nextBoolean() ? 2 : -2);
            Vec3 s = mob.position().add(side);
            mob.getNavigation().moveTo(s.x, s.y, s.z, cur);
        } else {                                                         // не вышло — эту точку запомнить как плохую
            bb.markBad(BlockPos.containing(goal));
            if (mob instanceof ru.tvink.stalnpc.NpcEntity n) TestBench.stuck(n);
            stuck = true; mob.getNavigation().stop(); goal = null;
        }
    }
}
