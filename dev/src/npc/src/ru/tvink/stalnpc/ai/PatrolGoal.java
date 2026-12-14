package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcAccess;
import ru.tvink.stalnpc.NpcEntity;

import java.util.EnumSet;
import java.util.List;

/**
 * Мирное время: патруль своей территории (вместо старых «идти за командиром» и «бродить где попало»).
 *
 *  • Ведущий (командир отряда, а без него — НПС с меньшим id) обходит точки маршрута по порядку
 *    или, если точек нет, случайные места внутри круга зоны; на каждой точке стоит и осматривается.
 *    Отставших ждёт.
 *  • Остальные держат место в строю «клином» за ведущим (по порядку id), на остановках смотрят каждый в свою сторону.
 *  • Кто оказался за границей зоны (после боя, толкнули) — сначала возвращается внутрь.
 *  • Одиночка без отряда ходит вокруг своего «дома» в радиусе AiConfig.leash.
 * Цель занимает только MOVE — смотреть на игроков и вертеть головой НПС продолжают ванильными целями.
 */
public class PatrolGoal extends Goal {
    final NpcEntity npc;
    private Zone zone;
    private long zoneAt = -1000, squadAt = -1000;
    private NpcEntity leader;            // за кем идти (null — ведём сами)
    private int slot;                    // место в строю, 1..n
    private List<NpcEntity> squad = List.of();
    private Vec3 dest, fwd = new Vec3(0, 0, 1);
    private int wp = -1, pause, repath, waitT, lookT, backTries;
    private boolean checking;            // идём проверить подозрительное место (шорох, силуэт)
    private Vec3 checkPos;
    private long checkedAt = -1;

    public PatrolGoal(NpcEntity npc) {
        this.npc = npc;
        GoalFix.unlockStale(npc);                                          // после смены настроек старые цели не держат MOVE
        setFlags(EnumSet.of(Flag.MOVE));
    }

    private long now() { return npc.level().getGameTime(); }

    private void refresh() {
        long t = now();
        if (t - zoneAt >= 40) { zoneAt = t; AiConfig.ensure(); zone = ZoneData.forNpc(npc); }
        if (t - squadAt >= 20) {
            squadAt = t;
            String sq = npc.getSquad() == null ? "" : npc.getSquad();
            leader = null; slot = 0; squad = List.of();
            if (!sq.isEmpty()) {
                Vec3 c = zone != null && !zone.home ? Vec3.atCenterOf(zone.center) : npc.position();
                double r = zone != null && !zone.home ? zone.radius + 48 : 48;
                squad = ZoneData.members(npc.level(), sq, c, r);
                NpcEntity l = ZoneData.leaderOf(npc.level(), sq, c, r);
                if (l == null && !squad.isEmpty()) l = squad.get(0);
                if (l != null && l != npc) {
                    leader = l;
                    int k = 0;
                    for (NpcEntity m : squad) { if (m == l) continue; k++; if (m == npc) { slot = k; break; } }
                    if (slot == 0) slot = 1;
                }
            }
        }
    }

    @Override public boolean canUse() {
        if (NpcAccess.stationary(npc) || npc.isPassenger() || npc.level().isClientSide) return false;
        refresh();
        return zone != null || leader != null;
    }
    @Override public boolean canContinueToUse() { return canUse(); }
    @Override public boolean requiresUpdateEveryTick() { return true; }
    @Override public void start() { dest = null; pause = 0; repath = 0; waitT = 0; checking = false; }
    @Override public void stop() { npc.getNavigation().stop(); dest = null; }

    @Override public void tick() {
        refresh();
        Gunner.ready(npc);                                                 // ствол наготове ещё до боя
        Climb.assist(npc);
        if (AiConfig.debug && (now() + npc.getId()) % 100 == 0)
            Log.info(String.format("[патруль] %s зона=%s ведущий=%s место=%d цель=%s пауза=%d проверка=%s путь=%s поз=%s", npc.getName().getString(),
                    zone == null ? "-" : (zone.home ? "дом " : "отряд ") + zone.center.toShortString() + " r" + zone.radius + " точек " + zone.points.size(),
                    leader == null ? "-" : leader.getName().getString(), slot, dest, pause, checking, npc.getNavigation().isDone() ? "нет" : "идёт", npc.blockPosition().toShortString()));
        // 1) за границей зоны — домой
        if (zone != null && !zone.inside(npc.position(), zone.radius + 1.5)) {
            checking = false;
            if (--repath <= 0) {                                             // путь не нашёлся — пробовать другие точки зоны
                repath = npc.getNavigation().isDone() ? 15 : 40;
                Vec3 to = backTries++ % 3 == 0 ? zone.clamp(npc.level(), npc.position(), zone.radius * 0.7)
                        : backTries % 3 == 1 ? Vec3.atBottomCenterOf(zone.center) : randomGround(Vec3.atBottomCenterOf(zone.center), zone.radius - 1, 0);
                if (to != null) npc.getNavigation().moveTo(to.x, to.y, to.z, 1.0);
            }
            dest = null; pause = 0;
            return;
        }
        if (leader != null) follow(); else lead();
    }

    // ---------------------------------------------------------------------------------------------- ведущий
    private void lead() {
        // услышали шорох / мелькнул силуэт — сходить проверить (в пределах зоны), прервав обход
        Intel.Suspect sus = Intel.suspicion(npc, 20 * 20);
        if (sus != null && !checking && sus.at > checkedAt) {
            Vec3 to = zone != null ? zone.clamp(npc.level(), sus.pos, zone.radius) : sus.pos;
            if (to != null) {
                checking = true; checkPos = sus.pos; checkedAt = sus.at; dest = to; pause = 0;
                npc.getNavigation().moveTo(dest.x, dest.y, dest.z, Math.max(AiConfig.patrolSpeed, 0.85));
                repath = 30; waitT = 200;
                return;
            }
        }
        if (pause > 0) {
            pause--;
            if (pause % 40 == 20 && npc.getRandom().nextInt(2) == 0) {    // на остановке — осмотреться по сторонам
                Vec3 l = npc.getEyePosition().add(Vec3.directionFromRotation(0, npc.getYRot() + (npc.getRandom().nextFloat() - 0.5f) * 220f).scale(6));
                npc.getLookControl().setLookAt(l.x, l.y, l.z, 20f, 20f);
            }
            if (squadLags() && waitT++ < 200) pause = Math.max(pause, 10); // ждать отставших (не дольше 10 с)
            return;
        }
        if (dest == null) {
            dest = nextDest();
            if (dest == null) { pause = 40; return; }
            npc.getNavigation().moveTo(dest.x, dest.y, dest.z, AiConfig.patrolSpeed);
            repath = 30; waitT = 0;
            return;
        }
        if (npc.position().distanceToSqr(dest) < 2.5) {                  // дошёл — постоять, осмотреться
            npc.getNavigation().stop(); dest = null; waitT = 0;
            pause = (int) (AiConfig.patrolPause * 20 * (0.6 + npc.getRandom().nextFloat() * 0.8) * (alone() ? 3 : 1));
            if (checking) {                                                // на месте шороха — постоять подольше, повертеть головой
                checking = false; pause = Math.max(pause, 100); Intel.clearSuspicion(npc);
                if (checkPos != null) npc.getLookControl().setLookAt(checkPos.x, checkPos.y + 1.5, checkPos.z, 30f, 30f);
            }
            return;
        }
        if (squadLags() && !checking) {                                 // строй растянулся — подождать
            npc.getNavigation().stop(); repath = 0;
            if (waitT++ < 200) return;                                  // не дождались за 10 с — идём дальше
        }
        if (--repath <= 0 || npc.getNavigation().isDone()) {
            repath = 40;
            if (!npc.getNavigation().moveTo(dest.x, dest.y, dest.z, checking ? 0.85 : AiConfig.patrolSpeed)) { dest = null; checking = false; } // туда не пройти — другая точка
        }
    }

    private boolean alone() { return npc.getSquad() == null || npc.getSquad().isEmpty(); }

    private boolean lags; private long lagsAt = -100;
    private boolean squadLags() {
        if (now() - lagsAt < 10) return lags;
        lagsAt = now(); lags = false;
        if (squad.size() < 2) return false;
        for (NpcEntity m : squad) if (m != npc && m.getTarget() == null && m.distanceToSqr(npc) > 14 * 14 && m.distanceToSqr(npc) < 60 * 60) lags = true;
        return lags;
    }

    private Vec3 nextDest() {
        if (zone == null) {                                               // без зоны — недалеко от себя
            return randomGround(npc.position(), 10, 4);
        }
        if (!zone.points.isEmpty()) {
            int n = zone.points.size();
            if (wp < 0) {                                                 // начать с ближайшей точки маршрута
                double bd = 1e18;
                for (int i = 0; i < n; i++) { double d = zone.points.get(i).distToCenterSqr(npc.position()); if (d < bd) { bd = d; wp = i; } }
            } else wp = (wp + 1) % n;
            return Vec3.atBottomCenterOf(zone.points.get(wp));
        }
        Vec3 c = Vec3.atBottomCenterOf(zone.center);
        double r = alone() ? Math.min(zone.radius - 1, 10) : zone.radius - 1;  // одиночка (торговец, часовой) далеко от дома не уходит
        for (int i = 0; i < 10; i++) {
            Vec3 p = randomGround(c, r, 0);
            if (p != null && (p.distanceToSqr(npc.position()) > (alone() ? 9 : 36) || i > 6)) return p;
        }
        return null;
    }

    private Vec3 randomGround(Vec3 c, double r, double minR) {
        for (int i = 0; i < 6; i++) {
            double a = npc.getRandom().nextDouble() * Math.PI * 2, d = minR + Math.sqrt(npc.getRandom().nextDouble()) * Math.max(1, r - minR);
            int x = Mth.floor(c.x + Math.cos(a) * d), z = Mth.floor(c.z + Math.sin(a) * d);
            BlockPos g = CoverFinder.ground(npc.level(), x, npc.getBlockY(), z);
            if (g == null && zone != null) g = CoverFinder.ground(npc.level(), x, zone.center.getY(), z);
            if (g != null && !npc.level().getBlockState(g.below()).getFluidState().isEmpty()) g = null;
            if (g != null) return Vec3.atBottomCenterOf(g);
        }
        return null;
    }

    // ---------------------------------------------------------------------------------------------- в строю
    private void follow() {
        Vec3 lv = leader.getDeltaMovement().multiply(1, 0, 1);
        boolean moving = lv.lengthSqr() > 0.0006;
        if (moving) fwd = fwd.scale(0.7).add(lv.normalize().scale(0.3)).normalize();
        else if (npc.distanceToSqr(leader) > 400) fwd = Vec3.directionFromRotation(0, leader.yBodyRot).multiply(1, 0, 1).normalize();
        Vec3 right = new Vec3(-fwd.z, 0, fwd.x);
        int row = (slot + 1) / 2, side = slot % 2 == 1 ? -1 : 1;
        Vec3 off = fwd.scale(-2.3 * row).add(right.scale(1.9 * row * side));
        Vec3 want = leader.position().add(off);
        if (--repath <= 0) {
            repath = 10;
            BlockPos g = CoverFinder.ground(npc.level(), Mth.floor(want.x), Mth.floor(leader.getY()), Mth.floor(want.z));
            Vec3 to = g != null ? Vec3.atBottomCenterOf(g) : leader.position();
            if (zone != null) { Vec3 c = zone.clamp(npc.level(), to, zone.radius); if (c != null) to = c; }
            double d = npc.position().distanceTo(to);
            if (d > 1.6) {
                double sp = d > 10 ? 1.15 : moving ? AiConfig.patrolSpeed + 0.1 : AiConfig.patrolSpeed;
                if (!npc.getNavigation().moveTo(to.x, to.y, to.z, sp)) npc.getNavigation().moveTo(leader, sp);
            } else npc.getNavigation().stop();
        }
        if (!moving && npc.getNavigation().isDone() && --lookT <= 0) {    // на остановке — каждый смотрит в свой сектор
            lookT = 40 + npc.getRandom().nextInt(60);
            Vec3 out = off.lengthSqr() > 0.01 ? off.normalize() : fwd;
            out = out.yRot((float) ((npc.getRandom().nextFloat() - 0.5f) * 1.4f));
            Vec3 e = npc.getEyePosition().add(out.scale(6));
            npc.getLookControl().setLookAt(e.x, e.y, e.z, 20f, 20f);
        }
    }
}
