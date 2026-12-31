package ru.tvink.stalface.client;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import ru.tvink.stalface.StalFace;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.InputStreamReader;
import java.util.HashMap;
import java.util.Map;

/**
 * Рука от первого лица — та же, что на теле: кисть с пятнадцатью костями пальцев, перчатка и рукав надетой одежды (arm.py).
 * Локоть считается от плеча к запястью; кисть задаётся матрицей, пальцы — двадцатью углами. Метры, оси камеры, рука правая; левая — зеркало.
 */
public final class Arm {
    private Arm() {}
    /** чем закрыта кисть у одежды */
    record Fit(String kind, float r, float g, float b, String sleeve, boolean full) {
        boolean rubber() { return "rubber".equals(kind); }
        ResourceLocation tex() { return Body.shared("glove_" + kind + (kind.equals("holes") ? ".png" : ".jpg")); }
    }
    private static Map<String, Fit> fits; private static final Fit NONE = new Fit(null, 1, 1, 1, "denim", false);
    /** у военной одежды и брони перчатки целые, какими бы ни были у неё самой */
    static Fit fit(String wear, boolean cover) { Fit f = fit(wear); return !cover || f.rubber() || "full".equals(f.kind) ? f : new Fit("full", f.kind == null ? .352f : f.r, f.kind == null ? .352f : f.g, f.kind == null ? .352f : f.b, f.sleeve, f.full); }
    static Fit fit(String wear) {
        if (fits == null) { fits = new HashMap<>(); try (var r = new InputStreamReader(Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalface", "human/outfits.json")))) { for (var e : JsonParser.parseReader(r).getAsJsonObject().entrySet()) { JsonObject o = e.getValue().getAsJsonObject(); var c = o.getAsJsonArray("color"); fits.put(e.getKey(), new Fit(o.has("glove") ? o.get("glove").getAsString() : null, c == null ? 1 : c.get(0).getAsFloat(), c == null ? 1 : c.get(1).getAsFloat(), c == null ? 1 : c.get(2).getAsFloat(), o.get("sleeve").getAsString(), o.get("long").getAsBoolean())); } } catch (Exception e) { StalFace.LOG.error("одежда рук", e); } }
        return fits.getOrDefault(wear, NONE);
    }

    // ------------------------------------------------------------ скелет
    private static final Vector3f[] J = new Vector3f[24]; public static final Vector3f H0 = new Vector3f(), PN0 = new Vector3f(); private static final Vector3f[][] AX = new Vector3f[5][2];
    public static float[] OPEN, RELAXED, FIST, POINT; private static final Gpu.Mesh[] M = new Gpu.Mesh[7]; private static final Map<String, Gpu.Mesh> SLEEVE = new HashMap<>(); private static boolean loaded, ok;
    static float LU, LF;
    public static Vector3f wrist() { return J[3]; }
    static void clear() { for (int i = 0; i < 7; i++) { if (M[i] != null) M[i].free(); M[i] = null; } for (var m : SLEEVE.values()) if (m != null) m.free(); SLEEVE.clear(); fits = null; loaded = ok = false; for (var r : Body.SHARED.values()) Minecraft.getInstance().getTextureManager().release(r); Body.SHARED.clear(); }

    private static DataInputStream open(String n) throws java.io.IOException { return new DataInputStream(new BufferedInputStream(Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalface", "human/" + n)), 1 << 16)); }
    private static Vector3f v3(DataInputStream in) throws java.io.IOException { return new Vector3f(in.readFloat(), in.readFloat(), in.readFloat()); }
    private static Gpu.Mesh mesh(DataInputStream in) throws java.io.IOException {
        int n = in.readInt(), k = in.readInt(); float[] v = new float[n * 8]; for (int i = 0; i < v.length; i++) v[i] = in.readFloat(); byte[] b = new byte[n * 4], w = new byte[n * 4]; for (int i = 0; i < n; i++) { in.readFully(b, i * 4, 4); in.readFully(w, i * 4, 4); } int[] ix = new int[k]; for (int i = 0; i < k; i++) ix[i] = in.readUnsignedShort(); return new Gpu.Mesh(v, b, w, null, ix);
    }
    private static boolean load() {
        if (loaded) return ok; loaded = true;
        try (var in = open("arm.bin")) {
            if (in.readInt() != 0x53544833) throw new IllegalStateException("не рука"); for (int i = 0; i < 24; i++) J[i] = v3(in); H0.set(v3(in)); PN0.set(v3(in)); for (int i = 0; i < 5; i++) for (int k = 0; k < 2; k++) AX[i][k] = v3(in);
            float[][] p = new float[in.readInt()][20]; for (float[] a : p) for (int i = 0; i < 20; i++) a[i] = in.readFloat(); OPEN = p[0]; RELAXED = p[1]; FIST = p[2]; POINT = p[3]; int n = in.readInt(); for (int i = 0; i < n; i++) M[i] = mesh(in); LU = J[0].distance(J[1]); LF = J[1].distance(J[3]); ok = true;
        } catch (Exception e) { StalFace.LOG.error("рука от первого лица", e); }
        return ok;
    }
    private static Gpu.Mesh sleeve(String g) { return SLEEVE.computeIfAbsent(g, k -> { try (var in = open("sleeve_" + k + ".bin")) { return mesh(in); } catch (Exception e) { StalFace.LOG.error("рукав {}", k, e); return null; } }); }

    /** можно ли рисовать эту руку: человек в одежде, видеокарта готова */
    public static boolean ready(MultiBufferSource buf, LivingEntity e) { return Conf.on && Gpu.ready(buf) && load() && Faces.wearOf(e) != null; }
    /** матрица кисти: запястье в w, пальцы вдоль h, ладонь к pn (место и направления — для правой руки) */
    public static Matrix4f hand(Vector3f w, Vector3f h, Vector3f pn, float scale) { load(); Matrix3f r = basis(h, pn).mul(basis(H0, PN0).transpose()); Matrix4f m = new Matrix4f().set(r).scale(scale); Vector3f o = m.transformDirection(new Vector3f(J[3])); return m.setTranslation(w.x - o.x, w.y - o.y, w.z - o.z); }
    private static Matrix3f basis(Vector3f x, Vector3f y) { Vector3f a = new Vector3f(x).normalize(), b = new Vector3f(y); b.sub(new Vector3f(a).mul(b.dot(a))).normalize(); Vector3f c = new Vector3f(a).cross(b); return new Matrix3f(a, b, c); }

    private static final Matrix4f[] B = new Matrix4f[19]; static { for (int i = 0; i < 19; i++) B[i] = new Matrix4f(); }
    private static Matrix4f about(Matrix4f m, Quaternionf q, Vector3f j) { return m.translate(j).rotate(q).translate(-j.x, -j.y, -j.z); }
    /**
     * Нарисовать руку. sh — плечо, pole — куда торчит локоть, hand — матрица кисти (как из hand(...)), scale — блоков в метре, f — 20 углов пальцев.
     * Для левой руки всё задаётся так, будто она правая (x → −x), left отражает результат.
     */
    public static void draw(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, boolean left, Vector3f sh, Vector3f pole, Matrix4f hand, float scale, float[] f) {
        if (!load()) return; Vector3f W = hand.transformPosition(new Vector3f(J[3])), S = new Vector3f(sh); float lu = LU * scale, lf = LF * scale; Vector3f d = new Vector3f(W).sub(S); float len = d.length(), max = (lu + lf) * .985f; d.normalize(); if (len > max) { S.set(W).sub(new Vector3f(d).mul(max)); len = max; }   // не дотянуться — плечо подаётся вперёд
        len = Math.max(len, Math.abs(lu - lf) + .02f * scale); float a = (lu * lu - lf * lf + len * len) / (2 * len), h = (float) Math.sqrt(Math.max(0, lu * lu - a * a)); Vector3f pp = new Vector3f(pole).sub(new Vector3f(d).mul(pole.dot(d))).normalize(); Vector3f E = new Vector3f(S).add(new Vector3f(d).mul(a)).add(new Vector3f(pp).mul(h));
        // плечо и предплечье: направление кости и ось сгиба локтя
        Vector3f u0 = new Vector3f(J[1]).sub(J[0]), f0 = new Vector3f(J[3]).sub(J[1]), n0 = new Vector3f(u0).cross(f0), u1 = new Vector3f(E).sub(S), f1 = new Vector3f(W).sub(E), n1 = new Vector3f(u1).cross(f1); if (n1.lengthSquared() < 1e-9f) n1.set(pp).cross(d).negate();
        Matrix3f RU = basis(u1, n1).mul(basis(u0, n0).transpose()), RF = basis(f1, n1).mul(basis(f0, n0).transpose());
        // кисть повёрнута относительно предплечья: скручивается нижняя половина предплечья
        Matrix3f RH = new Matrix3f(hand).scale(1 / scale); Vector3f ax = new Vector3f(f1).normalize(); Quaternionf rel = new Matrix3f(RH).mul(new Matrix3f(RF).transpose()).getNormalizedRotation(new Quaternionf()); if (rel.w < 0) rel.set(-rel.x, -rel.y, -rel.z, -rel.w); float tw = 2 * (float) Math.atan2(rel.x * ax.x + rel.y * ax.y + rel.z * ax.z, rel.w); if (tw > Math.PI) tw -= Mth.TWO_PI;
        B[0].identity().translate(E).mul(new Matrix4f().set(RU)).scale(scale).translate(-J[1].x, -J[1].y, -J[1].z);
        B[1].identity().translate(E).mul(new Matrix4f().rotation(tw * .14f, ax)).mul(new Matrix4f().set(RF)).scale(scale).translate(-J[1].x, -J[1].y, -J[1].z); B[2].identity().translate(E).mul(new Matrix4f().rotation(tw * .62f, ax)).mul(new Matrix4f().set(RF)).scale(scale).translate(-J[1].x, -J[1].y, -J[1].z); B[3].set(hand);
        for (int i = 0; i < 5; i++) {
            int o = i * 4, j = 4 + i * 3; about(B[j].set(hand), new Quaternionf().rotationAxis(f[o + 1], AX[i][1]).mul(new Quaternionf().rotationAxis(f[o], AX[i][0])), J[j]);
            about(B[j + 1].set(B[j]), new Quaternionf().rotationAxis(f[o + 2], AX[i][0]), J[j + 1]); about(B[j + 2].set(B[j + 1]), new Quaternionf().rotationAxis(f[o + 3], AX[i][0]), J[j + 2]);
        }
        FirstPerson.arm(ps.last().pose(), left, S, E, W, scale); boolean join = FirstPerson.joined(); if (join) { Vector3f u = new Vector3f(u0).normalize(); Gpu.tail.set(u.x, u.y, u.z, u.dot(J[0]) + TAIL); Gpu.cull = left ? -1 : 1; }
        for (int i = 0; i < 19; i++) { if (left) Gpu.bones[i].scaling(-1, 1, 1).mul(B[i]); else Gpu.bones[i].set(B[i]); }
        String w = Faces.wearOf(e); Fit fit = fit(w, Faces.covered(e)); float[] t = Body.tint(Faces.id(e)); float k = .97f; Gpu.d0 = Gpu.d1 = Gpu.d2 = Gpu.mask = 0; Gpu.pose(ps.last(), light, OverlayTexture.NO_OVERLAY, true, 19); ResourceLocation skin = Body.shared("skin.jpg"); float bump = 1, tile = 34, gl = .045f;
        boolean full = fit.rubber() || "full".equals(fit.kind); if (!fit.full) Gpu.draw(M[2], skin, false, t[0] * k, t[1] * k, t[2] * k, bump, tile, gl, false);
        Gpu.draw(fit.kind == null ? M[0] : full ? M[3] : M[1], skin, false, t[0] * k, t[1] * k, t[2] * k, bump, tile, gl, false);
        if (fit.kind != null) Gpu.draw(M[fit.rubber() ? 6 : full ? 5 : 4], fit.tex(), false, fit.r, fit.g, fit.b, 1, 14, fit.rubber() ? .07f : .015f, true);
        Gpu.draw(sleeve(fit.sleeve), Body.shared("sleeve_" + w + ".jpg"), false, 1, 1, 1, w.startsWith("chem") ? 0 : .8f, 14, w.startsWith("chem") ? .05f : 0, true); Gpu.tail.set(0, 0, 0, -1); Gpu.cull = 0;
    }
    /** плечо до этого места (м от сустава) рисует тело, дальше — рука перед камерой */
    static final float TAIL = .07f;
    static boolean loaded() { return load(); }
    // ------------------------------------------------------------ кисть от третьего лица — скруглённый брусок без пальцев
    private static float ss(float a, float b, float x) { float t = Mth.clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
    // ------------------------------------------------------------ кисть без пальцев: одна гладкая форма от предплечья до конца, запястье гнётся плавно
    /** длина кисти от запястья, точки модели */
    private static final float LEN = 2.8f, TIP = 1.15f; private static Gpu.Mesh bareHand, bareArm, halfGlove, fullGlove, knitCuff;
    /** полуширина руки на высоте y (0 — запястье, вниз к пальцам +); ax — 0 поперёк, 1 толщина */
    private static float wide(float y, int ax) {
        float w = Mth.lerp(ss(-6, -.6f, y), 1.13f, 1.00f) + .13f * ss(-.5f, 1.3f, y); if (ax == 1) w *= 1.03f;
        if (y > LEN - TIP) { float t = Math.min(1, (y - LEN + TIP) / TIP); w *= (float) Math.pow(Math.max(0, 1 - Math.pow(t, 2.5)), 1 / 2.5); } return w;
    }
    /** труба от a до b на off толще руки; края вещи (roll) плавно уходят к руке. Вес второй кости — от предплечья к кисти */
    private static Gpu.Mesh loft(float a, float b, float off, boolean rollA, boolean rollB, float v0, float v1) {
        final int R = 32, H = 40; float[][] P = new float[(R + 1) * (H + 1)][]; float len = b - a, r = Math.min(.16f, len * .2f), top = LEN + off;
        for (int i = 0; i <= H; i++) {
            float q = i / (float) H; q = q + .5f * (ss(0, 1, q) - q); float y = a + len * q, o = off; if (rollA) { float t = Math.min(1, (y - a) / r); o = off * (float) Math.sqrt(Math.max(0, 1 - (1 - t) * (1 - t))) - .03f * (1 - t); } if (rollB) { float t = Math.min(1, (b - y) / r); o = Math.min(o, off * (float) Math.sqrt(Math.max(0, 1 - (1 - t) * (1 - t))) - .03f * (1 - t)); }
            float yy = y > LEN - TIP && !rollB ? LEN - TIP + (y - LEN + TIP) * (LEN - .001f - LEN + TIP) / (top - LEN + TIP) : y; float k = rollB || y < LEN - TIP ? 1 : (float) Math.pow(Math.max(0, 1 - Math.pow((yy - LEN + TIP) / TIP, 2.5)), 1 / 2.5), hx = wide(yy, 0) + o * k, hz = wide(yy, 1) + o * k; if (i == H && !rollB) hx = hz = 0;                  // конец сомкнут
            for (int j = 0; j <= R; j++) { double t = 2 * Math.PI * j / R, c = Math.cos(t), s = Math.sin(t), e = 2 / 4.2; P[i * (R + 1) + j] = new float[]{hx * (float) (Math.signum(c) * Math.pow(Math.abs(c), e)), y, hz * (float) (Math.signum(s) * Math.pow(Math.abs(s), e)), Math.abs(2f * j / R - 1), Mth.lerp(q, v0, v1)}; }
        }
        Vector3f[] N = new Vector3f[P.length];
        for (int i = 0; i <= H; i++) for (int j = 0; j <= R; j++) { float[] u0 = P[Math.max(0, i - 1) * (R + 1) + j], u1 = P[Math.min(H, i + 1) * (R + 1) + j], w0 = P[i * (R + 1) + (j + R - 1) % R], w1 = P[i * (R + 1) + (j + 1) % R]; Vector3f d = new Vector3f(u1[0] - u0[0], u1[1] - u0[1], u1[2] - u0[2]).cross(w1[0] - w0[0], w1[1] - w0[1], w1[2] - w0[2]).negate(), out = new Vector3f(P[i * (R + 1) + j][0], 0, P[i * (R + 1) + j][2]); if (d.lengthSquared() < 1e-9f || i == H && !rollB) d.set(0, 1, 0); else { d.normalize(); if (d.dot(out) < 0) d.negate(); } N[i * (R + 1) + j] = d; }
        float[] v = new float[R * H * 32]; byte[] bn = new byte[R * H * 16], wt = new byte[R * H * 16]; int k = 0;
        for (int i = 0; i < H; i++) for (int j = 0; j < R; j++) for (int c = 0; c < 4; c++, k++) { int q = (i + (c == 1 || c == 2 ? 1 : 0)) * (R + 1) + j + (c > 1 ? 1 : 0); float[] p = P[q]; Vector3f n = N[q]; int o = k * 8; v[o] = p[0]; v[o + 1] = p[1]; v[o + 2] = p[2]; v[o + 3] = p[3]; v[o + 4] = p[4]; v[o + 5] = n.x; v[o + 6] = n.y; v[o + 7] = n.z; int w = Math.round(255 * ss(-1.5f, 1.2f, p[1])); bn[k * 4 + 1] = 1; wt[k * 4] = (byte) (255 - w); wt[k * 4 + 1] = (byte) w; }
        return new Gpu.Mesh(v, bn, wt, null, Gpu.quads(k));
    }
    /** рука в перчатке или без: fore и hand — предплечье и кисть у запястья (y вдоль, точки модели); arm — предплечье голое, рисуется вместе с кистью */
    private static void mitt(PoseStack ps, int light, int ov, Matrix4f fore, Matrix4f hand, float thick, Fit f, boolean arm, boolean cuff, float[] t, float c) {
        if (bareHand == null) { bareHand = loft(-1.6f, LEN, 0, false, false, .12f, .62f); bareArm = loft(-5.2f, LEN, 0, false, false, .12f, .62f); halfGlove = loft(-.25f, 2.66f, .10f, true, true, .76f, .96f); fullGlove = loft(-1.2f, LEN + .07f, .07f, true, false, .76f, .97f); knitCuff = loft(-1.75f, -.35f, .40f, true, true, .1f, .8f); }
        Gpu.bones[0].set(fore).scale(thick, 1, thick); Gpu.bones[1].set(hand).scale(thick, 1, thick); Gpu.man = false; Gpu.d0 = Gpu.d1 = Gpu.d2 = Gpu.mask = 0; Gpu.pose(ps.last(), light, ov, true, 2);
        boolean full = f.kind != null && (f.rubber() || "full".equals(f.kind)); float g = f.rubber() ? .74f : .56f, gl = f.rubber() ? .05f : .012f;
        if (!full || arm) Gpu.draw(arm ? bareArm : bareHand, Body.shared("paw_smooth.jpg"), false, .85f * t[0] * c, .64f * t[1] * c, .515f * t[2] * c, .20f, 5, .02f, false);
        if (f.kind != null) Gpu.draw(full ? fullGlove : halfGlove, Body.shared("paw_glove.jpg"), false, f.r * g, f.g * g, f.b * g, .3f, 6, gl, true);
        if (cuff) { float k = f.kind == null ? .33f : .93f; Gpu.draw(knitCuff, Body.shared("snood.jpg"), false, f.kind == null ? k : f.r * k, f.kind == null ? k : f.g * k, f.kind == null ? k : f.b * k, 0, 1, 0, false); }
    }
    /** кисть той же ширины, что рукав, и продолжает предплечье (лишь немного доворачивается за хватом); arm — плечевые кости тела, be — дополнение позы */
    static void third(PoseStack ps, int light, int ov, float[] be, Matrix4f[] arm, float[] tint, Fit fit, boolean fore, int hide) {
        final float k = .93f;
        for (int s = 0; s < 2; s++) {
            if ((hide >> s & 1) != 0) continue; int o = 17 + s * 7; float grip = Math.max(be[31 + s], Mth.clamp((be[33 + s] - .3f) / .5f, 0, 1)); 
            Matrix4f f = arm[s].translate(0, Body.ELBOW / 16, 0, new Matrix4f()).rotateX(-be[2 + s]).translate(0, 4.6f / 16, 0); Vector3f d0 = f.transformDirection(new Vector3f(0, 1, 0)).normalize(), d1 = new Vector3f(H0).rotate(new Quaternionf(be[o + 3], be[o + 4], be[o + 5], be[o + 6]).normalize()).normalize(), w = f.getTranslation(new Vector3f()); if (s == 1) d1.x = -d1.x;
            Matrix4f h = new Matrix4f().translation(w).rotate(new Quaternionf().slerp(new Quaternionf().rotationTo(d0, d1), .45f)).mul(new Matrix4f().set(f.get3x3(new Matrix3f()))).scale(1 / 16f).translate(s == 0 ? .04f : -.04f, 0, .06f);
            mitt(ps, light, ov, new Matrix4f().translation(w).mul(new Matrix4f().set(f.get3x3(new Matrix3f()))).scale(1 / 16f).translate(s == 0 ? .04f : -.04f, 0, .06f), h, 1, fit, fore, false, tint, k);
        }
    }
    // ------------------------------------------------------------ рука перед камерой — та же, что у персонажа: рукав его одежды и кисть-брусок
    /** можно ли рисовать такую руку: человек в одежде, видеокарта готова */
    public static boolean blockReady(MultiBufferSource buf, LivingEntity e) { if (!Conf.on || !Gpu.ready(buf)) return false; String w = Faces.wearOf(e); return w != null && Body.of(w) != null; }
    /** длина плеча, предплечья и кисти в блоках сетки */
    public static final float UPPER = Body.ELBOW / 16, FORE = 4.6f / 16, PAW = 2.6f / 16;
    private static final Matrix4f[] LB = {new Matrix4f(), new Matrix4f(), new Matrix4f()};
    private static Matrix4f bone(Matrix4f m, Vector3f o, Vector3f x, Vector3f y, float sx, float sy, float jx, float jy) { Vector3f z = new Vector3f(x).cross(y); return m.set(x.x * sx, x.y * sx, x.z * sx, 0, y.x * sy, y.y * sy, y.z * sy, 0, z.x * sx, z.y * sx, z.z * sx, 0, o.x, o.y, o.z, 1).translate(-jx, -jy, 0); }
    /**
     * Всё в осях ps. sh — плечо, w — запястье, hand — куда смотрит кисть, palm — куда ладонь, pole — куда торчит локоть; scale — блоков на 16 точек модели, thick — толщина (1 — как у тела);
     * elbow — если локоть уже известен (рука на оружии), иначе null.
     */
    public static void block(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, boolean left, Vector3f sh, Vector3f w, Vector3f hand, Vector3f palm, Vector3f pole, Vector3f elbow, float scale, float thick, float grip) {
        String wear = Faces.wearOf(e); Body b = wear == null ? null : Body.of(wear); if (b == null) return; float lu = UPPER * scale, lf = FORE * scale; Vector3f S = new Vector3f(sh), E, d = new Vector3f(w).sub(S);
        if (elbow != null) { E = new Vector3f(elbow); d.set(E).sub(S); float l = d.length(); if (l > lu * 1.6f) S.set(E).sub(d.mul(lu * 1.6f / l)); }
        else {
            float len = Math.max(1e-4f, d.length()), max = (lu + lf) * .985f; d.div(len); if (len > max) { S.set(w).sub(new Vector3f(d).mul(max)); len = max; } len = Math.max(len, Math.abs(lu - lf) + .02f * scale);
            float a = (lu * lu - lf * lf + len * len) / (2 * len), h = (float) Math.sqrt(Math.max(0, lu * lu - a * a)); Vector3f pp = new Vector3f(pole).sub(new Vector3f(d).mul(pole.dot(d))); if (pp.lengthSquared() < 1e-6f) pp.set(0, -1, 0); pp.normalize(); E = new Vector3f(S).add(new Vector3f(d).mul(a)).add(pp.mul(h));
        }
        Vector3f y0 = new Vector3f(E).sub(S), y1 = new Vector3f(w).sub(E); float l0 = Math.max(1e-4f, y0.length()), l1 = Math.max(1e-4f, y1.length()); y0.div(l0); y1.div(l1);
        // ось локтя: предплечье гнётся к −z своей кости, x = y × z
        Vector3f z0 = new Vector3f(y0).mul(y1.dot(y0)).sub(y1); if (z0.lengthSquared() < 1e-5f) z0.set(pole).sub(new Vector3f(y0).mul(pole.dot(y0))); z0.normalize(); Vector3f x = new Vector3f(y0).cross(z0).normalize(); float k = scale * thick, jx = (left ? 4.9f : -4.9f) / 16, jy = 1.7f / 16;
        bone(LB[0], S, x, y0, k, scale * l0 / lu, jx, jy); bone(LB[1], E, x, y1, k, scale * l1 / lf, jx, jy + UPPER);
        // рукав квадратный: за ладонью доворачивается не больше чем на пол-грани
        Vector3f pn = new Vector3f(palm).mul(left ? -1 : 1), z1 = new Vector3f(x).cross(y1); float tw = (float) Math.atan2(-pn.dot(z1), pn.dot(x)), q = Mth.HALF_PI; tw -= Math.round(tw / q) * q; LB[2].set(LB[1]).translate(jx, 0, 0).rotateY(tw).translate(-jx, 0, 0);
        for (int i = 0; i < 3; i++) Gpu.bones[i].set(LB[i]); Gpu.man = false; Gpu.d0 = Gpu.d1 = Gpu.d2 = Gpu.mask = 0; int ov = OverlayTexture.NO_OVERLAY; Gpu.pose(ps.last(), light, ov, true, 3);
        Gpu.Mesh[] m = b.limb(left ? 1 : 0); boolean cover = Faces.covered(e); Fit f = fit(wear, cover); float[] t = Body.tint(Faces.id(e)); final float c = .93f; Gpu.draw(m[0], b.tex(), false, 1, 1, 1, .12f, 30, 0, true); Gpu.draw(m[1], Body.shared("skin.jpg"), false, t[0] * c, t[1] * c, t[2] * c, .35f, 30, .03f, false);
        // кисть продолжает предплечье и доворачивается за хватом, но не ломается в запястье
        Vector3f h = new Vector3f(hand).normalize(); Quaternionf r = new Quaternionf().rotationTo(y1, h); float an = r.angle(); if (an > .75f) r = new Quaternionf().slerp(r, .75f / an); Vector3f py = new Vector3f(y1).rotate(r), px = new Vector3f(x).rotateAxis(tw, y1.x, y1.y, y1.z).rotate(r), pz = new Vector3f(px).cross(py); float s = scale / 16;
        Matrix4f hm = new Matrix4f(px.x * s, px.y * s, px.z * s, 0, py.x * s, py.y * s, py.z * s, 0, pz.x * s, pz.y * s, pz.z * s, 0, w.x, w.y, w.z, 1); boolean full = f.rubber() || "full".equals(f.kind); float len = Mth.lerp(grip, 3.0f, 2.6f), g = f.rubber() ? .74f : .56f;
        Vector3f cz = new Vector3f(x).rotateAxis(tw, y1.x, y1.y, y1.z), cw = new Vector3f(cz).cross(y1); Matrix4f cm = new Matrix4f(cz.x * s, cz.y * s, cz.z * s, 0, y1.x * s, y1.y * s, y1.z * s, 0, cw.x * s, cw.y * s, cw.z * s, 0, w.x, w.y, w.z, 1);
        mitt(ps, light, ov, cm, hm, thick, f, b.bareFore, f.full, t, c);
    }
    /** смесь двух поз пальцев */
    public static float[] mix(float[] out, float[] a, float[] b, float t) { for (int i = 0; i < 20; i++) out[i] = a[i] + (b[i] - a[i]) * t; return out; }
}
