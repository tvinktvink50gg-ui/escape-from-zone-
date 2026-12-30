package ru.tvink.stallean;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Выглядывание. Наклон считает и клиент, и сервер одинаково: голова уходит вбок на SIDE блоков и чуть вниз,
 * но не дальше стены. Всё, что смотрит «из глаз» (Entity.getEyePosition), — камера, прицел на блок, пули TACZ, зрение НПС — сдвигается само.
 */
public final class Lean {
    private Lean() {}
    public static final float SIDE = 0.46f, DOWN = 0.07f, ROLL = 11f;
    /** кто сам наклоняет тело (stalface) — целиком набок его не класть */
    public static java.util.function.Predicate<Player> BODY;
    static final float SPEED = 0.17f;                                            // доля наклона за тик: полный — за 6 тиков

    /** может ли сейчас выглядывать */
    static boolean can(Player p) {
        return p.isAlive() && !p.isSpectator() && !p.isPassenger() && !p.isSleeping() && !p.isFallFlying() && !p.isSprinting() && !p.isInWater() && !p.getAbilities().flying;
    }
    /** докуда можно наклониться, пока голова не упрётся в стену (0…1) */
    static float room(Player p, int side) {
        Vec3 eye = new Vec3(p.getX(), p.getEyeY(), p.getZ()), to = eye.add(dir(p.getYRot()).scale(side * (SIDE + 0.16)));
        HitResult h = p.level().clip(new ClipContext(eye, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, p));
        if (h.getType() == HitResult.Type.MISS) return 1;
        return Mth.clamp((float) ((h.getLocation().distanceTo(eye) - 0.18) / SIDE), 0, 1);
    }
    /** вправо от взгляда */
    static Vec3 dir(float yaw) { float a = yaw * Mth.DEG_TO_RAD; return new Vec3(-Mth.cos(a), 0, -Mth.sin(a)); }

    public static float value(Entity e, float pt) { return e instanceof Leaner l ? l.stallean$lean(pt) : 0; }
    /** сдвиг глаз */
    public static Vec3 offset(Entity e, float pt) {
        float v = value(e, pt);
        if (v == 0) return Vec3.ZERO;
        Vec3 d = dir(e.getViewYRot(pt));
        double k = e.getPose() == Pose.SWIMMING ? 0.6 : 1, s = v * SIDE * k;
        return new Vec3(d.x * s, -Math.abs(v) * DOWN * k, d.z * s);
    }
}
