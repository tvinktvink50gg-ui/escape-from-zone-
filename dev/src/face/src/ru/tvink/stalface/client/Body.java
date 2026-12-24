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
    private record Lod(float[] cloth, float[] skin, float[] glove, Gpu.Mesh[] gpu) {}
    private final Lod[] lod = new Lod[3]; private ResourceLocation tex;
    private static final Map<String, Body> ALL = new HashMap<>(); private static float[][] tints;
    private static final int ROW = 14;
    /** начала костей в покое: голова, торс, руки, ноги (1/16 блока) */
    private static final float[][] REST = {{0, 0, 0}, {0, 0, 0}, {-4.2f, 1.7f, 0}, {4.2f, 1.7f, 0}, {-1.95f, 11.2f, 0}, {1.95f, 11.2f, 0}};
    static final float KNEE = 7.4f, ELBOW = 4.9f, BAND = 1.7f;

    private static final java.util.Set<String> LIKE_CAMO = java.util.Set.of("duty", "black", "snow", "digital", "guard", "tan", "green", "birch");
    /** чья сетка: расцветки делят одну */
    private static String geo(String id) { return id.startsWith("chem") ? "chem" : LIKE_CAMO.contains(id) ? "camo" : id; }

    static Body of(String id) {
        if (ALL.containsKey(id)) return ALL.get(id);
        Body b = null; var rm = Minecraft.getInstance().getResourceManager();
        try (var in = new DataInputStream(new BufferedInputStream(rm.open(new ResourceLocation("stalface", "body/" + geo(id) + ".bin")), 1 << 16)); var im = rm.open(new ResourceLocation("stalface", "textures/body/" + id + ".jpg"))) {
            if (in.readInt() != 0x53544234) throw new IllegalStateException("не тело"); b = new Body(); int n = in.readInt();
            for (int l = 0; l < n; l++) { float[][] p = {new float[in.readInt() * ROW], new float[in.readInt() * ROW], new float[in.readInt() * ROW]}; for (float[] x : p) for (int i = 0; i < x.length; i++) x[i] = in.readFloat(); b.lod[l] = new Lod(p[0], p[1], p[2], new Gpu.Mesh[3]); }
            b.tex = new ResourceLocation("stalface", "body/" + id); Minecraft.getInstance().getTextureManager().register(b.tex, new Soft(NativeImage.read(NativeImage.Format.RGBA, im)));
        } catch (Exception e) { StalFace.LOG.error("тело {}", id, e); b = null; }
        ALL.put(id, b); return b;
    }
    static void clear() { for (Body b : ALL.values()) if (b != null) for (Lod l : b.lod) if (l != null) for (var m : l.gpu) if (m != null) m.free(); ALL.clear(); tints = null; Arm.clear(); }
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
    public static void bones(ModelPart[] b, float[] be, boolean own, float band) {
        for (int i = 0; i < 6; i++) {
            Gpu.bones[i].set(local(b[i])); boolean arm = i == 2 || i == 3; float q = be == null || i < 2 ? 0 : be[i]; for (int c = 0; c < 3; c++) Gpu.joint[i * 4 + c] = own ? REST[i][c] / 16 : 0; Gpu.joint[i * 4 + 3] = (arm ? ELBOW : KNEE) / 16; Gpu.bend[i * 4] = arm ? -q : q; Gpu.bend[i * 4 + 1] = band / 16;
        }
    }
    /** от первого лица руки прячутся в плечо: 1 — правая, 2 — левая */
    static int hide;

    /** bones — голова, торс, руки, ноги; bend — сгиб локтей и коленей (как у stalnpc) или null */
    void draw(PoseStack ps, MultiBufferSource buf, int light, int ov, int l, ModelPart[] bones, float[] bend, float fistR, float fistL, int face, String wear) {
        float[] t = tint(face); Lod d = lod[Math.min(l, 2)]; Arm.Fit f = Arm.fit(wear); float k = .93f;
        if (Gpu.ready(buf)) {
            float[][] src = {d.cloth, d.skin, d.glove}; for (int i = 0; i < 3; i++) if (d.gpu[i] == null && src[i].length > 0) d.gpu[i] = upload(src[i]);
            bones(bones, bend, true, BAND); for (int i = 0; i < 2; i++) if ((hide >> i & 1) != 0) Gpu.bones[2 + i].scale(0);
            Gpu.d0 = fistR; Gpu.d1 = fistL; Gpu.d2 = 0; Gpu.mask = 0; Gpu.pose(ps.last(), light, ov, false, 6);
            Gpu.draw(d.gpu[0], tex, false, 1, 1, 1, l == 0 ? .8f : 0, 26, 0, true); Gpu.draw(d.gpu[1], shared("skin.jpg"), false, t[0] * k, t[1] * k, t[2] * k, l == 0 ? 1 : 0, 34, .035f, false);
            if (d.gpu[2] != null) Gpu.draw(d.gpu[2], f.tex(), false, f.r(), f.g(), f.b(), l == 0 ? .8f : 0, 9, f.rubber() ? .05f : .012f, true); return;
        }
        Matrix4f[] M = new Matrix4f[6]; Matrix3f[] N = new Matrix3f[6];
        for (int i = 0; i < 6; i++) { ModelPart p = bones[i]; float sx = p.xScale, sy = p.yScale, sz = p.zScale; p.xScale = p.yScale = p.zScale = 1; ps.pushPose(); p.translateAndRotate(ps); p.xScale = sx; p.yScale = sy; p.zScale = sz; M[i] = new Matrix4f(ps.last().pose()); N[i] = new Matrix3f(ps.last().normal()); ps.popPose(); }
        put(buf.getBuffer(RenderType.entityCutoutNoCull(tex)), d.cloth, M, N, bend, 0, 0, light, ov, 255, 255, 255); put(buf.getBuffer(RenderType.entityCutoutNoCull(shared("skin.jpg"))), d.skin, M, N, bend, fistR, fistL, light, ov, c(t[0] * k), c(t[1] * k), c(t[2] * k));
        if (d.glove.length > 0) put(buf.getBuffer(RenderType.entityCutoutNoCull(f.tex())), d.glove, M, N, bend, fistR, fistL, light, ov, c(f.r()), c(f.g()), c(f.b()));
    }
    private static Gpu.Mesh upload(float[] r) {
        int n = r.length / ROW; float[] v = new float[n * 8], d = new float[n * 3]; byte[] b = new byte[n * 4], w = new byte[n * 4];
        for (int i = 0; i < n; i++) { int o = i * ROW; System.arraycopy(r, o, v, i * 8, 8); b[i * 4] = (byte) r[o + 8]; b[i * 4 + 1] = (byte) r[o + 9]; int a = Math.round(r[o + 10] * 255); w[i * 4] = (byte) a; w[i * 4 + 1] = (byte) (255 - a); System.arraycopy(r, o + 11, d, i * 3, 3); }
        return new Gpu.Mesh(v, b, w, d, Gpu.quads(n));
    }
    private static int c(float v) { return Math.max(0, Math.min(255, Math.round(v * 255))); }
    private static final float[] P = new float[6];
    private static void put(VertexConsumer vc, float[] v, Matrix4f[] M, Matrix3f[] N, float[] bend, float fr, float fl, int light, int ov, int r, int g, int b) {
        for (int i = 0; i < v.length; i += ROW) {
            float X = 0, Y = 0, Z = 0, A = 0, B = 0, C = 0; int k0 = (int) v[i + 8], k1 = (int) v[i + 9]; float w0 = v[i + 10], f = k0 == 2 ? fr : k0 == 3 ? fl : 0;
            for (int j = 0; j < 2; j++) {
                int k = j == 0 ? k0 : k1; float w = j == 0 ? w0 : 1 - w0; if (w < .004f) continue; float[] q = REST[k], p = P;
                p[0] = (v[i] + f * v[i + 11]) * 16 - q[0]; p[1] = (v[i + 1] + f * v[i + 12]) * 16 - q[1]; p[2] = (v[i + 2] + f * v[i + 13]) * 16 - q[2]; p[3] = v[i + 5]; p[4] = v[i + 6]; p[5] = v[i + 7]; if (bend != null && k >= 2 && Math.abs(bend[k]) > 1e-3f) bent(k, bend[k], p);
                float x = p[0] / 16, y = p[1] / 16, z = p[2] / 16; Matrix4f m = M[k]; Matrix3f n = N[k];
                X += w * (m.m00() * x + m.m10() * y + m.m20() * z + m.m30()); Y += w * (m.m01() * x + m.m11() * y + m.m21() * z + m.m31()); Z += w * (m.m02() * x + m.m12() * y + m.m22() * z + m.m32());
                A += w * (n.m00() * p[3] + n.m10() * p[4] + n.m20() * p[5]); B += w * (n.m01() * p[3] + n.m11() * p[4] + n.m21() * p[5]); C += w * (n.m02() * p[3] + n.m12() * p[4] + n.m22() * p[5]);
            }
            float s = (float) Math.sqrt(A * A + B * B + C * C); s = s < 1e-5f ? 1 : 1 / s;
            vc.vertex(X, Y, Z).color(r, g, b, 255).uv(v[i + 3], v[i + 4]).overlayCoords(ov).uv2(light).normal(A * s, B * s, C * s).endVertex();
        }
    }
    /** тот же сгиб, что в NpcPose.bendPoint */
    private static void bent(int b, float bend, float[] p) {
        boolean arm = b < 4; float j = arm ? ELBOW : KNEE, w = Math.max(0, Math.min(1, (p[1] - j + BAND) / (2 * BAND))); if (w <= 0) return;
        double a = (arm ? -bend : bend) * w; float c = (float) Math.cos(a), s = (float) Math.sin(a), y = p[1] - j, z = p[2]; p[1] = j + y * c - z * s; p[2] = y * s + z * c; y = p[4]; z = p[5]; p[4] = y * c - z * s; p[5] = y * s + z * c;
    }
}
