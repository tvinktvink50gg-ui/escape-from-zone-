package ru.tvink.stalnpc.ai;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;

/** Ответ на ранение — с той же памятью, что и SenseTargetGoal (патч Swap2). */
public class SenseHurtGoal extends HurtByTargetGoal {
    public SenseHurtGoal(PathfinderMob mob, Class<?>... ignore) { super(mob, ignore); }

    @Override public boolean canContinueToUse() {
        LivingEntity t = mob.getTarget();
        if (t == null) t = targetMob;
        return t != null && Sense.keep(mob, t);
    }
}
