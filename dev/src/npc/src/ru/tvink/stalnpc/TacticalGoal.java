package ru.tvink.stalnpc;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import ru.tvink.stalnpc.ai.Brain;

import java.util.EnumSet;

/**
 * Точка входа тактического ИИ в систему целей Minecraft.
 * NpcEntity.rebuildGoals() создаёт эту цель вместо старой GunGoal (патч байткода, см. swap/Swap.java),
 * а вся логика — в пакете ai: Perception → Blackboard → Brain (Utility AI) → Actions → Nav / Gunner.
 */
public class TacticalGoal extends Goal {
    final NpcEntity npc;
    final Brain brain;

    public TacticalGoal(NpcEntity npc) {
        this.npc = npc;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        AiConfig.ensure();
        ru.tvink.stalnpc.ai.GoalFix.safeNav(npc);                         // до настройки дверей — навигация с обходом аномалий
        // дальность выбора цели (FOLLOW_RANGE) была 32 — врага в 33–40 блоках НПС не замечали вовсе, хоть дальность боя 40
        var fr = npc.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.FOLLOW_RANGE);
        if (fr != null && fr.getBaseValue() < AiConfig.range + 8) fr.setBaseValue(AiConfig.range + 8);
        brain = new Brain(npc);
        ru.tvink.stalnpc.ai.GoalFix.hostileTargets(npc);
        ru.tvink.stalnpc.ai.GoalFix.unlockStale(npc);
        if (AiConfig.doors && npc.getNavigation() instanceof net.minecraft.world.entity.ai.navigation.GroundPathNavigation g) {
            g.setCanOpenDoors(true);                                   // двери — чтобы не застревать в домах
            try {
                net.minecraft.world.entity.ai.goal.GoalSelector gs = net.minecraftforge.fml.util.ObfuscationReflectionHelper
                        .getPrivateValue(net.minecraft.world.entity.Mob.class, npc, "f_21345_");
                if (gs != null) gs.addGoal(1, new net.minecraft.world.entity.ai.goal.OpenDoorGoal(npc, true));
            } catch (Exception ignored) {}
        }
    }

    boolean valid() {
        LivingEntity t = npc.getTarget();
        double r = Math.max(AiConfig.range + 8, AiConfig.pursuit);
        return t != null && t.isAlive() && TaczBridge.holdsGun(npc) && npc.distanceToSqr(t) < r * r;
    }

    @Override public boolean canUse() { AiConfig.ensure(); return valid(); }
    @Override public boolean canContinueToUse() { return valid() || (npc.getTarget() != null && brain.bb.lostTicks < 400 && TaczBridge.holdsGun(npc)); }
    @Override public boolean requiresUpdateEveryTick() { return true; }
    @Override public void start() { brain.start(); }
    @Override public void stop() { brain.stop(); }
    @Override public void tick() { brain.tick(); }
}
