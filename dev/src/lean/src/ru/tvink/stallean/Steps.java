package ru.tvink.stallean;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;

/** Ход наклона по тикам */
public final class Steps {
    private Steps() {}
    public static float next(Player p, int want, float v) {
        if (want == 0 && v == 0) return 0;
        float t = want != 0 && Lean.can(p) ? want * inv(Lean.room(p, want)) : 0;
        return Mth.approach(v, t, Lean.SPEED);
    }
    /** плавный разгон и остановка */
    public static float ease(float v) { float a = Math.min(1, Math.abs(v)); a = a * a * (3 - 2 * a); return v < 0 ? -a : a; }
    /** обратная к ease: чтобы наклон остановился ровно у стены */
    static float inv(float y) { return y >= 1 ? 1 : y <= 0 ? 0 : (float) (0.5 - Math.sin(Math.asin(1 - 2 * y) / 3)); }
}
