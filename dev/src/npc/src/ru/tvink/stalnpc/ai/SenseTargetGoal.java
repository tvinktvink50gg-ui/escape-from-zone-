package ru.tvink.stalnpc.ai;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;

import java.util.function.Predicate;

/** Выбор врага с постепенным обнаружением и памятью (вместо ванильной NearestAttackableTargetGoal, патч Swap2). */
public class SenseTargetGoal<T extends LivingEntity> extends NearestAttackableTargetGoal<T> {
    public SenseTargetGoal(Mob mob, Class<T> type, int interval, boolean mustSee, boolean mustReach, Predicate<LivingEntity> p) {
        super(mob, type, interval, mustSee, mustReach, p);
    }

    @Override public boolean canUse() {
        if (!super.canUse()) return false;
        return Sense.notice(mob, target);
    }

    @Override public boolean canContinueToUse() {
        LivingEntity t = mob.getTarget();
        if (t == null) t = targetMob;
        return t != null && Sense.keep(mob, t);
    }
}
