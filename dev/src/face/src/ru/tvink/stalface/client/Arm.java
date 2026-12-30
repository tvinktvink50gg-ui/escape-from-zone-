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
        String w = Faces.wearOf(e); Fit fit = fit(w); float[] t = Body.tint(Faces.id(e)); float k = .97f; Gpu.d0 = Gpu.d1 = Gpu.d2 = Gpu.mask = 0; Gpu.pose(ps.last(), light, OverlayTexture.NO_OVERLAY, true, 19); ResourceLocation skin = Body.shared("skin.jpg"); float bump = 1, tile = 34, gl = .045f;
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
    private static float edge(float t) { return Math.signum(t) * (float) Math.pow(Math.abs(t), .7); }
    /** кисть той же ширины, что рукав, и продолжает предплечье (лишь немного доворачивается за хватом); arm — плечевые кости тела, be — дополнение позы */
    static void third(PoseStack ps, int light, int ov, float[] be, Matrix4f[] arm, float[] tint, Fit fit, int hide) {
        final float k = .93f; if (paw == null) paw = block(); boolean full = fit.rubber() || "full".equals(fit.kind);
        for (int s = 0; s < 2; s++) {
            if ((hide >> s & 1) != 0) continue; int o = 17 + s * 7; float grip = Math.max(be[31 + s], Mth.clamp((be[33 + s] - .3f) / .5f, 0, 1)), len = Mth.lerp(grip, 3.0f, 2.6f);
            Matrix4f f = arm[s].translate(0, Body.ELBOW / 16, 0, new Matrix4f()).rotateX(-be[2 + s]).translate(0, 4.6f / 16, 0); Vector3f d0 = f.transformDirection(new Vector3f(0, 1, 0)).normalize(), d1 = new Vector3f(H0).rotate(new Quaternionf(be[o + 3], be[o + 4], be[o + 5], be[o + 6]).normalize()).normalize(), w = f.getTranslation(new Vector3f()); if (s == 1) d1.x = -d1.x;
            Matrix4f h = new Matrix4f().translation(w).rotate(new Quaternionf().slerp(new Quaternionf().rotationTo(d0, d1), .45f)).mul(new Matrix4f().set(f.get3x3(new Matrix3f()))).scale(1 / 16f).translate(s == 0 ? .04f : -.04f, 0, .06f);
            if (!full) paw(ps, light, ov, h, -.45f, len, 1.13f, 1.17f, "paw_skin.jpg", .785f * tint[0] * k, .598f * tint[1] * k, .474f * tint[2] * k, .02f);
            if (fit.kind != null) { float g = fit.rubber() ? .74f : .56f; paw(ps, light, ov, h, -.55f, full ? len + .05f : len * .55f, 1.20f, 1.26f, "paw_glove.jpg", fit.r * g, fit.g * g, fit.b * g, fit.rubber() ? .05f : .012f); }
        }
    }
    /** брусок от a до b вдоль руки, полуширины x и z (точки модели) */
    private static void paw(PoseStack ps, int light, int ov, Matrix4f h, float a, float b, float x, float z, String tex, float r, float g, float bl, float gloss) {
        Gpu.bones[0].set(h).translate(0, (a + b) / 2, 0).rotateZ(Mth.HALF_PI).scale((b - a) / 2, x, z); Gpu.d0 = Gpu.d1 = Gpu.d2 = Gpu.mask = 0; Gpu.pose(ps.last(), light, ov, true, 1); Gpu.draw(paw, Body.shared(tex), false, r, g, bl, 0, 1, gloss, false);
    }
    /** смесь двух поз пальцев */
    public static float[] mix(float[] out, float[] a, float[] b, float t) { for (int i = 0; i < 20; i++) out[i] = a[i] + (b[i] - a[i]) * t; return out; }
}
