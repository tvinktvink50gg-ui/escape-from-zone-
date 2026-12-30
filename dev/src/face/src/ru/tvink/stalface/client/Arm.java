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
    static void clear() { for (int i = 0; i < 7; i++) { if (M[i] != null) M[i].free(); M[i] = null; } for (var m : SLEEVE.values()) if (m != null) m.free(); SLEEVE.clear(); if (paw != null) paw.free(); paw = null; fits = null; loaded = ok = false; for (var r : Body.SHARED.values()) Minecraft.getInstance().getTextureManager().release(r); Body.SHARED.clear(); }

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
    private static Gpu.Mesh paw;
    /** брусок со стороной 2 (от −1 до 1) и скруглёнными рёбрами */
    private static Gpu.Mesh block() {
        final int n = 6; final float r = .52f; float[] v = new float[6 * n * n * 32]; int o = 0; int[][] C = {{0, 0}, {1, 0}, {1, 1}, {0, 1}};
        for (int a = 0; a < 3; a++) for (int s = -1; s < 2; s += 2) for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) for (int c = 0; c < 4; c++) {
            int[] q = C[s > 0 ? c : 3 - c]; float[] p = new float[3], d = new float[3]; p[a] = s; p[(a + 1) % 3] = edge((i + q[0]) * 2f / n - 1); p[(a + 2) % 3] = edge((j + q[1]) * 2f / n - 1); float len = 0;
            for (int k = 0; k < 3; k++) { float in = Mth.clamp(p[k], r - 1, 1 - r); d[k] = p[k] - in; p[k] = in; len += d[k] * d[k]; } len = (float) Math.sqrt(len);
            for (int k = 0; k < 3; k++) { d[k] /= len; v[o + k] = p[k] + d[k] * r; v[o + 5 + k] = d[k]; } v[o + 3] = v[o + 2] * .48f + .5f; v[o + 4] = v[o] * .48f + .5f; o += 8;
        }
        int m = v.length / 8; byte[] b = new byte[m * 4], w = new byte[m * 4]; for (int i = 0; i < m; i++) w[i * 4] = (byte) 255; return new Gpu.Mesh(v, b, w, null, Gpu.quads(m));
    }
    private static Gpu.Mesh fist;
    /** тот же брусок с четырьмя сжатыми пальцами: x — вдоль кисти, y — поперёк пальцев, z — к ладони */
    private static float[] knuckle(int a, int s, float u, float w) {
        final float r = .50f; float[] p = new float[3], d = new float[3]; p[a] = s; p[(a + 1) % 3] = u; p[(a + 2) % 3] = w; float len = 0; for (int k = 0; k < 3; k++) { float in = Mth.clamp(p[k], r - 1, 1 - r); d[k] = p[k] - in; p[k] = in; len += d[k] * d[k]; } len = (float) Math.sqrt(len); for (int k = 0; k < 3; k++) { d[k] /= len; p[k] += d[k] * r; }
        float on = Math.max(ss(-.05f, .30f, p[0]), ss(-.55f, -.35f, p[0]) * ss(.2f, .7f, p[2])), y = p[1], g = 0; for (int k = -1; k < 2; k++) { float q = (y - k * .47f) / .075f; g = Math.max(g, (float) Math.exp(-q * q)); }
        float h = -.125f * g * on * ss(.98f, .80f, Math.abs(y)); float back = ss(-.3f, -.8f, p[2]); h += .035f * (float) Math.exp(-(p[0] - .22f) * (p[0] - .22f) / .035f) * back * (1 - g);          // костяшки
        h -= .05f * (float) Math.exp(-(p[0] - .28f) * (p[0] - .28f) / .006f) * ss(.55f, .9f, p[2]) * on;                                                               // сгиб пальцев к ладони
        for (int k = 0; k < 3; k++) p[k] += d[k] * h; return p;
    }
    private static float ss(float a, float b, float x) { float t = Mth.clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
    private static Gpu.Mesh fingers() {
        final int n = 26; float[] v = new float[6 * n * n * 32]; int o = 0; int[][] C = {{0, 0}, {1, 0}, {1, 1}, {0, 1}};
        for (int a = 0; a < 3; a++) for (int s = -1; s < 2; s += 2) for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) for (int c = 0; c < 4; c++) {
            int[] q = C[s > 0 ? c : 3 - c]; float u = (i + q[0]) * 2f / n - 1, w = (j + q[1]) * 2f / n - 1; float[] p = knuckle(a, s, u, w), u0 = knuckle(a, s, Math.max(-1, u - .03f), w), u1 = knuckle(a, s, Math.min(1, u + .03f), w), w0 = knuckle(a, s, u, Math.max(-1, w - .03f)), w1 = knuckle(a, s, u, Math.min(1, w + .03f));
            Vector3f N = new Vector3f(u1[0] - u0[0], u1[1] - u0[1], u1[2] - u0[2]).cross(w1[0] - w0[0], w1[1] - w0[1], w1[2] - w0[2]).normalize().mul(s); for (int k = 0; k < 3; k++) v[o + k] = p[k];
            v[o + 5] = N.x; v[o + 6] = N.y; v[o + 7] = N.z; v[o + 3] = p[1] * .30f + .5f; v[o + 4] = p[0] * .30f + .32f; o += 8;
        }
        int m = v.length / 8; byte[] b = new byte[m * 4], w = new byte[m * 4]; for (int i = 0; i < m; i++) w[i * 4] = (byte) 255; return new Gpu.Mesh(v, b, w, null, Gpu.quads(m));
    }
    /** кулак и большой палец: h — место кисти (y вдоль, z к ладони, x — к большому пальцу), len — длина */
    private static void fist(PoseStack ps, int light, int ov, Matrix4f h, float a, float b, float x, float z, String tex, float r, float g, float bl, float gloss) {
        if (fist == null) fist = fingers(); Gpu.bones[0].set(h).translate(0, (a + b) / 2, 0).rotateZ(Mth.HALF_PI).scale((b - a) / 2, x, z); Gpu.d0 = Gpu.d1 = Gpu.d2 = Gpu.mask = 0; Gpu.pose(ps.last(), light, ov, true, 1); Gpu.draw(fist, Body.shared(tex), false, r, g, bl, .25f, 6, gloss, false);
        Matrix4f t = new Matrix4f(h).translate(x * .76f, a + (b - a) * .20f, z * .50f).rotateX(.36f).rotateZ(.26f); paw(ps, light, ov, t, 0, (b - a) * .62f, x * .43f, z * .43f, tex, r, g, bl, gloss);
    }
    private static float edge(float t) { return Math.signum(t) * (float) Math.pow(Math.abs(t), .7); }
    /** кисть той же ширины, что рукав, и продолжает предплечье (лишь немного доворачивается за хватом); arm — плечевые кости тела, be — дополнение позы */
    static void third(PoseStack ps, int light, int ov, float[] be, Matrix4f[] arm, float[] tint, Fit fit, int hide) {
        final float k = .93f; if (paw == null) paw = block(); boolean full = fit.rubber() || "full".equals(fit.kind);
        for (int s = 0; s < 2; s++) {
            if ((hide >> s & 1) != 0) continue; int o = 17 + s * 7; float grip = Math.max(be[31 + s], Mth.clamp((be[33 + s] - .3f) / .5f, 0, 1)), len = Mth.lerp(grip, 3.0f, 2.6f);
            Matrix4f f = arm[s].translate(0, Body.ELBOW / 16, 0, new Matrix4f()).rotateX(-be[2 + s]).translate(0, 4.6f / 16, 0); Vector3f d0 = f.transformDirection(new Vector3f(0, 1, 0)).normalize(), d1 = new Vector3f(H0).rotate(new Quaternionf(be[o + 3], be[o + 4], be[o + 5], be[o + 6]).normalize()).normalize(), w = f.getTranslation(new Vector3f()); if (s == 1) d1.x = -d1.x;
            Matrix4f h = new Matrix4f().translation(w).rotate(new Quaternionf().slerp(new Quaternionf().rotationTo(d0, d1), .45f)).mul(new Matrix4f().set(f.get3x3(new Matrix3f()))).scale(1 / 16f).translate(s == 0 ? .04f : -.04f, 0, .06f);
            if (!full) paw(ps, light, ov, h, -.45f, len, 1.13f, 1.17f, "paw_skin.jpg", .85f * tint[0] * k, .64f * tint[1] * k, .515f * tint[2] * k, .02f);
            if (fit.kind != null) { float g = fit.rubber() ? .74f : .56f; paw(ps, light, ov, h, -.55f, full ? len + .05f : len * .55f, 1.17f, 1.21f, "paw_glove.jpg", fit.r * g, fit.g * g, fit.b * g, fit.rubber() ? .05f : .012f); }
        }
    }
    /** брусок от a до b вдоль руки, полуширины x и z (точки модели) */
    private static void paw(PoseStack ps, int light, int ov, Matrix4f h, float a, float b, float x, float z, String tex, float r, float g, float bl, float gloss) {
        Gpu.bones[0].set(h).translate(0, (a + b) / 2, 0).rotateZ(Mth.HALF_PI).scale((b - a) / 2, x, z); Gpu.d0 = Gpu.d1 = Gpu.d2 = Gpu.mask = 0; Gpu.pose(ps.last(), light, ov, true, 1); Gpu.draw(paw, Body.shared(tex), false, r, g, bl, 0, 1, gloss, false);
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
        if (paw == null) paw = block(); Vector3f h = new Vector3f(hand).normalize(); Quaternionf r = new Quaternionf().rotationTo(y1, h); float an = r.angle(); if (an > .95f) r = new Quaternionf().slerp(r, .95f / an); Vector3f py = new Vector3f(y1).rotate(r), px = new Vector3f(x).rotateAxis(tw, y1.x, y1.y, y1.z).rotate(r), pz = new Vector3f(px).cross(py); float s = scale / 16;
        Matrix4f hm = new Matrix4f(px.x * s, px.y * s, px.z * s, 0, py.x * s, py.y * s, py.z * s, 0, pz.x * s, pz.y * s, pz.z * s, 0, w.x, w.y, w.z, 1); boolean full = f.rubber() || "full".equals(f.kind); float len = Mth.lerp(grip, 3.0f, 2.6f), g = f.rubber() ? .74f : .56f;
        // настоящая ладонь: ближайшая к ней грань бруска; большой палец — сбоку от неё
        Vector3f pr = new Vector3f(palm).normalize(), fz = Math.abs(pr.dot(px)) > Math.abs(pr.dot(pz)) ? new Vector3f(px).mul(Math.signum(pr.dot(px))) : new Vector3f(pz).mul(pr.dot(pz) < 0 ? -1 : 1), fx = new Vector3f(py).cross(fz); float mx = left ? -s : s; Matrix4f fm = new Matrix4f(fx.x * mx, fx.y * mx, fx.z * mx, 0, py.x * s, py.y * s, py.z * s, 0, fz.x * s, fz.y * s, fz.z * s, 0, w.x, w.y, w.z, 1);
        Vector3f cz = new Vector3f(x).rotateAxis(tw, y1.x, y1.y, y1.z), cw = new Vector3f(cz).cross(y1); Matrix4f cm = new Matrix4f(cz.x * s, cz.y * s, cz.z * s, 0, y1.x * s, y1.y * s, y1.z * s, 0, cw.x * s, cw.y * s, cw.z * s, 0, w.x, w.y, w.z, 1);
        if (f.full) { float u = f.kind == null ? .22f : f.r * .62f, v = f.kind == null ? .22f : f.g * .62f, q2 = f.kind == null ? .22f : f.b * .62f; paw(ps, light, ov, cm, -1.35f, -.05f, 1.42f * thick, 1.48f * thick, "snood.jpg", u * 1.5f, v * 1.5f, q2 * 1.5f, 0); }   // манжета закрывает стык рукава и кисти
        else if (b.bareFore) paw(ps, light, ov, cm, -6.2f, .9f, 1.04f * thick, 1.08f * thick, "paw_smooth.jpg", .85f * t[0] * c, .64f * t[1] * c, .515f * t[2] * c, .02f);   // предплечье
        if (!full) fist(ps, light, ov, fm, f.full ? -.45f : -.7f, len, 1.13f * thick, 1.17f * thick, "paw_smooth.jpg", .85f * t[0] * c, .64f * t[1] * c, .515f * t[2] * c, .02f);
        if (f.kind != null && full) fist(ps, light, ov, fm, -.55f, len + .05f, 1.17f * thick, 1.23f * thick, "paw_glove.jpg", f.r * g, f.g * g, f.b * g, f.rubber() ? .05f : .012f); else if (f.kind != null) paw(ps, light, ov, hm, -.75f, len * .50f, 1.215f * thick, 1.255f * thick, "paw_glove.jpg", f.r * g, f.g * g, f.b * g, f.rubber() ? .05f : .012f);
    }
    /** смесь двух поз пальцев */
    public static float[] mix(float[] out, float[] a, float[] b, float t) { for (int i = 0; i < 20; i++) out[i] = a[i] + (b[i] - a[i]) * t; return out; }
}
