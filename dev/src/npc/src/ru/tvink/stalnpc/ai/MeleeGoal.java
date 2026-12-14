package ru.tvink.stalnpc.ai;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

/**
 * Рукопашная (НПС без огнестрела) — ванильная, но на поводке: за цель за границей своей территории не бегает,
 * а сам дальше границы (зона + AiConfig.leashChase) не уходит — разворачивается обратно (это делает PatrolGoal).
 */
public class MeleeGoal extends MeleeAttackGoal {
    private final PathfinderMob self;
    private Zone zone;
    private long zoneAt = -1000;

    public MeleeGoal(PathfinderMob mob, double speed, boolean follow) { super(mob, speed, follow); self = mob; }

    private boolean leashOk() {
        if (!(self instanceof NpcEntity n)) return true;
        long t = self.level().getGameTime();
        if (t - zoneAt >= 40) { zoneAt = t; AiConfig.ensure(); zone = ZoneData.forNpc(n); }
        if (zone == null) return true;
        LivingEntity tg = self.getTarget();
        double lim = zone.limit() + 2;
        return zone.inside(self.position(), lim) && (tg == null || zone.inside(tg.position(), lim));
    }

    @Override public boolean canUse() { return super.canUse() && leashOk(); }
    @Override public boolean canContinueToUse() { return super.canContinueToUse() && leashOk(); }
}
