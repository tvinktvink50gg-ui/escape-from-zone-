package ru.tvink.stalface.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import ru.tvink.stalface.StalFace;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.util.HashMap;
import java.util.Map;

/** Голова: три уровня детализации, части (0 кожа, 1–2 глаза, 3 ресницы, 4 волосы), смещения для закрытых век. */
public final class Head {
    record Part(int kind, float[] v, int[] bi, float[] bd, Gpu.Mesh[] gpu) {}

    final Part[][] lod = new Part[3][];
    final Vector3f[] eye = {new Vector3f(), new Vector3f()};
    ResourceLocation tex, hair;
    private long stamp;
    /** для разработки: config/stalface-dev/<ид>.bin и .png перечитываются на ходу */
    private static final java.nio.file.Path DEV = net.minecraftforge.fml.loading.FMLPaths.CONFIGDIR.get().resolve("stalface-dev"); private static final boolean dev = java.nio.file.Files.isDirectory(DEV); private static long next;
    private static final Map<Integer, Head> ALL = new HashMap<>();

    private Head(int id) throws java.io.IOException { tex = image(id, ".jpg"); hair = image(id, "_h.png"); }
    private static ResourceLocation image(int id, String end) throws java.io.IOException {
        var f = DEV.resolve(id + end);
        try (var in = dev && java.nio.file.Files.exists(f) ? java.nio.file.Files.newInputStream(f) : Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalface", "textures/" + id + end))) {
            var r = new ResourceLocation("stalface", "face/" + id + (end.startsWith("_") ? "h" : "")); Minecraft.getInstance().getTextureManager().register(r, new Soft(com.mojang.blaze3d.platform.NativeImage.read(com.mojang.blaze3d.platform.NativeImage.Format.RGBA, in))); return r;
        }
    }

    static Head of(int id) {
        java.nio.file.Path f = dev ? DEV.resolve(id + ".bin") : null; boolean own = dev && java.nio.file.Files.exists(f);
        if (own && System.currentTimeMillis() > next) { next = System.currentTimeMillis() + 1500; Head o = ALL.get(id); try { if (o != null && java.nio.file.Files.getLastModifiedTime(f).toMillis() != o.stamp) ALL.remove(id); } catch (Exception ignored) {} }
        if (ALL.containsKey(id)) return ALL.get(id);
        Head h = null;
        try (var in = new DataInputStream(new BufferedInputStream(own ? java.nio.file.Files.newInputStream(f) : Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalface", "heads/" + id + ".bin")), 1 << 16))) {
            if (in.readInt() != 0x53544631) throw new IllegalStateException("не лицо");
            h = new Head(id);
            if (own) h.stamp = java.nio.file.Files.getLastModifiedTime(f).toMillis();
            for (var e : h.eye) e.set(in.readFloat(), in.readFloat(), in.readFloat());
            int n = in.readInt();
            for (int l = 0; l < n; l++) {
                Part[] ps = h.lod[l] = new Part[in.readInt()];
                for (int p = 0; p < ps.length; p++) {
                    int kind = in.readInt(); float[] v = new float[in.readInt() * 8];
                    for (int i = 0; i < v.length; i++) v[i] = in.readFloat();
                    for (int i = 4; i < v.length; i += 8) v[i] = kind >= 3 ? v[i] * 3 - 2 : v[i] * 1.5f;            // картинка кожи и картинка волос — отдельно
                    int[] bi = new int[in.readInt()]; float[] bd = new float[bi.length * 3];
                    for (int i = 0; i < bi.length; i++) { bi[i] = in.readInt(); for (int c = 0; c < 3; c++) bd[i * 3 + c] = in.readFloat(); }
                    ps[p] = new Part(kind, v, bi, bd, new Gpu.Mesh[1]);
                }
            }
        } catch (Exception e) { StalFace.LOG.error("лицо {}", id, e); h = null; }
        ALL.put(id, h);
        return h;
    }
    /** грудь относительно головы (то же пространство, что у вершин головы): низ шеи остаётся у ворота, когда голова поворачивается */
    static final Matrix4f chest = new Matrix4f();
    /** насколько точка шеи держится за грудь; сзади раньше, под подбородком позже */
    static float neck(float y, float z) { y = y * 10.88f + .096f; z *= 10.88f; float f = ss(-1f, -2.4f, z); return ss(-1.6f + 1.0f * f, -.1f + .9f * f, y); }
    private static float ss(float a, float b, float x) { float t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }
    static void clear() { Under.clear(); if (snood != null) snood.free(); snood = null; for (Head h : ALL.values()) if (h != null) for (Part[] l : h.lod) for (Part p : l) if (p.gpu[0] != null) p.gpu[0].free(); ALL.clear(); }

    private static Gpu.Mesh upload(Part p) {
        int n = p.v.length / 8; float[] d = new float[n * 3]; for (int i = 0; i < p.bi.length; i++) System.arraycopy(p.bd, i * 3, d, p.bi[i] * 3, 3); byte[] b = new byte[n * 4], w = new byte[n * 4]; for (int i = 0; i < n; i++) { b[i * 4] = (byte) (p.kind == 1 || p.kind == 2 ? p.kind : 0); w[i * 4] = (byte) 255; if (p.kind == 0) { int c = Math.round(255 * neck(p.v[i * 8 + 1], p.v[i * 8 + 2])); w[i * 4] = (byte) (255 - c); b[i * 4 + 1] = 3; w[i * 4 + 1] = (byte) c; } }
        return new Gpu.Mesh(p.v, b, w, d, Gpu.quads(n));
    }
    private static Gpu.Mesh snood;
    /** горловина: низ держится за грудь, верх — за голову */
    static void snood(PoseStack ps, MultiBufferSource buf, int light, int ov, int l, float r, float g, float b) {
        float[] v = Snood.mesh(); ResourceLocation t = Body.shared("snood.jpg");
        if (Gpu.ready(buf)) {
            if (snood == null) { int n = v.length / 8; byte[] bi = new byte[n * 4], w = new byte[n * 4]; for (int i = 0; i < n; i++) { int c = Math.round(255 * Snood.chest(v[i * 8 + 1], v[i * 8 + 2])); bi[i * 4 + 1] = 1; w[i * 4] = (byte) (255 - c); w[i * 4 + 1] = (byte) c; } snood = new Gpu.Mesh(v, bi, w, null, Gpu.quads(n)); }
            Gpu.bones[0].identity(); Gpu.bones[1].set(chest); Gpu.man = false; Gpu.d0 = Gpu.d1 = Gpu.d2 = Gpu.mask = 0; Gpu.pose(ps.last(), light, ov, true, 2); Gpu.draw(snood, t, false, r, g, b, l == 0 ? .8f : 0, 30, 0, true); return;
        }
        VertexConsumer vc = buf.getBuffer(RenderType.entityCutoutNoCull(t)); Matrix4f M = ps.last().pose(); Matrix3f N = ps.last().normal(); Vector3f q = new Vector3f(); int R = (int) Math.min(255, r * 255), G = (int) Math.min(255, g * 255), B = (int) Math.min(255, b * 255);
        for (int i = 0; i < v.length; i += 8) { q.set(v[i], v[i + 1], v[i + 2]); float c = Snood.chest(v[i + 1], v[i + 2]); if (c > 0) q.lerp(chest.transformPosition(new Vector3f(q)), c); vc.vertex(M, q.x, q.y, q.z).color(R, G, B, 255).uv(v[i + 3], v[i + 4]).overlayCoords(ov).uv2(light).normal(N, v[i + 5], v[i + 6], v[i + 7]).endVertex(); }
    }
    /** blink 0…1; yaw/pitch — куда смотрят глаза, рад */
    void draw(PoseStack ps, MultiBufferSource buf, int light, int ov, int l, float blink, float yaw, float pitch, int gear, String on) {
        Part[] parts = lod[l]; Part[] under = on == null ? null : Under.of(this, on, l); if (under != null) { parts = under; gear &= ~2; }
        if (Gpu.ready(buf)) {
            Gpu.bones[0].identity(); for (int i = 0; i < 2; i++) Gpu.bones[1 + i].identity().translate(eye[i]).rotate(new Quaternionf().rotationYXZ(yaw, pitch, 0)).translate(-eye[i].x, -eye[i].y, -eye[i].z);
            Gpu.man = false; Gpu.bones[3].set(chest); java.util.Arrays.fill(Gpu.joint, 0); java.util.Arrays.fill(Gpu.bend, 0); Gpu.d0 = Gpu.d1 = 0; Gpu.d2 = blink; float m = under != null ? 0 : (gear & 4) != 0 ? 2 : (gear & 2) != 0 ? 1 : 0; Gpu.mask = m; Gpu.pose(ps.last(), light, ov, false, 4);
            for (int pass = 0; pass < 2; pass++) for (Part p : parts) {
                boolean soft = p.kind >= 3; if (soft != (pass == 1) || (gear & 1) != 0 && p.kind == 4 || (gear & 4) != 0 && p.kind > 0 && p.kind < 4) continue; if (p.gpu[0] == null) p.gpu[0] = upload(p);
                if (p.kind == 4 && m > 0) { Gpu.mask = 0; Gpu.pose(ps.last(), light, ov, false, 4); }
                Gpu.draw(p.gpu[0], soft ? hair : tex, soft, 1, 1, 1, p.kind == 0 && l == 0 ? .35f : 0, 42, p.kind == 0 ? .015f : p.kind < 3 ? .10f : p.kind == 4 ? .03f : 0, p.kind == 4);
            }
            Gpu.mask = 0; return;
        }
        Vector3f q = new Vector3f(), n = new Vector3f();
        for (Part p : parts) {
            if ((gear & 1) != 0 && p.kind == 4 || (gear & 4) != 0 && p.kind > 0 && p.kind < 4) continue;      // волосы — под шлемом, глаза — за стёклами
            VertexConsumer vc = buf.getBuffer(p.kind == 3 ? RenderType.entityTranslucent(hair) : RenderType.entityCutoutNoCull(p.kind == 4 ? hair : tex));
            Matrix4f M = ps.last().pose(); Matrix3f N = ps.last().normal();
            float[] v = p.v;
            boolean eyes = p.kind == 1 || p.kind == 2, lids = blink > .01f && p.bi.length > 0;
            Quaternionf r = eyes ? new Quaternionf().rotationYXZ(yaw, pitch, 0) : null; Vector3f c = eyes ? eye[p.kind - 1] : null;
            int k = 0;
            for (int i = 0, a = 0; i < v.length; i += 8, a++) {
                q.set(v[i], v[i + 1], v[i + 2]); n.set(v[i + 5], v[i + 6], v[i + 7]);
                if (eyes) { q.sub(c); r.transform(q); q.add(c); r.transform(n); }
                else if (lids && k < p.bi.length && p.bi[k] == a) { q.add(p.bd[k * 3] * blink, p.bd[k * 3 + 1] * blink, p.bd[k * 3 + 2] * blink); k++; }
                if (under == null && (gear & 6) != 0 && p.kind != 4) {                                                            // борода и нос — внутрь маски
                    float up = -(q.y + .0219f) / .003086f, fw = -(q.z + .0125f) / .003086f; float pull = .17f * ss(9.5f, 6.5f, up) * ss(-3.5f, -1f, up) * ss(0, 4, fw); if ((gear & 4) != 0) pull = Math.max(pull, .10f * ss(17.5f, 15.5f, up) * ss(-3.5f, -1f, up) * ss(0, 4, fw)); q.x *= 1 - pull; q.z *= 1 - pull;
                }
                if (p.kind == 0) { float nk = neck(v[i + 1], v[i + 2]); if (nk > 0) q.lerp(chest.transformPosition(new Vector3f(q)), nk); }
                vc.vertex(M, q.x, q.y, q.z).color(255, 255, 255, 255).uv(v[i + 3], v[i + 4]).overlayCoords(ov).uv2(light).normal(N, n.x, n.y, n.z).endVertex();
            }
        }
    }
}
