package ru.tvink.stalarms;

import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.InputStream;

/**
 * Настоящая кисть свободной руки (стиль body): модель с костями (hands.py → hand.bin), каждый палец гнётся,
 * поза — смесь трёх (раскрыта, расслаблена, кулак), затенение между пальцами посчитано для каждой позы.
 * Перчатка — в цвет перчаток надетого костюма; без костюма — кожа в тон скина игрока (или перчатка, если на скине рука не телесная).
 */
final class Hand {
    private Hand() {}
    static final ResourceLocation GLOVE = new ResourceLocation("stalarms", "textures/hand_glove.png"), SKIN = new ResourceLocation("stalarms", "textures/hand_skin.png");
    static final float SIZE = 2.65f;                                               // метры модели → длина руки (кисть с пальцами — 6 точек скина)

    static int nj, nv; static int[] ord, par, tri, ji; static Matrix4f[] loc, ibm; static float[] v, w, ao; static Quaternionf[][] pose;
    static boolean loaded;

    static boolean load() {
        if (loaded) return v != null;
        loaded = true;
        try (InputStream raw = Minecraft.getInstance().getResourceManager().getResource(new ResourceLocation("stalarms", "hand.bin")).orElseThrow().open();
             DataInputStream in = new DataInputStream(new BufferedInputStream(raw, 1 << 16))) {
            if (in.readInt() != 0x53544831) throw new IllegalStateException("not STH1");
            nj = in.readInt(); nv = in.readInt(); int nt = in.readInt(), np = in.readInt();
            ord = ints(in, nj); par = ints(in, nj); loc = new Matrix4f[nj]; ibm = new Matrix4f[nj];
            for (int k = 0; k < nj; k++) { loc[k] = mat(in); ibm[k] = mat(in); }
            float[] a = new float[nv * 8]; w = new float[nv * 4]; ao = new float[nv * 3]; ji = new int[nv * 4];
            for (int i = 0; i < nv; i++) {
                for (int k = 0; k < 8; k++) a[i * 8 + k] = in.readFloat();
                for (int k = 0; k < 4; k++) ji[i * 4 + k] = in.readInt();
                for (int k = 0; k < 4; k++) w[i * 4 + k] = in.readFloat();
                for (int k = 0; k < 3; k++) ao[i * 3 + k] = in.readFloat();
            }
            tri = ints(in, nt * 3); pose = new Quaternionf[np][nj];
            for (Quaternionf[] p : pose) for (int k = 0; k < nj; k++) p[k] = new Quaternionf(in.readFloat(), in.readFloat(), in.readFloat(), in.readFloat());
            v = a;
        } catch (Exception e) { org.slf4j.LoggerFactory.getLogger("stalarms").error("hand.bin", e); }
        return v != null;
    }
    static int[] ints(DataInputStream in, int n) throws java.io.IOException { int[] a = new int[n]; for (int i = 0; i < n; i++) a[i] = in.readInt(); return a; }
    static Matrix4f mat(DataInputStream in) throws java.io.IOException {
        float[] f = new float[12]; for (int i = 0; i < 12; i++) f[i] = in.readFloat();
        return new Matrix4f(f[0], f[1], f[2], 0, f[3], f[4], f[5], 0, f[6], f[7], f[8], 0, f[9], f[10], f[11], 1);
    }

    /** как рука переходит в кисть у этого меша: перчатка/кожа, цвет, голое ли предплечье */
    record Fit(boolean glove, boolean bareArm, float r, float g, float b, float cut) {}

    /** цвет руки у кисти и у предплечья — с картинки костюма или скина */
    static Fit fit(BodyArm.Look lk, int bone) {
        float cut = lk.skin() ? 0.47f : 0.525f; float[] hand = {0.5f, 0.5f, 0.5f}, arm = {0.4f, 0.4f, 0.4f};
        NativeImage im = null;
        try {
            if (lk.skin()) {
                Minecraft.getInstance().getTextureManager().getTexture(lk.tex()).bind();
                int tw = GlStateManager._getTexLevelParameter(3553, 0, 4096), th = GlStateManager._getTexLevelParameter(3553, 0, 4097);
                if (tw > 0 && th > 0 && tw <= 2048 && th <= 2048) { im = new NativeImage(tw, th, false); im.downloadTexture(0, false); }
            } else try (InputStream in = Minecraft.getInstance().getResourceManager().getResource(lk.tex()).orElseThrow().open()) { im = NativeImage.read(in); }
            if (im != null) { avg(lk.m(), bone, im, 0.54f, 0.64f, hand); avg(lk.m(), bone, im, 0.22f, 0.40f, arm); }
        } catch (Exception e) { org.slf4j.LoggerFactory.getLogger("stalarms").warn("hand colour " + lk.tex(), e); }
        finally { if (im != null) im.close(); }
        boolean bare = lk.skin() && flesh(hand);
        float r, g, b;
        if (bare) { r = hand[0] / 0.80f; g = hand[1] / 0.60f; b = hand[2] / 0.49f; }
        else {                                                                    // перчатка: оттенок костюма, но не чернее, чем видно детали
            float l = Math.max(0.02f, (hand[0] + hand[1] + hand[2]) / 3), want = Mth.clamp(l * 1.15f + 0.05f, 0.17f, 0.58f), k = want / l / 0.62f;
            r = Mth.lerp(0.25f, hand[0] * k, want / 0.62f); g = Mth.lerp(0.25f, hand[1] * k, want / 0.62f); b = Mth.lerp(0.25f, hand[2] * k, want / 0.62f);
        }
        float m = Math.max(1, Math.max(r, Math.max(g, b)));
        return new Fit(!bare, bare && flesh(arm), r / m, g / m, b / m, cut);
    }
    static void avg(BodyArm.Mesh m, int bone, NativeImage im, float y0, float y1, float[] out) {
        double r = 0, g = 0, b = 0; int n = 0;
        for (int c = 0; c < m.v().length; c++) {
            if (m.bone()[c] != bone || m.layer()[c] == 3) continue;
            float[] a = m.v()[c];
            for (int i = 0; i < a.length; i += 8) {
                if (a[i + 1] < y0 || a[i + 1] > y1) continue;
                int p = im.getPixelRGBA(Mth.clamp((int) (a[i + 6] * im.getWidth()), 0, im.getWidth() - 1), Mth.clamp((int) (a[i + 7] * im.getHeight()), 0, im.getHeight() - 1));
                if ((p >>> 24) < 128) continue;
                r += p & 255; g += p >> 8 & 255; b += p >> 16 & 255; n++;
            }
        }
        if (n > 0) { out[0] = (float) (r / n / 255); out[1] = (float) (g / n / 255); out[2] = (float) (b / n / 255); }
    }
    static boolean flesh(float[] c) {
        float mx = Math.max(c[0], Math.max(c[1], c[2])), mn = Math.min(c[0], Math.min(c[1], c[2])), s = mx <= 0 ? 0 : (mx - mn) / mx;
        return c[0] == mx && c[1] >= c[2] && mx > 0.22f && s > 0.14f && s < 0.75f && (c[1] - c[2]) / Math.max(1e-3f, mx - mn) < 0.72f;
    }

    static float[] P, NN; static final Quaternionf Q = new Quaternionf();
    /** bone — кость кисти BodyArm (масштаб — толщина руки), at — где на ней запястье */
    static void draw(MultiBufferSource buf, Matrix4f bone, Fit f, boolean right, float open, float relaxed, float grip, float at, int light) {
        if (!load()) return;
        float s = Math.max(1e-3f, open + relaxed + grip); open /= s; relaxed /= s; grip /= s;
        // --- кости: смесь трёх поз
        Matrix4f[] W = new Matrix4f[nj], S = new Matrix4f[nj];
        for (int k : ord) {
            Quaternionf a = pose[0][k], b = pose[1][k], c = pose[2][k];
            float sb = a.dot(b) < 0 ? -1 : 1, sc = a.dot(c) < 0 ? -1 : 1;
            Q.set(a.x * open + sb * b.x * relaxed + sc * c.x * grip, a.y * open + sb * b.y * relaxed + sc * c.y * grip, a.z * open + sb * b.z * relaxed + sc * c.z * grip, a.w * open + sb * b.w * relaxed + sc * c.w * grip).normalize();
            W[k] = (par[k] < 0 ? new Matrix4f(loc[k]) : new Matrix4f(W[par[k]]).mul(loc[k])).rotate(Q);
            S[k] = new Matrix4f(W[k]).mul(ibm[k]);
        }
        float fat = f.glove ? 0.0017f : 0.0009f, hs = SIZE * ArmsRender.handScale, m = right ? 1 : -1;
        Matrix4f M = new Matrix4f(bone).translate(0, at, 0).scale(m * hs, hs, hs);
        if (P == null || P.length != nv * 3) { P = new float[nv * 3]; NN = new float[nv * 3]; }
        Vector3f p = new Vector3f(), n = new Vector3f(), t = new Vector3f();
        for (int i = 0; i < nv; i++) {
            p.set(0); n.set(0); float x = v[i * 8], y = v[i * 8 + 1], z = v[i * 8 + 2], nx = v[i * 8 + 3], ny = v[i * 8 + 4], nz = v[i * 8 + 5];
            x += nx * fat; y += ny * fat; z += nz * fat;                             // перчатка толще кожи
            for (int k = 0; k < 4; k++) {
                float g = w[i * 4 + k]; if (g <= 0) continue;
                Matrix4f b = S[ji[i * 4 + k]];
                p.add(b.transformPosition(x, y, z, t).mul(g)); n.add(b.transformDirection(nx, ny, nz, t).mul(g));
            }
            M.transformPosition(p); M.transformDirection(n).normalize();
            P[i * 3] = p.x; P[i * 3 + 1] = p.y; P[i * 3 + 2] = p.z; NN[i * 3] = n.x; NN[i * 3 + 1] = n.y; NN[i * 3 + 2] = n.z;
        }
        VertexConsumer vc = buf.getBuffer(RenderType.entityCutoutNoCull(f.glove ? GLOVE : SKIN));
        for (int i = 0; i < tri.length; i += 3) {
            int a = tri[i], b = tri[right ? i + 1 : i + 2], c = tri[right ? i + 2 : i + 1];
            put(vc, a, f, open, relaxed, grip, light); put(vc, b, f, open, relaxed, grip, light); put(vc, c, f, open, relaxed, grip, light); put(vc, c, f, open, relaxed, grip, light);
        }
    }
    static void put(VertexConsumer vc, int i, Fit f, float o, float r, float g, int light) {
        float a = ao[i * 3] * o + ao[i * 3 + 1] * r + ao[i * 3 + 2] * g, sh = 0.34f + 0.66f * Mth.clamp((a - 0.12f) / 0.80f, 0, 1);
        vc.vertex(P[i * 3], P[i * 3 + 1], P[i * 3 + 2], f.r * sh, f.g * sh, f.b * sh, 1, v[i * 8 + 6], v[i * 8 + 7], OverlayTexture.NO_OVERLAY, light, NN[i * 3], NN[i * 3 + 1], NN[i * 3 + 2]);
    }
}
