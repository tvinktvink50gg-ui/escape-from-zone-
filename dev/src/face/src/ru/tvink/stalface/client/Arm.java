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
    public static boolean ready(MultiBufferSource buf, LivingEntity e) { return Conf.on && Conf.body && Gpu.ready(buf) && load() && Faces.wearOf(e) != null; }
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
    private static final float[] G = new float[20];
    /**
     * Кисти от третьего лица: be — дополнение позы (Skel/Man: запястья, повороты, хват), arm — плечевые кости тела, gun — ид пушки. Кость тела до запястья рисует Body.
     */
    static void third(PoseStack ps, int light, int ov, float[] be, Matrix4f[] arm, String gun, float[] tint, Fit fit, int hide) {
        Holds.Gun g = Holds.of(gun); if (g == null) g = Holds.of(null); final float S = 17.72f / 16, k = .93f; boolean full = fit.rubber() || "full".equals(fit.kind);
        for (int s = 0; s < 2; s++) {
            if ((hide >> s & 1) != 0) continue; int o = 17 + s * 7; float on = be[31 + s], cu = be[33 + s]; float[] hold = g == null ? RELAXED : s == 0 ? g.fr() : g.fl();
            for (int i = 0; i < 20; i++) { float f = cu < .3f ? OPEN[i] + (RELAXED[i] - OPEN[i]) * cu / .3f : RELAXED[i] + (FIST[i] - RELAXED[i]) * (cu - .3f) / .7f; G[i] = f + (hold[i] - f) * on; } if (s == 0 && be[39] > 0) { G[6] += .30f * be[39]; G[7] += .18f * be[39]; }
            Vector3f W = new Vector3f(be[o], be[o + 1], be[o + 2]).div(16), E = arm[s].transformPosition(new Vector3f(0, Body.ELBOW / 16, 0)); if (s == 1) E.x = -E.x; Quaternionf q = new Quaternionf(be[o + 3], be[o + 4], be[o + 5], be[o + 6]).normalize();
            Matrix4f h = new Matrix4f().translation(W).rotate(q).scale(S).translate(-J[3].x, -J[3].y, -J[3].z); Vector3f d = new Vector3f(W).sub(E).normalize(), d0 = new Vector3f(J[3]).sub(J[1]).normalize().rotate(q);
            B[0].translation(W).rotate(new Quaternionf().rotationTo(d0, d).mul(q)).scale(S).translate(-J[3].x, -J[3].y, -J[3].z); B[1].set(B[0]); B[2].set(B[0]); B[3].set(h); fingers(h, G);
            for (int i = 0; i < 19; i++) { if (s == 1) Gpu.bones[i].scaling(-1, 1, 1).mul(B[i]); else Gpu.bones[i].set(B[i]); }
            Gpu.d0 = Gpu.d1 = Gpu.d2 = Gpu.mask = 0; Gpu.pose(ps.last(), light, ov, true, 19); Gpu.draw(fit.kind == null ? M[0] : full ? M[3] : M[1], Body.shared("skin.jpg"), false, tint[0] * k, tint[1] * k, tint[2] * k, 1, 34, .035f, false);
            if (fit.kind != null) Gpu.draw(M[fit.rubber() ? 6 : full ? 5 : 4], fit.tex(), false, fit.r, fit.g, fit.b, .8f, 14, fit.rubber() ? .05f : .012f, true);
        }
    }
    private static void fingers(Matrix4f hand, float[] f) {
        for (int i = 0; i < 5; i++) {
            int o = i * 4, j = 4 + i * 3; about(B[j].set(hand), new Quaternionf().rotationAxis(f[o + 1], AX[i][1]).mul(new Quaternionf().rotationAxis(f[o], AX[i][0])), J[j]);
            about(B[j + 1].set(B[j]), new Quaternionf().rotationAxis(f[o + 2], AX[i][0]), J[j + 1]); about(B[j + 2].set(B[j + 1]), new Quaternionf().rotationAxis(f[o + 3], AX[i][0]), J[j + 2]);
        }
    }
    /** смесь двух поз пальцев */
    public static float[] mix(float[] out, float[] a, float[] b, float t) { for (int i = 0; i < 20; i++) out[i] = a[i] + (b[i] - a[i]) * t; return out; }
}
