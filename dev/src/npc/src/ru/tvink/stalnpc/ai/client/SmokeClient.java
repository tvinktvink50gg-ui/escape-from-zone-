package ru.tvink.stalnpc.ai.client;

import net.minecraft.client.Minecraft;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.ArrayList;
import java.util.List;

/** Облака дымовых гранат: густой клуб в первые секунды, потом поддерживается и редеет к концу. */
@Mod.EventBusSubscriber(modid = "stalnpc", value = Dist.CLIENT)
public final class SmokeClient {
    private SmokeClient() {}
    private static final class C { double x, y, z; float r; int left, total; }
    private static final List<C> LIST = new ArrayList<>();

    public static void add(double x, double y, double z, float r, int ticks) {
        C c = new C(); c.x = x; c.y = y; c.z = z; c.r = r; c.left = ticks; c.total = ticks;
        LIST.add(c);
        for (int i = 0; i < 50; i++) puff(c, 0.12);                       // хлопок — сразу клуб
    }

    private static void puff(C c, double v) {
        var lv = Minecraft.getInstance().level;
        if (lv == null) return;
        RandomSource r = lv.random;
        double a = r.nextDouble() * Math.PI * 2, u = r.nextDouble() * 2 - 1, d = Math.cbrt(r.nextDouble()) * c.r;
        double s = Math.sqrt(1 - u * u);
        double px = c.x + Math.cos(a) * s * d, py = c.y + u * d * 0.6, pz = c.z + Math.sin(a) * s * d;
        lv.addAlwaysVisibleParticle(ParticleTypes.CAMPFIRE_COSY_SMOKE, true, px, py - 0.8, pz,
                (r.nextDouble() - 0.5) * v, r.nextDouble() * 0.01, (r.nextDouble() - 0.5) * v);
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END || LIST.isEmpty()) return;
        if (Minecraft.getInstance().level == null) { LIST.clear(); return; }
        for (int i = LIST.size() - 1; i >= 0; i--) {
            C c = LIST.get(i);
            if (--c.left <= 0) { LIST.remove(i); continue; }
            int n = c.left > c.total * 0.25 ? 4 : (c.left % 2 == 0 ? 2 : 1);  // к концу реже
            for (int k = 0; k < n; k++) puff(c, 0.03);
        }
    }
}
