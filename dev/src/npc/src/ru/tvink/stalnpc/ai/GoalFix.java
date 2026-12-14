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

    /** своя навигация с обходом аномалий (один раз на сущность) */
    public static void safeNav(Mob m) {
        if (m.getNavigation() instanceof SafeNav || m.level().isClientSide) return;
        try {
            var old = m.getNavigation().getNodeEvaluator();               // перенести настройки старой навигации (плавать, двери)
            SafeNav nav = new SafeNav(m, m.level());
            nav.setCanFloat(old.canFloat());
            nav.setCanOpenDoors(old.canOpenDoors());
            nav.setCanPassDoors(true);
            ObfuscationReflectionHelper.setPrivateValue(Mob.class, m, nav, "f_21344_");
            m.setPathfindingMalus(net.minecraft.world.level.pathfinder.BlockPathTypes.DAMAGE_OTHER, 16f);
        } catch (Exception e) { Log.info("[ИИ] SafeNav: " + e); }
    }

    /** сами бьются с мутантами/враждебными мобами и с НПС враждебных фракций (обнаружение и память — как у прочих целей) */
    public static void hostileTargets(ru.tvink.stalnpc.NpcEntity n) {
        try {
            GoalSelector ts = ObfuscationReflectionHelper.getPrivateValue(Mob.class, n, "f_21346_");
            if (ts == null) return;
            ts.addGoal(3, new SenseTargetGoal<>(n, Mob.class, 10, true, false, e -> {
                if (e == n || !e.isAlive()) return false;
                if (e instanceof ru.tvink.stalnpc.NpcEntity o) return ru.tvink.stalnpc.AiConfig.fightFactions && n.isEnemy(o);
                return ru.tvink.stalnpc.AiConfig.fightMutants && e instanceof net.minecraft.world.entity.monster.Enemy;
            }));
        } catch (Exception e) { Log.info("[ИИ] hostileTargets: " + e); }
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
