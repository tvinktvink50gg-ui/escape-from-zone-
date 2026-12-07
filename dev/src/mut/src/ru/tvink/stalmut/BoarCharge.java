package ru.tvink.stalmut;

import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.EnumSet;
import java.util.List;

/**
 * Таран кабана (оптимизированный): замирает и роет землю, разгоняется по прямой,
 * сбивает всех на пути; врезавшись в стену — оглушён.
 * Скан попаданий — раз в 2 тика расширенным по скорости боксом, частицы — только на событиях.
 */
@Mod.EventBusSubscriber(modid = "stalmut")
public class BoarCharge extends MutantBrain {
    static final int WINDUP = 1, RUN = 2, STUN = 3;
    static final int WINDUP_T = 18, MAX_RUN = 45, STUN_T = 35;
    private int cooldown = 60;
    private double speed, passX, passZ;
    private boolean committed, passed;
    private final java.util.ArrayList<LivingEntity> hit = new java.util.ArrayList<>(4);

    public BoarCharge(Mutant boar) { super(boar); setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK)); }

    @SubscribeEvent
    public static void onJoin(EntityJoinLevelEvent e) {
        if (!e.getLevel().isClientSide() && e.getEntity() instanceof Mutant m && m.kind() == Kind.BOAR) attach(m, 0, new BoarCharge(m), BoarCharge.class);
    }

    @Override public boolean canUse() {
        if (cooldown > 0) { cooldown--; return false; }
        if (((mob.tickCount + mob.getId()) & 7) != 0) return false;          // проверка раз в 8 тиков
        LivingEntity tg = mob.getTarget();
        if (tg == null || !tg.isAlive() || !mob.onGround() || mob.getRandom().nextInt(3) != 0) return false;
        double d = mob.distanceToSqr(tg);
        if (d < 16 || d > 484 || Math.abs(tg.getY() - mob.getY()) >= 3) return false;
        return mob.getSensing().hasLineOfSight(tg);                          // raycast — последним
    }

    @Override public boolean canContinueToUse() { return state != 0; }
    @Override public boolean isInterruptable() { return false; }
    @Override public void start() { hit.clear(); mob.getNavigation().stop(); setState(WINDUP); }
    @Override public void stop() { state = 0; speed = 0; cooldown = 80 + mob.getRandom().nextInt(60); }

    @Override protected void onEnter(int s) {
        switch (s) {
            case WINDUP -> {
                mob.playSound(SoundEvents.HOGLIN_ANGRY, 1.4f, 0.8f);
                burst(new BlockParticleOption(ParticleTypes.BLOCK, mob.getBlockStateOn()), 6, 0.1, 0.3, 0.1);
            }
            case RUN -> {
                speed = 0.15; committed = false; passed = false;
                mob.playSound(SoundEvents.RAVAGER_ROAR, 0.9f, 1.5f);
                burst(new BlockParticleOption(ParticleTypes.BLOCK, mob.getBlockStateOn()), 8, 0.1, 0.4, 0.15);
            }
            case STUN -> {
                mob.level().playSound(null, mob.getX(), mob.getY(), mob.getZ(), SoundEvents.ZOMBIE_ATTACK_IRON_DOOR, SoundSource.HOSTILE, 1.0f, 0.6f);
                burst(ParticleTypes.CRIT, 8, mob.getBbHeight(), 0.3, 0.1);
            }
        }
    }

    @Override protected void tickState(LivingEntity tg) {
        switch (state) {
            case WINDUP -> {
                mob.setDeltaMovement(0, mob.getDeltaMovement().y, 0);
                if (tg != null) { mob.getLookControl().setLookAt(tg, 60, 60); if (every(4)) aimNow(tg); face(dx, dz); }
                if (t % 6 == 0) mob.playSound(SoundEvents.HOGLIN_STEP, 0.9f, 0.7f);
                if (t >= WINDUP_T) { if (tg == null) { state = 0; return; } aimNow(tg); setState(RUN); }
            }
            case RUN -> run(tg);
            case STUN -> { mob.setDeltaMovement(0, mob.getDeltaMovement().y, 0); if (t >= STUN_T) state = 0; }
        }
    }

    private void run(LivingEntity tg) {
        speed = Math.min(0.85, speed + 0.06);
        if (tg != null && tg.isAlive() && !passed) {
            double x = tg.getX() - mob.getX(), z = tg.getZ() - mob.getZ(), d = Math.sqrt(x * x + z * z);
            if (d > 3.2 && !committed) {                       // доворот не больше 8° за тик
                double want = Math.atan2(z, x), cur = Math.atan2(dz, dx);
                cur += Mth.clamp(Mth.wrapDegrees((want - cur) * Mth.RAD_TO_DEG) * Mth.DEG_TO_RAD, -0.14, 0.14);
                dx = Math.cos(cur); dz = Math.sin(cur);
            } else committed = true;
            if (x * dx + z * dz < 0) { passed = true; passX = mob.getX(); passZ = mob.getZ(); }
        }
        if (passed) {
            double ox = mob.getX() - passX, oz = mob.getZ() - passZ, over = ox * ox + oz * oz;
            if (over > 12.25) speed *= 0.75;
            if (over > 25) { state = 0; return; }
        }
        face(dx, dz);
        mob.setDeltaMovement(dx * speed, mob.getDeltaMovement().y, dz * speed);
        if (t % 4 == 0) mob.playSound(SoundEvents.HOGLIN_STEP, 1.0f, 1.2f);
        // удар: скан раз в 2 тика, бокс вытянут на путь за 2 тика
        if ((t & 1) == 0) {
            double ex = dx * speed * 2, ez = dz * speed * 2;
            AABB box = mob.getBoundingBox().inflate(0.35).expandTowards(ex, 0, ez);
            List<LivingEntity> victims = mob.level().getEntitiesOfClass(LivingEntity.class, box, e -> e != mob && e.isAlive());
            for (int i = 0; i < victims.size(); i++) {
                LivingEntity v = victims.get(i);
                if (hit.contains(v)) continue;
                hit.add(v);
                float power = (float) (speed / 0.85);
                if (v.hurt(mob.damageSources().mobAttack(mob), (float) (mob.kind().dmg * (1.0 + power)))) {
                    double kb = (1.2 + 1.8 * power) * (1.0 - v.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE) * 0.6);
                    v.setDeltaMovement(v.getDeltaMovement().add(dx * kb, 0.35 + 0.35 * power, dz * kb));
                    v.hurtMarked = true;
                    if (v instanceof ServerPlayer sp) sp.connection.send(new net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket(sp));
                }
                mob.level().playSound(null, v.getX(), v.getY(), v.getZ(), SoundEvents.PLAYER_ATTACK_KNOCKBACK, SoundSource.HOSTILE, 1.3f, 0.7f);
                if (mob.level() instanceof ServerLevel lv) lv.sendParticles(ParticleTypes.DAMAGE_INDICATOR, v.getX(), v.getY() + v.getBbHeight() * 0.6, v.getZ(), 4, 0.2, 0.2, 0.2, 0.1);
                if (v == tg) { speed *= 0.3; state = 0; return; }
            }
        }
        if (mob.horizontalCollision && t > 3) { if (speed > 0.45) setState(STUN); else state = 0; return; }
        if (t >= MAX_RUN) state = 0;
    }
}
