package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * Лазить «как Стив»:
 *  • шаг на полный блок без остановки (maxUpStep = 1 — как автопрыжок у игрока);
 *  • упёрся в блок по пути — подпрыгнуть (если над ним есть место);
 *  • лестницы и лианы: стоит в них и путь ведёт вверх — лезть вверх.
 */
public final class Climb {
    private Climb() {}

    public static void setup(PathfinderMob m) {
        if (m.maxUpStep() < 1.0f) m.setMaxUpStep(1.0f);
    }

    public static void assist(PathfinderMob m) {
        setup(m);
        if (m.getNavigation().isDone()) return;
        var path = m.getNavigation().getPath();
        if (m.onClimbable()) {                                                // лестница: путь выше нас — лезем
            if (path != null && !path.isDone() && path.getNextNodePos().getY() > m.getY() + 0.3)
                m.setDeltaMovement(m.getDeltaMovement().x * 0.5, 0.2, m.getDeltaMovement().z * 0.5);
            return;
        }
        if (m.horizontalCollision && m.onGround()) {
            Vec3 look = Vec3.directionFromRotation(0, m.getYRot());
            BlockPos front = BlockPos.containing(m.getX() + look.x * 0.8, m.getY() + 0.5, m.getZ() + look.z * 0.8);
            BlockState above1 = m.level().getBlockState(front.above()), above2 = m.level().getBlockState(front.above(2));
            boolean room = above1.getCollisionShape(m.level(), front.above()).isEmpty() && above2.getCollisionShape(m.level(), front.above(2)).isEmpty();
            if (room) m.getJumpControl().jump();
        }
    }
}
