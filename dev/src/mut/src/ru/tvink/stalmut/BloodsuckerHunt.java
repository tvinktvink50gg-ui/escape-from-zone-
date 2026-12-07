package ru.tvink.stalmut;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.EnumSet;

/**
 * Кровосос — засадный хищник.
 * STALK: невидимым подкрадывается к цели, в темноте быстрее; маршрут пересчитывается раз в 10 тиков.
 * LEAP: с 3–7 блоков резкий прыжок на цель, удар при касании (проверка раз в 2 тика).
 * RETREAT: после удара отпрыгивает назад и отходит на 6–8 блоков, затем снова STALK.
 */
@Mod.EventBusSubscriber(modid = "stalmut")
public class BloodsuckerHunt extends MutantBrain {
    static final int STALK = 1, LEAP = 2, RETREAT = 3;
    private int leapCd = 40;
    private boolean struck;
    private double rx, rz;

    public BloodsuckerHunt(Mutant m) { super(m); setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK, Flag.JUMP)); }

    @SubscribeEvent
    public static void onJoin(EntityJoinLevelEvent e) {
        if (!e.getLevel().isClientSide() && e.getEntity() instanceof Mutant m && m.kind() == Kind.BLOODSUCKER) attach(m, 0, new BloodsuckerHunt(m), BloodsuckerHunt.class);
    }

    @Override public boolean canUse() {
        if (((mob.tickCount + mob.getId()) % 10) != 0) return false;
        LivingEntity tg = mob.getTarget();
        return tg != null && tg.isAlive();
    }
    @Override public boolean canContinueToUse() { LivingEntity tg = mob.getTarget(); return state != 0 && tg != null && tg.isAlive(); }
    @Override public void start() { age = 0; setState(STALK); }
    @Override public void stop() { state = 0; mob.getNavigation().stop(); }

    @Override protected void onEnter(int s) {
        switch (s) {
            case LEAP -> {
                struck = false;
                mob.getNavigation().stop();
                mob.setDeltaMovement(dx * 1.05, 0.42, dz * 1.05);
                mob.hasImpulse = true;
                face(dx, dz);
                mob.playSound(SoundEvents.WARDEN_ROAR, 0.6f, 1.6f);
                burst(ParticleTypes.SMOKE, 6, 0.3, 0.3, 0.02);
            }
            case RETREAT -> {
                mob.setDeltaMovement(-dx * 0.7, 0.35, -dz * 0.7);
                mob.hasImpulse = true;
                double r = 6 + mob.getRandom().nextDouble() * 2;
                rx = mob.getX() - dx * r; rz = mob.getZ() - dz * r;
                burst(ParticleTypes.SMOKE, 4, 0.5, 0.25, 0.02);
                leapCd = 50 + mob.getRandom().nextInt(30);
            }
            default -> {}
        }
    }

    @Override protected void tickState(LivingEntity tg) {
        if (tg == null) { state = 0; return; }
        if (leapCd > 0) leapCd--;
        switch (state) {
            case STALK -> {
                if (every(10)) {
                    double sp = light <= 7 ? 1.25 : 0.95;               // в темноте — быстрее
                    mob.getNavigation().moveTo(tg, sp);
                }
                if (every(2)) mob.getLookControl().setLookAt(tg, 30, 30);
                if (leapCd == 0 && sees && mob.onGround() && dist2 > 9 && dist2 < 49) { aimNow(tg); setState(LEAP); }
            }
            case LEAP -> {
                if (!struck && (t & 1) == 0) {
                    aimNow(tg);
                    if (dist2 < 3.6) {
                        mob.swing(InteractionHand.MAIN_HAND);           // анимация атаки
                        mob.doHurtTarget(tg);
                        struck = true;
                        burst(ParticleTypes.DAMAGE_INDICATOR, 4, 1.0, 0.2, 0.1);
                        setState(RETREAT);
                        return;
                    }
                }
                if (t > 6 && mob.onGround()) setState(STALK);         // промах: приземлился
                if (t > 30) setState(STALK);
            }
            case RETREAT -> {
                if (t == 6) mob.getNavigation().moveTo(rx, mob.getY(), rz, 1.3);
                if (t > 40 || (t > 8 && mob.getNavigation().isDone())) setState(STALK);
            }
            default -> state = 0;
        }
    }
}
