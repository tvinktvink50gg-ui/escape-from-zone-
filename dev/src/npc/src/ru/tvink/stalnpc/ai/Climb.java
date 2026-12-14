package ru.tvink.stalnpc.ai;

import net.minecraft.world.entity.PathfinderMob;

/**
 * Лазанье. Шаг и прыжок на блок — ванильные (как у игрока: ступеньки, полублоки, тропинки — шагом; полный блок — прыжком
 * по маршруту). Лишних прыжков нет. Добавлено только: в лестнице или лиане, если маршрут ведёт вверх, — лезть вверх.
 */
public final class Climb {
    private Climb() {}

    public static void assist(PathfinderMob m) {
        if (!m.onClimbable() || m.getNavigation().isDone()) return;
        var path = m.getNavigation().getPath();
        if (path != null && !path.isDone() && path.getNextNodePos().getY() > m.getY() + 0.3)
            m.setDeltaMovement(m.getDeltaMovement().x * 0.5, 0.2, m.getDeltaMovement().z * 0.5);
    }
}
