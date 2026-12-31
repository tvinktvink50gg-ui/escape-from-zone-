package ru.tvink.stalface.client;

import com.google.gson.JsonParser;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import ru.tvink.stalface.StalFace;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.InputStreamReader;
import java.util.HashMap;
import java.util.Map;

/** Человек в одежде вместо коробки: одна сетка на всё тело, вершины тянутся за двумя костями сразу — плечи и бёдра без щелей. */
public final class Body {
    /** на вершину 14 чисел: место, развёртка, нормаль, кости a и b, вес a, сдвиг в кулак */
    private record Lod(float[] cloth, float[] skin, float[] glove, float[] bare, Gpu.Mesh[] gpu) {}   // bare — кожа без кистей: вблизи кисти рисует Arm
    private final Lod[] lod = new Lod[3]; private ResourceLocation tex;
    private static final Map<String, Body> ALL = new HashMap<>(); private static float[][] tints;
    private static final int ROW = 14;
    /** начала костей в покое: голова, торс, руки, ноги (1/16 блока) */
    private static final float[][] REST = {{0, 0, 0}, {0, 0, 0}, {-4.9f, 1.7f, 0}, {4.9f, 1.7f, 0}, {-1.95f, 11.2f, 0}, {1.95f, 11.2f, 0}};
    static final float KNEE = 7.4f, ELBOW = 4.9f, BAND = 1.7f;

    private static final java.util.Set<String> LIKE_CAMO = java.util.Set.of("duty", "black", "snow", "digital", "guard", "tan", "green", "birch");
    /** чья сетка: расцветки делят одну */
    private static String geo(String id) { return id.startsWith("chem") ? "chem" : LIKE_CAMO.contains(id) ? "camo" : id; }

    static Body of(String id) {
        if (ALL.containsKey(id)) return ALL.get(id);
        Body b = null; var rm = Minecraft.getInstance().getResourceManager();
        try (var in = new DataInputStream(new BufferedInputStream(rm.open(new ResourceLocation("stalface", "body/" + geo(id) + ".bin")), 1 << 16)); var im = rm.open(new ResourceLocation("stalface", "textures/body/" + id + ".jpg"))) {
            if (in.readInt() != 0x53544234) throw new IllegalStateException("не тело"); b = new Body(); int n = in.readInt();
            for (int l = 0; l < n; l++) { float[][] p = {new float[in.readInt() * ROW], new float[in.readInt() * ROW], new float[in.readInt() * ROW]}; for (float[] x : p) for (int i = 0; i < x.length; i++) x[i] = in.readFloat(); b.lod[l] = new Lod(p[0], p[1], p[2], bare(p[1]), new Gpu.Mesh[7]); }
            for (float[] v = b.lod[0].bare; n > 0; n = 0) for (int i = 0; i < v.length; i += ROW) if (v[i + 8] >= 2 && v[i + 8] <= 3 && Math.abs(v[i + 1] * 16 - 8) < 1) b.bareFore = true;
            b.tex = new ResourceLocation("stalface", "body/" + id); Minecraft.getInstance().getTextureManager().register(b.tex, new Soft(NativeImage.read(NativeImage.Format.RGBA, im)));
        } catch (Exception e) { StalFace.LOG.error("тело {}", id, e); b = null; }
        ALL.put(id, b); return b;
    }
    /** рука сужается к запястью, а рваный край сетки у кисти прячется внутрь кулака или манжеты */
    private static void cuff(float[] v, int o, int k, float slim) { float y = v[o + 1] * 16; if (y < 7.4f) return; float q = (1 - slim * ss(7.4f, 10.0f, y)) * (1 - .45f * ss(10.2f, 10.7f, y)), x0 = (k == 2 ? -4.9f : 4.9f) / 16; v[o] = x0 + (v[o] - x0) * q; v[o + 2] *= q; if (y > 10.7f) v[o + 1] = (10.7f + (y - 10.7f) * .3f) / 16; }
    private static float[] bare(float[] v) {
        float[] r = new float[v.length]; int n = 0, q = ROW * 4; for (int i = 0; i + q <= v.length; i += q) { boolean hand = true; for (int j = 0; j < 4; j++) { int o = i + j * ROW; if (v[o + 8] < 2 || v[o + 8] > 3 || v[o + 1] * 16 < 10.7f) hand = false; } if (!hand) { System.arraycopy(v, i, r, n, q); for (int j = 0; j < 4; j++) if ((int) r[n + j * ROW + 8] >= 2 && (int) r[n + j * ROW + 8] <= 3) cuff(r, n + j * ROW, (int) r[n + j * ROW + 8], .30f); n += q; } } return java.util.Arrays.copyOf(r, n);
    }
    /** кожа одних рук: от первого лица шея торчит из ворота обрубком, вместо неё — нутро воротника */
    private static float[] limbs(float[] v) {
        float[] r = new float[v.length]; int n = 0, q = ROW * 4; for (int i = 0; i + q <= v.length; i += q) { boolean arm = true; for (int j = 0; j < 4; j++) { float k = v[i + j * ROW + 8]; if (k < 2 || k > 3) arm = false; } if (arm) { System.arraycopy(v, i, r, n, q); n += q; } } return java.util.Arrays.copyOf(r, n);
    }
    /** рука отдельно (s: 0 — правая, 1 — левая): рукав и кожа; кости 0 — плечо, 1 — предплечье, 2 — его низ у кисти */
    private final Gpu.Mesh[][] limb = new Gpu.Mesh[2][];
    /** предплечье голое: от первого лица его рисует ровный брусок (Arm.block), сетка кончается под рукавом */
    boolean bareFore; private static float[] upper(float[] v) {
        float[] r = new float[v.length]; int n = 0, q = ROW * 4; for (int i = 0; i + q <= v.length; i += q) { boolean low = true; for (int j = 0; j < 4; j++) if (v[i + j * ROW + 1] * 16 < 6.7f || v[i + j * ROW + 8] < 2 || v[i + j * ROW + 8] > 3) low = false; if (!low) { System.arraycopy(v, i, r, n, q); n += q; } } return java.util.Arrays.copyOf(r, n);
    }
    Gpu.Mesh[] limb(int s) {
        if (limb[s] != null) return limb[s]; Gpu.Mesh[] r = new Gpu.Mesh[2]; float[][] src = {lod[0].cloth, bareFore ? upper(lod[0].bare) : lod[0].bare}; int q = ROW * 4;
        for (int m = 0; m < 2; m++) {
            float[] a = src[m]; int n = 0; float[] v = new float[a.length / ROW * 8]; byte[] b = new byte[v.length / 2], w = new byte[v.length / 2];
            for (int i = 0; i + q <= a.length; i += q) { boolean in = true; for (int j = 0; j < 4; j++) if ((int) a[i + j * ROW + 8] != 2 + s) in = false; if (!in) continue; for (int j = 0; j < 4; j++) { int o = i + j * ROW; System.arraycopy(a, o, v, n * 8, 8); if (m == 0) cuff(v, n * 8, 2 + s, .13f); float y = a[o + 1] * 16 - REST[2][1], e = ss(ELBOW - BAND, ELBOW + BAND, y), t = e * ss(6.2f, 9.2f, y); b[n * 4 + 1] = 1; b[n * 4 + 2] = 2; int c1 = Math.round((e - t) * 255), c2 = Math.round(t * 255); w[n * 4] = (byte) (255 - c1 - c2); w[n * 4 + 1] = (byte) c1; w[n * 4 + 2] = (byte) c2; n++; } }
            if (n > 0) r[m] = new Gpu.Mesh(java.util.Arrays.copyOf(v, n * 8), java.util.Arrays.copyOf(b, n * 4), java.util.Arrays.copyOf(w, n * 4), null, Gpu.quads(n));
        }
        return limb[s] = r;
    }
    ResourceLocation tex() { return tex; }
    /** кожа голых рук ниже плеча: у закрытой одежды всё, что выше, — под тканью */
    private static float[] sleeves(float[] v) {
        float[] r = new float[v.length]; int n = 0, q = ROW * 4; for (int i = 0; i + q <= v.length; i += q) { boolean arm = true; for (int j = 0; j < 4; j++) { float k = v[i + j * ROW + 8]; if (k < 2 || k > 3 || v[i + j * ROW + 1] * 16 < 4.2f) arm = false; } if (arm) { System.arraycopy(v, i, r, n, q); n += q; } } return java.util.Arrays.copyOf(r, n);
    }
    /** кожа туловища (шея в вороте) — без рук */
    private static float[] trunk(float[] v) {
        float[] r = new float[v.length]; int n = 0, q = ROW * 4; for (int i = 0; i + q <= v.length; i += q) { boolean arm = true; for (int j = 0; j < 4; j++) { float k = v[i + j * ROW + 8]; if (k < 2 || k > 3 || v[i + j * ROW + 1] * 16 < 4.2f) arm = false; } if (!arm) { System.arraycopy(v, i, r, n, q); n += q; } } return java.util.Arrays.copyOf(r, n);
    }
    static void clear() { for (Body b : ALL.values()) if (b != null) for (Gpu.Mesh[] l : b.limb) if (l != null) for (var m : l) if (m != null) m.free(); for (Body b : ALL.values()) if (b != null) for (Lod l : b.lod) if (l != null) for (var m : l.gpu) if (m != null) m.free(); ALL.clear(); tints = null; Arm.clear(); }
    static float[] tint(int face) {
        if (tints == null) try (var r = new InputStreamReader(Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalface", "tints.json")))) { var a = JsonParser.parseReader(r).getAsJsonArray(); tints = new float[a.size()][3]; for (int i = 0; i < tints.length; i++) for (int c = 0; c < 3; c++) tints[i][c] = a.get(i).getAsJsonArray().get(c).getAsFloat(); } catch (Exception e) { tints = new float[0][]; }
        return face < tints.length ? tints[face] : new float[]{1, 1, 1};
    }

    /** общая кожа и перчатки (arm.py) */
    static final ResourceLocation SKIN = new ResourceLocation("stalface", "human/skin.jpg"); static final Map<String, ResourceLocation> SHARED = new HashMap<>();
    static ResourceLocation shared(String name) {
        return SHARED.computeIfAbsent(name, k -> { var r = new ResourceLocation("stalface", "shared/" + k.replace('.', '_')); try (var in = Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalface", "human/" + k))) { Minecraft.getInstance().getTextureManager().register(r, new Soft(NativeImage.read(NativeImage.Format.RGBA, in))); } catch (Exception e) { StalFace.LOG.error("картинка {}", k, e); } return r; });
    }
    private static final PoseStack TMP = new PoseStack();
    /** место кости без масштаба, относительно тела */
    static Matrix4f local(ModelPart p) { float sx = p.xScale, sy = p.yScale, sz = p.zScale; p.xScale = p.yScale = p.zScale = 1; TMP.pushPose(); p.translateAndRotate(TMP); p.xScale = sx; p.yScale = sy; p.zScale = sz; Matrix4f m = new Matrix4f(TMP.last().pose()); TMP.popPose(); return m; }
    /** кости и сгибы — в Gpu; own — сетка в координатах всего тела (не кости) */
    public static void bones(ModelPart[] b, float[] be, boolean gear, float band) {
        boolean x = be != null && be.length > 38 && be[6] > 0; Gpu.man = true;
        for (int i = 0; i < 6; i++) {
            Gpu.bones[i].set(local(b[i])); boolean arm = i == 2 || i == 3; float q = be == null || i < 2 ? 0 : be[i]; int o = i * 4, s = i & 1; for (int c = 0; c < 3; c++) Gpu.joint[o + c] = REST[i][c] / 16; Gpu.joint[o + 3] = (i == 1 ? gear ? 6.6f : 5.2f : arm ? ELBOW : KNEE) / 16; Gpu.bend[o] = arm ? -q : q; Gpu.bend[o + 1] = i == 1 ? (gear ? 10.6f : 9.8f) / 16 : band / 16;
            Gpu.bend[o + 2] = !x || i < 2 || arm ? 0 : be[13 + s]; Gpu.bend[o + 3] = !x || i < 2 ? 0 : arm ? be[37 + s] : be[15 + s];
        }
        if (x) pelvis(Gpu.bones[6], be); else Gpu.bones[6].set(Gpu.bones[1]);
    }
    /** таз (блоки): поясница гнётся между ним и грудью */
    static Matrix4f pelvis(Matrix4f m, float[] be) { return m.translation(be[7] / 16, be[8] / 16, be[9] / 16).rotate(new org.joml.Quaternionf().rotationZYX(be[12], be[11], be[10])); }
    /** от первого лица руки прячутся в плечо: 1 — правая, 2 — левая */
    static int hide;
    /** спрятать руки (их рисует stalarms перед камерой): всё, что на них держится, стягивается внутрь груди, плечо остаётся закрытым */
    public static void tuck(PoseStack ps) {
        Gpu.cutR = Gpu.cutL = 9; for (int i = 0; i < 2; i++) if ((hide >> i & 1) != 0) { if (FirstPerson.join(ps.last().pose(), i)) { if (i == 0) Gpu.cutR = 5.1f / 16; else Gpu.cutL = 5.1f / 16; } else stub(i); }
    }
    private static void stub(int i) { Gpu.bones[2 + i].set(Gpu.bones[1]).translate((i == 0 ? -3.2f : 3.2f) / 16, 2.9f / 16, .4f / 16).scale(0); }
    public static boolean tucked(int bone) { return bone > 1 && bone < 4 && (hide >> bone - 2 & 1) != 0; }

    /** bones — голова, торс, руки, ноги; bend — сгиб локтей и коленей (как у stalnpc) или null */
    void draw(PoseStack ps, MultiBufferSource buf, int light, int ov, int l, ModelPart[] bones, float[] bend, float fistR, float fistL, int face, String wear, String gun) {
        float[] t = tint(face); Lod d = lod[Math.min(l, 2)]; boolean cover = Faces.covered(); Arm.Fit f = Arm.fit(wear, cover); float k = .93f;
        if (Gpu.ready(buf)) {
            boolean fine = bend != null && bend.length > 38 && bend[6] > 0 && Arm.loaded();   // кисти ставит Arm.third
            float[][] src = {d.cloth, d.skin, d.glove, bareFore && d.gpu[3] == null ? upper(d.bare) : d.bare}; for (int i = 0; i < 4; i++) if (d.gpu[i] == null && src[i].length > 0) d.gpu[i] = upload(src[i]); boolean own = FirstPerson.now; if (own && !cover && d.gpu[4] == null) d.gpu[4] = upload(limbs(d.bare)); if (cover && d.gpu[5] == null) { d.gpu[5] = upload(trunk(d.bare)); d.gpu[6] = upload(sleeves(d.bare)); }
            bones(bones, bend, false, BAND); if (own) FirstPerson.shoulders(ps.last().pose()); tuck(ps);
            Gpu.d0 = fistR; Gpu.d1 = fistL; Gpu.d2 = 0; Gpu.mask = 0; Gpu.pose(ps.last(), light, ov, false, 7);
            Gpu.draw(d.gpu[0], tex, false, 1, 1, 1, l == 0 ? .8f : 0, 26, 0, true); if (cover && !own) Gpu.draw(d.gpu[5], shared("snood.jpg"), false, f.r() * 1.1f, f.g() * 1.1f, f.b() * 1.1f, l == 0 ? .8f : 0, 30, 0, true); if (hide != 3) Gpu.draw(d.gpu[cover ? 6 : own ? 4 : fine ? 3 : 1], shared("skin.jpg"), false, t[0] * k, t[1] * k, t[2] * k, l == 0 ? 1 : 0, 34, .035f, false);
            if (fine) { Matrix4f[] el = {new Matrix4f(Gpu.bones[2]), new Matrix4f(Gpu.bones[3])}; Arm.third(ps, light, ov, bend, el, t, f, bareFore && !cover, hide); } else if (d.gpu[2] != null) Gpu.draw(d.gpu[2], f.tex(), false, f.r(), f.g(), f.b(), l == 0 ? .8f : 0, 9, f.rubber() ? .05f : .012f, true); return;
        }
        Matrix4f[] M = new Matrix4f[6]; Matrix3f[] N = new Matrix3f[6];
        for (int i = 0; i < 6; i++) { ModelPart p = bones[i]; float sx = p.xScale, sy = p.yScale, sz = p.zScale; p.xScale = p.yScale = p.zScale = 1; ps.pushPose(); p.translateAndRotate(ps); p.xScale = sx; p.yScale = sy; p.zScale = sz; M[i] = new Matrix4f(ps.last().pose()); N[i] = new Matrix3f(ps.last().normal()); ps.popPose(); if (tucked(i)) { M[i].set(M[1]).translate((i == 2 ? -3.2f : 3.2f) / 16, 2.9f / 16, .4f / 16).scale(0); N[i].set(N[1]); } }
        boolean x = bend != null && bend.length > 38 && bend[6] > 0; if (x) { ps.pushPose(); ps.mulPoseMatrix(pelvis(new Matrix4f(), bend)); PM.set(ps.last().pose()); PN.set(new Matrix3f(ps.last().pose())); ps.popPose(); } else { PM.set(M[1]); PN.set(N[1]); }
        put(buf.getBuffer(RenderType.entityCutoutNoCull(tex)), d.cloth, M, N, bend, 0, 0, light, ov, 255, 255, 255); put(buf.getBuffer(RenderType.entityCutoutNoCull(shared("skin.jpg"))), d.skin, M, N, bend, fistR, fistL, light, ov, c(t[0] * k), c(t[1] * k), c(t[2] * k));
        if (d.glove.length > 0) put(buf.getBuffer(RenderType.entityCutoutNoCull(f.tex())), d.glove, M, N, bend, fistR, fistL, light, ov, c(f.r()), c(f.g()), c(f.b()));
    }
    private static Gpu.Mesh upload(float[] r) {
        int n = r.length / ROW; float[] v = new float[n * 8], d = new float[n * 3]; byte[] b = new byte[n * 4], w = new byte[n * 4];
        for (int i = 0; i < n; i++) { int o = i * ROW; System.arraycopy(r, o, v, i * 8, 8); b[i * 4] = (byte) r[o + 8]; b[i * 4 + 1] = (byte) r[o + 9]; int a = Math.round(r[o + 10] * 255); w[i * 4] = (byte) a; w[i * 4 + 1] = (byte) (255 - a); System.arraycopy(r, o + 11, d, i * 3, 3); }
        return new Gpu.Mesh(v, b, w, d, Gpu.quads(n));
    }
    private static int c(float v) { return Math.max(0, Math.min(255, Math.round(v * 255))); }
    private static final float[] P = new float[6]; private static final Matrix4f PM = new Matrix4f(), TM = new Matrix4f(); private static final Matrix3f PN = new Matrix3f(), TN = new Matrix3f();
    static float ss(float a, float b, float v) { float t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); }
    private static void turnY(float[] p, float a) { float c = (float) Math.cos(a), s = (float) Math.sin(a), x = p[0], z = p[2]; p[0] = x * c + z * s; p[2] = -x * s + z * c; x = p[3]; z = p[5]; p[3] = x * c + z * s; p[5] = -x * s + z * c; }
    private static void turnX(float[] p, float a, float y0, float z0) { float c = (float) Math.cos(a), s = (float) Math.sin(a), y = p[1] - y0, z = p[2] - z0; p[1] = y0 + y * c - z * s; p[2] = z0 + y * s + z * c; y = p[4]; z = p[5]; p[4] = y * c - z * s; p[5] = y * s + z * c; }
    private static void put(VertexConsumer vc, float[] v, Matrix4f[] M, Matrix3f[] N, float[] bend, float fr, float fl, int light, int ov, int r, int g, int b) {
        for (int i = 0; i < v.length; i += ROW) {
            float X = 0, Y = 0, Z = 0, A = 0, B = 0, C = 0; int k0 = (int) v[i + 8], k1 = (int) v[i + 9]; float w0 = v[i + 10], f = k0 == 2 ? fr : k0 == 3 ? fl : 0;
            for (int j = 0; j < 2; j++) {
                int k = j == 0 ? k0 : k1; float w = j == 0 ? w0 : 1 - w0; if (w < .004f) continue; float[] q = REST[k], p = P;
                p[0] = (v[i] + f * v[i + 11]) * 16 - q[0]; p[1] = (v[i + 1] + f * v[i + 12]) * 16 - q[1]; p[2] = (v[i + 2] + f * v[i + 13]) * 16 - q[2]; p[3] = v[i + 5]; p[4] = v[i + 6]; p[5] = v[i + 7]; if (bend != null && k >= 2) bent(k, bend, p, BAND);
                float x = p[0] / 16, y = p[1] / 16, z = p[2] / 16; Matrix4f m = M[k]; Matrix3f n = N[k]; if (k == 1) { float t = ss(5.2f, 9.8f, p[1]); if (t > 0) { m = TM.set(m).lerp(PM, t); n = TN.set(n).lerp(PN, t); } }
                X += w * (m.m00() * x + m.m10() * y + m.m20() * z + m.m30()); Y += w * (m.m01() * x + m.m11() * y + m.m21() * z + m.m31()); Z += w * (m.m02() * x + m.m12() * y + m.m22() * z + m.m32());
                A += w * (n.m00() * p[3] + n.m10() * p[4] + n.m20() * p[5]); B += w * (n.m01() * p[3] + n.m11() * p[4] + n.m21() * p[5]); C += w * (n.m02() * p[3] + n.m12() * p[4] + n.m22() * p[5]);
            }
            float s = (float) Math.sqrt(A * A + B * B + C * C); s = s < 1e-5f ? 1 : 1 / s;
            vc.vertex(X, Y, Z).color(r, g, b, 255).uv(v[i + 3], v[i + 4]).overlayCoords(ov).uv2(light).normal(A * s, B * s, C * s).endVertex();
        }
    }
    /** точка кости (в её осях, точки модели) → согнутая: скрутка плеча и предплечья, локоть; носок, голеностоп, колено. То же считает human.vsh */
    public static void bent(int k, float[] X, float[] p, float band) {
        boolean arm = k < 4; int i = k & 1; float y = p[1];
        if (X.length > 38 && X[6] > 0) {
            if (arm) { float a = -X[37 + i] * (1 - ss(-.5f, 4.6f, y)); if (Math.abs(a) > 1e-3f) turnY(p, a); }
            else { float t = X[15 + i] * ss(-1.5f, -2.6f, p[2]) * ss(12.6f, 13.4f, y); if (t > 1e-3f) turnX(p, -t, 14.3f, -1.9f); float a = X[13 + i] * ss(12.2f, 13.5f, y); if (Math.abs(a) > 1e-3f) turnX(p, a, 13.15f, .25f); }
        }
        float j = arm ? ELBOW : KNEE, w = Math.max(0, Math.min(1, (y - j + band) / (2 * band))), q = (arm ? -X[k] : X[k]) * w; if (Math.abs(q) > 1e-3f) turnX(p, q, j, 0);
    }
}
