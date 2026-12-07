package ru.tvink.stalmut;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.GoalSelector;
import net.minecraftforge.fml.util.ObfuscationReflectionHelper;

/**
 * Шаблон ИИ мутанта с упором на производительность.
 * Правила, которые соблюдает каждый наследник:
 *  - тяжёлое (поиск цели, raycast, свет, сканы AABB) — только по таймерам {@link #every(int)}, результаты кэшируются;
 *  - частицы — только на смене состояния, 3–8 штук ({@link #burst});
 *  - никаких new Vec3 / BlockPos / стримов в тике: векторы — в полях double, позиция — общий MutableBlockPos;
 *  - никаких динамических источников света: глаза светятся emissive-текстурой рендера.
 */
public abstract class MutantBrain extends Goal {
    protected final Mutant mob;
    protected int state, t, age;
    /** кэш: расстояние² до цели, видимость, освещённость — обновляются по таймерам */
    protected double dist2 = Double.MAX_VALUE;
    protected boolean sees;
    protected int light = 15;
    protected double dx, dz;            // направление на цель (единичное, по горизонтали)
    protected final BlockPos.MutableBlockPos mpos = new BlockPos.MutableBlockPos();
    private final int offset;

    protected MutantBrain(Mutant mob) {
        this.mob = mob;
        this.offset = mob.getId() & 15;  // разносим таймеры разных мобов по тикам — нет пиков при спавне стаи
    }

    /** true раз в n тиков (со сдвигом по id моба) */
    protected boolean every(int n) { return (age + offset) % n == 0; }

    protected void setState(int s) { state = s; t = 0; onEnter(s); }
    protected abstract void onEnter(int s);
    protected abstract void tickState(LivingEntity target);

    /** Обновление кэша цели: дёшево — каждые 5 тиков, LOS — каждые 10, свет — каждые 20. */
    protected void sense(LivingEntity tg) {
        if (tg == null) { dist2 = Double.MAX_VALUE; sees = false; return; }
        if (every(5)) {
            double x = tg.getX() - mob.getX(), z = tg.getZ() - mob.getZ();
            dist2 = x * x + (tg.getY() - mob.getY()) * (tg.getY() - mob.getY()) + z * z;
            double l = Math.sqrt(x * x + z * z);
            if (l > 1e-4) { dx = x / l; dz = z / l; }
        }
        if (every(10)) sees = mob.getSensing().hasLineOfSight(tg);
        if (every(20)) light = mob.level().getMaxLocalRawBrightness(mpos.set(mob.getX(), mob.getEyeY(), mob.getZ()));
    }

    /** Точное направление на цель — только в момент смены состояния (прыжок/удар). */
    protected void aimNow(LivingEntity tg) {
        double x = tg.getX() - mob.getX(), z = tg.getZ() - mob.getZ(), l = Math.sqrt(x * x + z * z);
        if (l > 1e-4) { dx = x / l; dz = z / l; }
        dist2 = x * x + z * z + (tg.getY() - mob.getY()) * (tg.getY() - mob.getY());
    }

    protected void face(double x, double z) {
        float yaw = (float) (Mth.atan2(z, x) * Mth.RAD_TO_DEG) - 90f;
        mob.setYRot(yaw); mob.yBodyRot = yaw; mob.yHeadRot = yaw;
    }

    /** Порция частиц на событие: не больше 8. */
    protected void burst(ParticleOptions p, int n, double yOff, double spread, double speed) {
        if (mob.level() instanceof ServerLevel lv)
            lv.sendParticles(p, mob.getX(), mob.getY() + yOff, mob.getZ(), Math.min(n, 8), spread, spread * 0.5, spread, speed);
    }

    @Override public boolean requiresUpdateEveryTick() { return true; }

    @Override public void tick() {
        age++; t++;
        LivingEntity tg = mob.getTarget();
        sense(tg);
        tickState(tg);
    }

    /** Подключение к уже созданному мобу (без правки класса Mutant). */
    protected static void attach(Mutant m, int prio, Goal g, Class<?> type) {
        GoalSelector gs = ObfuscationReflectionHelper.getPrivateValue(Mob.class, m, "f_21345_");
        if (gs == null) return;
        for (var w : gs.getAvailableGoals()) if (type.isInstance(w.getGoal())) return;
        gs.addGoal(prio, g);
    }
}
