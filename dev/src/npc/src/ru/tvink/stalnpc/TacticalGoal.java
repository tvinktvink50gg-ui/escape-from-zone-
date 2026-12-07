package ru.tvink.stalnpc;

import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

import java.util.Collections;
import java.util.EnumSet;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * Тактический бой с огнестрелом: укрытия, приседание, выглядывание, очереди,
 * реалистичный разброс, подавление, прикрытие союзников и отход раненых.
 */
public class TacticalGoal extends Goal {
    enum State { ENGAGE, MOVING, HIDE, PEEK, RETREAT }

    /** что сейчас делает каждый НПС — чтобы союзники могли его прикрыть */
    static final Map<NpcEntity, State> STATES = Collections.synchronizedMap(new WeakHashMap<>());

    final NpcEntity npc;
    State state = State.ENGAGE;
    int seeTime, stateTime, shots, pause, recoil, strafeT, lostTime;
    float strafeDir = 1;
    float suppress;           // 0..1, растёт от ранений
    float lastHp;
    long nextReposition;
    BlockPos coverPos;
    Vec3 lastTargetPos;
    // оценка обстановки (пересчёт раз в SCAN_EVERY тиков)
    static final int SCAN_EVERY = 15;
    boolean push;             // штурм: численный перевес
    int squadIndex, squadSize = 1, repath;

    public TacticalGoal(NpcEntity npc) {
        this.npc = npc;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        AiConfig.ensure();
        if (AiConfig.doors && npc.getNavigation() instanceof net.minecraft.world.entity.ai.navigation.GroundPathNavigation g) {
            g.setCanOpenDoors(true);
            try {
                net.minecraft.world.entity.ai.goal.GoalSelector gs = net.minecraftforge.fml.util.ObfuscationReflectionHelper
                        .getPrivateValue(net.minecraft.world.entity.Mob.class, npc, "f_21345_");
                if (gs != null) gs.addGoal(1, new net.minecraft.world.entity.ai.goal.OpenDoorGoal(npc, true));
            } catch (Exception ignored) {}
        }
    }

    boolean valid() {
        LivingEntity t = npc.getTarget();
        return t != null && t.isAlive() && TaczBridge.holdsGun(npc) && npc.distanceToSqr(t) < sq(Math.max(AiConfig.range + 8, push ? AiConfig.pursuit : 0));
    }

    @Override public boolean canUse() { AiConfig.ensure(); return valid(); }
    @Override public boolean canContinueToUse() { return valid() || (npc.getTarget() != null && lostTime < (push ? 400 : 100) && TaczBridge.holdsGun(npc)); }
    @Override public boolean requiresUpdateEveryTick() { return true; }

    @Override public void start() {
        state = State.ENGAGE; stateTime = 0; seeTime = 0; shots = 0; pause = 0; recoil = 0; lostTime = 0;
        lastHp = npc.getHealth(); nextReposition = 0; coverPos = null;
    }

    @Override public void stop() {
        setCrouch(false);
        npc.getNavigation().stop();
        STATES.remove(npc);
    }

    // ------------------------------------------------------------------

    @Override public void tick() {
        LivingEntity t = npc.getTarget();
        if (t == null) return;
        Level lv = npc.level();
        RandomSource r = npc.getRandom();
        long now = lv.getGameTime();
        stateTime++;

        // подавление: ранение сбивает прицел и загоняет в укрытие
        float hp = npc.getHealth();
        if (hp < lastHp && AiConfig.suppression) {
            suppress = Math.min(1f, suppress + 0.25f + (lastHp - hp) / Math.max(1f, npc.getMaxHealth()) * 2f);
            if (state == State.PEEK || state == State.ENGAGE) { nextReposition = 0; if (inCover()) go(State.HIDE); }
        }
        lastHp = hp;
        suppress = Math.max(0f, suppress - 0.008f);

        boolean sees = npc.getSensing().hasLineOfSight(t);
        seeTime = sees ? seeTime + 1 : Math.min(0, seeTime - 1);
        lostTime = sees ? 0 : lostTime + 1;
        if (sees) lastTargetPos = t.position();

        npc.getLookControl().setLookAt(t, 30f, 30f);
        double dist = npc.distanceTo(t);
        boolean reloading = npc.reloadLeft > 0;
        boolean lowHp = hp / npc.getMaxHealth() * 100f < AiConfig.retreatHp;
        boolean mobile = !npc.stationary;

        // отход раненого
        if (mobile && lowHp && state != State.RETREAT && AiConfig.retreatHp > 0 && r.nextInt(20) == 0) {
            BlockPos p = findCover(t, 6, 16, true);
            if (p != null) { coverPos = p; go(State.RETREAT); moveTo(p, 1.3); }
        }

        if ((now + npc.getId()) % SCAN_EVERY == 0) assess(t);

        // ---- штурм: перевес в силах — сближаемся, заходим с флангов, лезем внутрь ----
        if (push && mobile && state != State.RETREAT) {
            if (reloading && inCoverOrNear()) { setCrouch(AiConfig.crouch); npc.getNavigation().stop(); STATES.put(npc, State.HIDE); return; }
            setCrouch(false);
            if (--repath <= 0) {
                repath = 10;
                Vec3 goal = sees ? flankPoint(t, dist) : (lastTargetPos != null ? lastTargetPos : t.position());
                npc.getNavigation().moveTo(goal.x, goal.y, goal.z, dist > 10 ? 1.2 : 1.0);
            }
            if (sees && dist < 4.5) strafe(0f);
            fire(t, sees, dist);
            state = State.MOVING; STATES.put(npc, State.MOVING);
            return;
        }

        // ---- осторожный бой: держим дистанцию, отходим лицом к врагу, контратакуем вблизи ----
        if (mobile && state == State.ENGAGE && sees) {
            double keep = AiConfig.cautiousDist;
            if (dist < keep * 0.55) {
                Vec3 away = npc.position().subtract(t.position()).multiply(1, 0, 1).normalize();
                Vec3 side = new Vec3(-away.z, 0, away.x).scale(strafeDir * 0.6);
                Vec3 to = npc.position().add(away.add(side).normalize().scale(5));
                npc.getNavigation().moveTo(to.x, to.y, to.z, 1.05);
                if (dist < 5) { seeTime = Math.max(seeTime, (int) (AiConfig.reaction * 20)); pause = Math.min(pause, 3); } // вблизи — контратака без раздумий
                fire(t, true, dist);
                STATES.put(npc, state);
                return;
            }
        }

        switch (state) {
            case ENGAGE -> {
                setCrouch(AiConfig.crouch && dist > 14 && !reloading && seeTime > 0);
                if (mobile) {
                    if (AiConfig.cover && now >= nextReposition) {
                        nextReposition = now + (long) (AiConfig.reposition * 20 * (0.7 + r.nextFloat() * 0.6));
                        // пока союзник перебегает или перезаряжается — сначала прикрыть его огнём
                        if (!(AiConfig.coverAllies && allyNeedsCover() && sees)) {
                            BlockPos p = findCover(t, 2, 12, false);
                            if (p != null) { coverPos = p; go(State.MOVING); moveTo(p, 1.25); break; }
                        }
                    }
                    if (!sees || dist > Math.min(AiConfig.range, AiConfig.cautiousDist * 1.4)) npc.getNavigation().moveTo(t, 0.9);
                    else if (dist < 6) strafe(-0.4f);
                    else if (!npc.isCrouching()) strafe(0f);
                    else npc.getNavigation().stop();
                }
                fire(t, sees, dist);
            }
            case MOVING -> {
                setCrouch(false);
                if (coverPos == null || stateTime > 120) { go(State.ENGAGE); break; }
                if (npc.blockPosition().closerThan(coverPos, 1.2) || npc.getNavigation().isDone()) {
                    npc.getNavigation().stop(); go(AiConfig.crouch ? State.HIDE : State.PEEK);
                } else if (stateTime % 20 == 0) moveTo(coverPos, 1.25);
                // на бегу стреляют редко и неточно
                if (dist < 18) fire(t, sees, dist);
            }
            case HIDE -> {
                setCrouch(true);
                npc.getNavigation().stop();
                int hide = (int) (AiConfig.hideTime * 20 * (0.6 + r.nextFloat() * 0.8) * (1 + suppress));
                if (reloading) hide = Math.max(hide, npc.reloadLeft + 5);
                if (stateTime > hide) go(State.PEEK);
            }
            case PEEK -> {
                // выглянуть: встать (или остаться присевшим, если цель видна и так)
                npc.getNavigation().stop();
                boolean seesCrouched = sees && npc.isCrouching();
                setCrouch(AiConfig.crouch && seesCrouched && r.nextInt(3) > 0);
                fire(t, sees, dist);
                int peek = 30 + (int) (AiConfig.burst * 4);
                if (reloading || stateTime > peek * (AiConfig.coverAllies && allyNeedsCover() ? 2 : 1) || suppress > 0.7f) {
                    go(AiConfig.crouch ? State.HIDE : State.ENGAGE);
                }
                if (now >= nextReposition && !(AiConfig.coverAllies && allyNeedsCover())) { go(State.ENGAGE); }
                if (lostTime > 60) go(State.ENGAGE);
            }
            case RETREAT -> {
                setCrouch(false);
                if (coverPos == null || npc.getNavigation().isDone() || stateTime > 160) { go(State.HIDE); }
                if (dist < 10) fire(t, sees, dist);
            }
        }
        STATES.put(npc, state);
    }

    void go(State s) { state = s; stateTime = 0; }

    boolean inCover() { return coverPos != null && npc.blockPosition().closerThan(coverPos, 2.0); }

    void moveTo(BlockPos p, double speed) {
        npc.getNavigation().moveTo(p.getX() + 0.5, p.getY(), p.getZ() + 0.5, speed);
    }

    void strafe(float forward) {
        if (--strafeT <= 0) { strafeT = 20 + npc.getRandom().nextInt(40); strafeDir = npc.getRandom().nextBoolean() ? 1 : -1; }
        npc.getNavigation().stop();
        npc.getMoveControl().strafe(forward, 0.45f * strafeDir);
    }

    void setCrouch(boolean c) {
        Pose want = c ? Pose.CROUCHING : Pose.STANDING;
        if (npc.getPose() != want) npc.setPose(want);
    }

    /** союзник рядом перебегает, перезаряжается или прячется — его надо прикрыть */
    boolean allyNeedsCover() {
        for (NpcEntity o : npc.level().getEntitiesOfClass(NpcEntity.class, npc.getBoundingBox().inflate(16), e -> e != npc && e.isAlive())) {
            if (!npc.isFriend(o)) continue;
            State s = STATES.get(o);
            if (s == State.MOVING || s == State.RETREAT || o.reloadLeft > 0) return true;
        }
        return false;
    }

    // ------------------------------------------------------------------ стрельба

    void fire(LivingEntity t, boolean sees, double dist) {
        if (!sees || dist > AiConfig.range) { shots = 0; return; }
        if (seeTime < AiConfig.reaction * 20) return;
        if (npc.reloadLeft > 0) return;
        if (pause > 0) { pause--; recoil = Math.max(0, recoil - 2); return; }

        // упреждение по движущейся цели
        Vec3 vel = t.getDeltaMovement();
        double flight = dist / 60.0; // примерная скорость пули ~60 блоков/тик*… берём грубо
        double leadK = AiConfig.lead / 100.0 * flight * 20.0;
        Vec3 aim = new Vec3(t.getX() + vel.x * leadK, t.getY(0.6), t.getZ() + vel.z * leadK);
        double dx = aim.x - npc.getX(), dz = aim.z - npc.getZ(), dy = aim.y - npc.getEyeY();
        float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);

        // разброс: меткость, дистанция, движение своё и цели, поза, подавление, отдача
        float base = (100f - AiConfig.accuracy) / 100f * 4.0f + 0.3f;
        float spread = base * (1f + (float) dist / 35f);
        if (npc.getDeltaMovement().horizontalDistanceSqr() > 0.003) spread *= 1.7f;
        if (vel.horizontalDistanceSqr() > 0.01) spread *= 1.25f;
        if (npc.isCrouching()) spread *= 0.7f;
        spread *= 1f + suppress * 1.5f;
        spread *= 1f + recoil * 0.12f;
        spread *= Math.max(0.6f, 1.4f - Math.min(seeTime, 60) / 60f * 0.8f); // прицеливается со временем
        RandomSource r = npc.getRandom();
        yaw += (float) r.nextGaussian() * spread;
        pitch += (float) r.nextGaussian() * spread * 0.8f - recoil * 0.15f;

        npc.setYRot(yaw); npc.yBodyRot = yaw; npc.yHeadRot = yaw;
        int res = TaczBridge.shoot(npc, pitch, yaw);
        if (res == TaczBridge.OK) {
            shots++; recoil++;
            int len = Math.max(1, Math.round(AiConfig.burst * (0.6f + r.nextFloat() * 0.8f)));
            if (shots >= len) {
                shots = 0; recoil = 0;
                pause = (int) (AiConfig.burstPause * 20 * (0.6f + r.nextFloat() * 0.8f) * (dist > 25 ? 1.5f : 1f));
            }
        } else if (res == TaczBridge.NOT_DRAW) TaczBridge.draw(npc);
        else if (res == TaczBridge.NEED_BOLT) TaczBridge.bolt(npc);
        else if (res == TaczBridge.NO_AMMO) {
            npc.reloadLeft = 50; shots = 0; recoil = 0;
            if (AiConfig.cover && !npc.stationary && state != State.HIDE) {
                if (inCover()) go(State.HIDE);
                else { BlockPos p = findCover(t, 1, 8, false); if (p != null) { coverPos = p; go(State.MOVING); moveTo(p, 1.3); } }
            }
        }
    }

    // ------------------------------------------------------------------ оценка обстановки

    /** Считает союзников и врагов рядом; решает: штурм или осторожный бой. */
    void assess(LivingEntity t) {
        double r = AiConfig.squadRadius;
        java.util.List<NpcEntity> allies = npc.level().getEntitiesOfClass(NpcEntity.class, npc.getBoundingBox().inflate(r),
                e -> e != npc && e.isAlive() && npc.isFriend(e) && TaczBridge.holdsGun(e));
        allies.removeIf(e -> e.getTarget() == null && !e.isAggressive() && e.distanceToSqr(npc) > 100);
        squadSize = allies.size() + 1;
        // место в отряде задаёт свой фланг
        int idx = 0;
        for (NpcEntity a : allies) if (a.getId() < npc.getId()) idx++;
        squadIndex = idx;
        int enemies = 0;
        for (LivingEntity e : npc.level().getEntitiesOfClass(LivingEntity.class, t.getBoundingBox().inflate(10),
                e -> e.isAlive() && (e == t || npc.isEnemy(e)))) enemies++;
        boolean was = push;
        push = AiConfig.assault && squadSize >= AiConfig.pushMin && squadSize > enemies;
        if (push != was) { repath = 0; if (!push) go(State.ENGAGE); }
    }

    boolean inCoverOrNear() { return inCover() || npc.isCrouching(); }

    /** точка подхода: каждый боец отряда заходит под своим углом */
    Vec3 flankPoint(LivingEntity t, double dist) {
        if (dist < 7) return t.position();
        double[] angles = {0, 65, -65, 120, -120, 170};
        double a = Math.toRadians(angles[squadIndex % angles.length]);
        Vec3 from = npc.position().subtract(t.position()).multiply(1, 0, 1).normalize();
        Vec3 dir = new Vec3(from.x * Math.cos(a) - from.z * Math.sin(a), 0, from.x * Math.sin(a) + from.z * Math.cos(a));
        double rad = Math.max(4, Math.min(dist - 4, 8));
        return t.position().add(dir.scale(rad));
    }

    // ------------------------------------------------------------------ поиск укрытия

    /**
     * Ищет точку, где сидя цель не видно (между нами препятствие), а стоя — видно,
     * чтобы можно было выглядывать. far=true — подальше от цели (отход).
     */
    BlockPos findCover(LivingEntity t, int minR, int maxR, boolean far) {
        Level lv = npc.level();
        RandomSource r = npc.getRandom();
        Vec3 te = t.getEyePosition();
        BlockPos best = null; double bestScore = -1e9;
        for (int i = 0; i < 48; i++) {
            double ang = r.nextDouble() * Math.PI * 2, rad = minR + r.nextDouble() * (maxR - minR);
            int x = Mth.floor(npc.getX() + Math.cos(ang) * rad), z = Mth.floor(npc.getZ() + Math.sin(ang) * rad);
            BlockPos p = ground(lv, x, npc.getBlockY(), z);
            if (p == null) continue;
            Vec3 low = new Vec3(p.getX() + 0.5, p.getY() + 0.9, p.getZ() + 0.5);
            Vec3 high = new Vec3(p.getX() + 0.5, p.getY() + 1.6, p.getZ() + 0.5);
            boolean hiddenLow = blocked(lv, low, te);
            if (!hiddenLow) continue;
            // укрытие должно быть рядом со стороны цели (а не случайная гора вдали)
            Vec3 toT = te.subtract(low).normalize();
            if (!blocked(lv, low, low.add(toT.scale(2.2)))) continue;
            boolean seesHigh = !blocked(lv, high, te);
            double dT = Math.sqrt(p.distToCenterSqr(t.position()));
            double dMe = Math.sqrt(p.distToCenterSqr(npc.position()));
            double score = (seesHigh ? 6 : (far ? 4 : -2)) - dMe * 0.5;
            score += far ? dT * 0.4 : -Math.abs(dT - Math.min(AiConfig.range * 0.6, 22)) * 0.15;
            // не толпиться с союзниками
            for (NpcEntity o : lv.getEntitiesOfClass(NpcEntity.class, new net.minecraft.world.phys.AABB(p).inflate(2.5), e -> e != npc)) score -= 4;
            if (score > bestScore) { bestScore = score; best = p; }
        }
        return best;
    }

    static boolean blocked(Level lv, Vec3 a, Vec3 b) {
        return lv.clip(new ClipContext(a, b, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, null)).getType() != HitResult.Type.MISS;
    }

    /** ближайшая точка, где можно стоять: твёрдо под ногами и два блока воздуха */
    static BlockPos ground(Level lv, int x, int y, int z) {
        for (int dy = 3; dy >= -4; dy--) {
            BlockPos p = new BlockPos(x, y + dy, z);
            if (lv.getBlockState(p.below()).isSolidRender(lv, p.below())
                    && lv.getBlockState(p).getCollisionShape(lv, p).isEmpty()
                    && lv.getBlockState(p.above()).getCollisionShape(lv, p.above()).isEmpty()
                    && lv.getFluidState(p).isEmpty()) return p;
        }
        return null;
    }

    static double sq(double v) { return v * v; }
}
