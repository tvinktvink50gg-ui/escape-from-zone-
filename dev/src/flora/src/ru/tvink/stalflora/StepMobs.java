package ru.tvink.stalflora;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * НПС и мутанты ходят по сглаженной земле как игрок, не подпрыгивая на каждом бугорке:
 * шаг 0.95 блока. На полный блок (1.0) по-прежнему нужно прыгать.
 */
@Mod.EventBusSubscriber(modid = "stalflora")
public final class StepMobs {
    public static final float STEP = 0.95f;
    private StepMobs() {}

    @SubscribeEvent
    public static void join(EntityJoinLevelEvent e) {
        Entity en = e.getEntity();
        if (en instanceof Mob m && applies(m)) m.setMaxUpStep(STEP);
    }

    /**
     * Отменяет лишние прыжки: если препятствие впереди можно перешагнуть (≤ 0.95),
     * прыгать не нужно. На полный блок прыжок остаётся.
     */
    @SubscribeEvent
    public static void jump(LivingEvent.LivingJumpEvent e) {
        if (!(e.getEntity() instanceof Mob m) || !applies(m) || m.isInWater() || m.isInLava() || m.onClimbable()) return;
        if (m.maxUpStep() < STEP) m.setMaxUpStep(STEP);
        Vec3 v = m.getDeltaMovement();
        Vec3 dir = new Vec3(v.x, 0, v.z);
        if (dir.lengthSqr() < 1.0e-4) dir = Vec3.directionFromRotation(0, m.getYRot());
        dir = new Vec3(dir.x, 0, dir.z).normalize().scale(0.5);
        AABB box = m.getBoundingBox();
        boolean blocked = !m.level().noCollision(m, box.move(dir.x, 0.0, dir.z));
        if (!blocked) { m.setDeltaMovement(v.x, Math.min(v.y, 0.0), v.z); return; }   // впереди ровно — не прыгать
        boolean stepOk = m.level().noCollision(m, box.move(dir.x, STEP + 0.01, dir.z));
        if (stepOk) m.setDeltaMovement(v.x, Math.min(v.y, 0.0), v.z);                  // можно перешагнуть
    }

    static boolean applies(Mob m) {
        String n = m.getClass().getName();
        return n.startsWith("ru.tvink.stalnpc.") || n.startsWith("ru.tvink.stalmut.");
    }
}
