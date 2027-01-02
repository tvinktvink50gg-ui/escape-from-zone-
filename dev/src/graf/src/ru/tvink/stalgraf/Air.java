package ru.tvink.stalgraf;

import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.FogRenderer;
import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.material.FogType;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.*;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.*;
import org.embeddedt.embeddium.render.ShaderModBridge;

/**
 * Атмосферное рассеивание. Раз в тик честно считает свет вдоль пяти лучей (Рэлей — синева, Ми — дымка; 12×4 шагов) и отдаёт шейдерам четыре цвета:
 * горизонт от солнца и к солнцу, зенит, сияние. Яркость — от времени суток и погоды, пасмурность сводит цвет к серому.
 */
public final class Air {
    public static final Air A = new Air();
    float sx, sy = 1, sz, sun, end = 200, mist, low, wet = .12f, rain, cx, cy, cz, time, day = 1, moon, over = .5f; final float[] h0 = {.6f, .62f, .64f}, h1 = {.6f, .62f, .64f}, z = {.4f, .43f, .47f}, glow = new float[3]; boolean on, scene; float camY, groundY = 64, lamp = 1;
    private final float[] c0 = {1, 1, 1}, c1 = {1, 1, 1}, cz_ = {1, 1, 1}, cg = {1, .9f, .75f}; private float red; private final float[] alarm = new float[3]; private long t0 = System.nanoTime();

    public static boolean sky() { return A.on && A.scene && Patch.live(); }
    private static boolean outdoors() { ClientLevel w = Minecraft.getInstance().level; return w != null && w.dimensionType().hasSkyLight() && !w.dimensionType().hasCeiling(); }

    // ---- рассеивание
    private static final double RG = 6360e3, RA = 6420e3; private static final double[] BR = {5.8e-6, 13.5e-6, 33.1e-6}; private static final double BM = 9e-6;
    private static double exit(double h, double mu) { double r = RG + h; return -r * mu + Math.sqrt(Math.max(0, RA * RA - r * r * (1 - mu * mu))); }
    /** свет неба в направлении (высота el, угол до солнца) */
    private static void scatter(double dy, double cosSun, double sunY, float[] out) {
        double R = 0, G = 0, B = 0, odR = 0, odM = 0, len = exit(1, Math.max(dy, .015)), st = len / 12, mR = .0596831 * (1 + cosSun * cosSun), g = .76, mM = .1193662 * (1 - g * g) * (1 + cosSun * cosSun) / ((2 + g * g) * Math.pow(1 + g * g - 2 * g * cosSun, 1.5)); double[] m = new double[3];
        for (int i = 0; i < 12; i++) { double t = (i + .5) * st, h = Math.sqrt(RG * RG + 2 * RG * t * Math.max(dy, .015) + t * t) - RG, hr = Math.exp(-h / 8000) * st, hm = Math.exp(-h / 1200) * st; odR += hr; odM += hm; double sm = Math.max(sunY, -.06), l = exit(h, sm) / 4, r = 0, a = 0; for (int j = 0; j < 4; j++) { double u = (j + .5) * l, q = Math.max(0, Math.sqrt((RG + h) * (RG + h) + 2 * (RG + h) * u * sm + u * u) - RG); r += Math.exp(-q / 8000) * l; a += Math.exp(-q / 1200) * l; }
            for (int k = 0; k < 3; k++) { double tr = Math.exp(-(BR[k] * (odR + r) + BM * 1.1 * (odM + a))); m[k] += tr * (hr * BR[k] * mR + hm * BM * mM); } }
        for (int k = 0; k < 3; k++) out[k] = (float) (1 - Math.exp(-m[k] * 22));
    }
    private static void mix(float[] c, float[] z, float k) { float a = Math.max(lum(c), 1e-4f), b = Math.max(lum(z), 1e-4f); for (int i = 0; i < 3; i++) c[i] = c[i] / a * (1 - k) + z[i] / b * k; }
    private static final float[] NIGHT = {.66f, .88f, 1.30f};
    private static float lum(float[] c) { return c[0] * .3f + c[1] * .59f + c[2] * .11f; }
    private static void tone(float[] c, float gray, float[] out, float l) { c[1] = Math.min(c[1], (c[0] + c[2]) * .5f * 1.02f); float y = Math.max(lum(c), 1e-4f); for (int i = 0; i < 3; i++) { float q = c[i] / y; q = q + ((i == 0 ? .985f : i == 1 ? 1.0f : 1.02f) - q) * gray; out[i] += (q * l - out[i]) * 1f; } }

    @SubscribeEvent public static void tick(TickEvent.ClientTickEvent e) {
        Minecraft mc = Minecraft.getInstance(); if (e.phase != TickEvent.Phase.END || mc.level == null || mc.player == null || mc.isPaused()) return; Air a = A; ClientLevel w = mc.level; float r = w.getRainLevel(1), th = w.getThunderLevel(1); BlockPos p = mc.player.blockPosition();
        a.rain += (r - a.rain) * .05f; float aim = .12f + .88f * r; a.wet += Mth.clamp(aim - a.wet, -.00028f, .0016f); a.over = Mth.clamp(Cfg.gloom() + (1 - Cfg.gloom()) * (r * .95f + th * .05f), 0, 1);
        float g = 0; for (int i = 0; i < 9; i++) g += w.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, p.getX() + (i % 3 - 1) * 14, p.getZ() + (i / 3 - 1) * 14); g /= 9; if (Math.abs(g - a.groundY) > 24) a.groundY = g; a.groundY += (g - a.groundY) * .03f;
        double ang = w.getTimeOfDay(1) * Math.PI * 2, x = -Math.sin(ang), y = Math.cos(ang), zz = .32, n = Math.sqrt(1 + zz * zz); x /= n; y /= n; zz /= n; a.day = Mth.clamp((float) Math.cos(ang) * 2 + .5f, 0, 1); double sy = y; boolean night = y < -.10; if (night) { x = -x; y = -y; } a.sx = (float) x; a.sy = (float) y; a.sz = (float) zz; a.moon = night ? w.getMoonBrightness() * Mth.clamp((float) y * 5 - .5f, 0, 1) : 0;
        double hl = Math.sqrt(Math.max(1e-6, 1 - sy * sy)); float clear = 1 - a.over; a.sun = (night ? .10f * a.moon : (float) Mth.clamp((sy + .02) * 6, 0, 1)) * clear;
        scatter(.03, -hl, sy, a.c0); scatter(.03, hl, sy, a.c1); scatter(.95, sy, sy, a.cz_); mix(a.c0, a.cz_, .62f); mix(a.c1, a.cz_, .34f);          // у горизонта свет рассеян много раз: один проход даёт зелень, которой в жизни нет
        float nb = (float) Mth.clamp((-sy - .07) / .13, 0, 1); if (nb > 0) for (float[] v : new float[][]{a.c0, a.c1, a.cz_}) mix(v, NIGHT, nb);          // ночь — холодная: закатный цвет уходит вместе с солнцем
        double e1 = Math.max(sy, .02); for (int k = 0; k < 3; k++) a.cg[k] = (float) Math.exp(-(BR[k] * 8000 + BM * 1200) * Math.min(38, 1 / (e1 + .025)));
        a.mist = Cfg.haze() * (.10f + .55f * (float) Math.max(0, 1 - Math.abs(sy - .10) / .28) + .35f * r);
    }
    /** раз в кадр, пока игра считает туман */
    @SubscribeEvent(priority = EventPriority.LOWEST, receiveCanceled = true) public static void color(ViewportEvent.ComputeFogColor e) {
        Air a = A; Camera c = e.getCamera(); Vec3 p = c.getPosition(); a.cx = (float) Mth.positiveModulo(p.x, 4096); a.cy = (float) Mth.positiveModulo(p.y, 4096); a.cz = (float) Mth.positiveModulo(p.z, 4096); a.camY = (float) p.y; a.time = (float) ((System.nanoTime() - a.t0) / 1e9 % 3600); a.low = a.groundY - a.camY;
        boolean blind = c.getEntity() instanceof net.minecraft.world.entity.LivingEntity l && (l.hasEffect(MobEffects.BLINDNESS) || l.hasEffect(MobEffects.DARKNESS)); a.scene = outdoors() && !ShaderModBridge.areShadersEnabled(); a.on = a.scene && Cfg.air() > 0 && c.getFluidInCamera() == FogType.NONE && !blind; if (!a.scene) return;
        ClientLevel w = Minecraft.getInstance().level; float pt = (float) e.getPartialTick(), th = w.getThunderLevel(pt), g = Math.min(.95f, a.over * .92f), L = (.042f + .050f * a.moon + .60f * a.day) * (1 - .24f * a.rain) * (1 - .25f * th); float tw = Mth.clamp(1 - Math.abs(a.sy - .05f) * 5, 0, 1) * (a.moon > 0 ? 0 : 1) * (1 - a.over * .6f);
        tone(a.c0, g, a.h0, L); tone(a.c1, g * .8f, a.h1, L * (1 + .28f * (1 - a.over) + .5f * tw)); tone(a.cz_, g, a.z, L * (.62f + .10f * a.over)); float gl = a.moon > 0 ? .10f * a.moon * (1 - a.over) : (1 - a.over * .80f) * Math.max(a.day, tw * .7f); float q = Math.max(Math.max(a.cg[0], a.cg[1]), a.cg[2]); for (int i = 0; i < 3; i++) a.glow[i] = (a.moon > 0 ? i == 0 ? .8f : i == 1 ? .9f : 1 : a.cg[i] / q) * gl;
        // выброс и чужой цветной туман: если игра покрасила воздух насыщенно, небо следует за ней
        float R = e.getRed(), G = e.getGreen(), B = e.getBlue(), mx = Math.max(R, Math.max(G, B)), mn = Math.min(R, Math.min(G, B)), sat = mx < .02f ? 0 : (mx - mn) / mx; boolean dusk = w.effects().getSunriseColor(w.getTimeOfDay(pt), pt) != null; float k = a.on && !dusk ? Mth.clamp((sat - .38f) * 3, 0, 1) : 0; if (k > 0) for (float[] v : new float[][]{a.h0, a.h1, a.z}) { v[0] += (R - v[0]) * k; v[1] += (G - v[1]) * k; v[2] += (B - v[2]) * k; }
        for (int i = 0; i < 3; i++) a.glow[i] *= 1 - k; if (!a.on) return; Vec3 d = Vec3.directionFromRotation(0, c.getYRot()); float[] o = a.at((float) d.x, 0, (float) d.z); e.setRed(o[0]); e.setGreen(o[1]); e.setBlue(o[2]);
    }
    /** то же, что sg_sky в air.glsl */
    float[] at(float x, float y, float zz) {
        double m = Math.max(0, x * sx + y * sy + zz * sz), ha = Math.sqrt(sx * sx + sz * sz) + 1e-5, hb = Math.sqrt(x * x + zz * zz) + 1e-5, k = .5 + .5 * (x * sx + zz * sz) / (ha * hb); k *= k; double u = 1 - Math.pow(1 - Mth.clamp(y, 0, 1), 3.2); float[] o = new float[3];
        for (int i = 0; i < 3; i++) { double b = h0[i] + (h1[i] - h0[i]) * k; o[i] = (float) Math.min(1, b + (z[i] - b) * u + glow[i] * (.30 * Math.pow(m, 6) + .55 * Math.pow(m, 48))); } return o;
    }
    static final float SIGN = .4321f;      // начало тумана = SIGN × конец: по этому числу fog.glsl узнаёт наш воздух
    @SubscribeEvent(priority = EventPriority.LOWEST, receiveCanceled = true) public static void fog(ViewportEvent.RenderFog e) {
        if (!A.on || e.getMode() != FogRenderer.FogMode.FOG_TERRAIN || e.getType() != FogType.NONE) return; float far = Minecraft.getInstance().gameRenderer.getRenderDistance(), f = e.getFarPlaneDistance(); f = f < far * .9f ? f : far * 1.02f; A.end = f; e.setFarPlaneDistance(f); e.setNearPlaneDistance(f * SIGN); e.setCanceled(true);
    }
    @SubscribeEvent(priority = EventPriority.HIGHEST) public static void stage(RenderLevelStageEvent e) {
        if (e.getStage() == RenderLevelStageEvent.Stage.AFTER_SKY && sky()) Sky.draw(e.getPoseStack().last().pose(), e.getProjectionMatrix());
        else if (e.getStage() == RenderLevelStageEvent.Stage.AFTER_PARTICLES && A.scene && Cfg.particles() > 0 && e.getCamera().getFluidInCamera() == FogType.NONE) Dust.draw(e.getPoseStack().last().pose(), e.getProjectionMatrix());
    }
}
