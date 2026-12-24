package ru.tvink.stalarms;

import com.tacz.guns.api.TimelessAPI;
import com.tacz.guns.api.client.animation.AnimationController;
import com.tacz.guns.api.client.animation.ObjectAnimationRunner;
import com.tacz.guns.api.item.IGun;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix4f;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.util.HashMap;
import java.util.Map;

/**
 * Хваты пушек (grips.py): как кисть лежит на рукояти и цевье относительно конца руки TACZ и как согнуты пальцы
 * в каждом кадре каждой анимации — посчитано заранее по самой модели, до касания.
 */
final class Grips {
    private Grips() {}
    /** hand — кисть относительно конца руки (поворот и метры), idle — 20 углов пальцев в покое, shift — насколько хват сдвинут от места, где руку держит анимация */
    record Side(Matrix4f hand, float[] idle, float[] shift) {}
    /** f — [кадр][рука: 0 правая, 1 левая][20 углов], push — [кадр][рука][сдвиг кисти к ладони, м; 1 — рука не на своём месте] */
    record Anim(float fps, float[][][] f, float[][][] push) {}
    record Gun(Side right, Side left, Map<String, Anim> anims) {}
    private static Map<String, Gun> all;

    private static Map<String, Gun> load() {
        if (all != null) return all; all = new HashMap<>();
        try (var in = new DataInputStream(new BufferedInputStream(Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalarms", "grips.bin")), 1 << 16))) {
            if (in.readInt() != 0x53544731) throw new IllegalStateException("не хваты"); int n = in.readInt();
            for (int g = 0; g < n; g++) {
                String id = in.readUTF(); Side[] s = new Side[2];
                for (int k = 0; k < 2; k++) { float[] m = new float[12], q = new float[20]; for (int i = 0; i < 12; i++) m[i] = in.readFloat(); for (int i = 0; i < 20; i++) q[i] = in.readFloat(); float[] sh = {in.readFloat(), in.readFloat(), in.readFloat()}; s[k] = new Side(new Matrix4f(m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0, m[3], m[7], m[11], 1), q, sh); }
                Map<String, Anim> a = new HashMap<>(); int c = in.readInt();
                for (int i = 0; i < c; i++) {
                    String nm = in.readUTF(); float fps = in.readFloat(); int fr = in.readInt(); float[][][] f = new float[fr][2][20]; float[][][] p = new float[fr][2][2];
                    for (int t = 0; t < fr; t++) for (int k = 0; k < 2; k++) { for (int j = 0; j < 20; j++) f[t][k][j] = in.readByte() / 127f * 2.2f; p[t][k][0] = in.readByte() / 127f * .06f; p[t][k][1] = in.readByte() / 127f; }
                    a.put(nm, new Anim(fps, f, p));
                }
                all.put(id, new Gun(s[0], s[1], a));
            }
        } catch (Exception e) { org.slf4j.LoggerFactory.getLogger("stalarms").error("grips.bin", e); }
        return all;
    }
    static Gun of(ItemStack st) { IGun g = IGun.getIGunOrNull(st); if (g == null) return null; var m = load(); Gun r = m.get(g.getGunId(st).getPath()); return r != null ? r : m.get("akm"); }

    // ------------------------------------------------------------ что сейчас играет
    private static final float[][] now = {new float[20], new float[20]}; private static final float[][] push = new float[2][2]; private static long last; private static Gun was;
    /** пальцы и сдвиг на этот кадр, плавно; k — 0 правая, 1 левая */
    static float[] fingers(ItemStack st, Gun g, int k) {
        long t = System.nanoTime(); if (k == 0 || t - last > 50_000_000L) step(st, g, was == g ? Math.min(.25f, (t - last) / 1e9f) : 9); if (k == 0 || was != g) { last = t; was = g; } return now[k];
    }
    static float[] push(int k) { return push[k]; }
    private static void step(ItemStack st, Gun g, float dt) {
        Anim a = null; float time = 0; var d = TimelessAPI.getGunDisplay(st).orElse(null); var sm = d == null ? null : d.getAnimationStateMachine(); AnimationController c = sm == null ? null : sm.getAnimationController();
        if (c != null) for (int i = 0; i < 24; i++) {
            ObjectAnimationRunner r = c.getAnimation(i); if (r == null) continue; if (r.isTransitioning() && r.getTransitionTo() != null) r = r.getTransitionTo(); if (r.isStopped()) continue; Anim x = g.anims.get(r.getAnimation().name); if (x != null) { a = x; time = r.getProgressNs() / 1e9f; }
        }
        float w = 1 - (float) Math.exp(-dt * 22);
        for (int k = 0; k < 2; k++) {
            float[] q = k == 0 ? g.right.idle : g.left.idle, o = now[k]; float p = 0, away = 0;
            if (a != null && a.f.length > 0) { float x = Math.max(0, Math.min(a.f.length - 1.001f, time * a.fps)); int i = (int) x, j = Math.min(i + 1, a.f.length - 1); float f = x - i; for (int n = 0; n < 20; n++) o[n] += (a.f[i][k][n] * (1 - f) + a.f[j][k][n] * f - o[n]) * w; p = a.push[i][k][0] * (1 - f) + a.push[j][k][0] * f; away = a.push[i][k][1] * (1 - f) + a.push[j][k][1] * f; }
            else for (int n = 0; n < 20; n++) o[n] += (q[n] - o[n]) * w;
            push[k][0] += (p - push[k][0]) * w; push[k][1] += (away - push[k][1]) * w;
        }
    }
}
