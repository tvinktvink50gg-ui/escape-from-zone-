package ru.tvink.stalnpc.ai;

import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.GoalSelector;
import net.minecraft.world.entity.ai.goal.WrappedGoal;
import net.minecraftforge.fml.util.ObfuscationReflectionHelper;

import java.util.Map;
import java.util.Set;

/**
 * NpcEntity.rebuildGoals (при смене настроек: отряд, режим…) убирает все цели через removeAllGoals — а ванильный
 * GoalSelector при этом НЕ останавливает работающие цели и оставляет их «занимающими» флаги (MOVE, LOOK, TARGET).
 * Новая цель той же или более низкой важности не может их перебить: НПС стоял, пока бой (TacticalGoal, важность 1)
 * не вытеснял старую цель. Здесь — остановить и убрать такие «осиротевшие» цели. Вызывается из конструкторов
 * TacticalGoal и PatrolGoal (их создаёт rebuildGoals сразу после очистки).
 */
public final class GoalFix {
    private GoalFix() {}

    public static void unlockStale(Mob m) {
        try {
            clean(ObfuscationReflectionHelper.getPrivateValue(Mob.class, m, "f_21345_"));
            clean(ObfuscationReflectionHelper.getPrivateValue(Mob.class, m, "f_21346_"));
        } catch (Exception e) {
            Log.info("[ИИ] GoalFix: " + e);
        }
    }

    private static void clean(GoalSelector gs) {
        if (gs == null) return;
        Map<?, WrappedGoal> locked = ObfuscationReflectionHelper.getPrivateValue(GoalSelector.class, gs, "f_25344_");
        Set<WrappedGoal> avail = gs.getAvailableGoals();
        if (locked == null) return;
        locked.values().removeIf(w -> {
            if (avail.contains(w)) return false;
            if (w.isRunning()) w.stop();
            return true;
        });
    }
}
