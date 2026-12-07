package ru.tvink.stalarts.client;

import com.google.common.collect.ImmutableMap;
import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.ShaderInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemDisplayContext;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

import java.nio.FloatBuffer;
import java.util.IdentityHashMap;
import java.util.Map;

/**
 * Артефакты на видеокарте: меш загружается в VBO один раз, анимация групп (матрицы) — массивом uniform,
 * процессор каждый кадр считает только ~50 матриц вместо десятков тысяч вершин.
 * Дальность: до 12 блоков полная модель, до 32 упрощённая, дальше 48 не рисуется.
 */
public final class GpuArt {
    private GpuArt() {}
    public static ShaderInstance SH;
    public static final VertexFormat FMT = new VertexFormat(ImmutableMap.<String, VertexFormatElement>builder()
            .put("Position", DefaultVertexFormat.ELEMENT_POSITION).put("Color", DefaultVertexFormat.ELEMENT_COLOR)
            .put("UV0", DefaultVertexFormat.ELEMENT_UV0).put("UV1", DefaultVertexFormat.ELEMENT_UV1)
            .put("Normal", DefaultVertexFormat.ELEMENT_NORMAL).put("Padding", DefaultVertexFormat.ELEMENT_PADDING).build());
    private static final int MAXG = 256;
    private static final FloatBuffer FB = java.nio.ByteBuffer.allocateDirect(MAXG * 48).order(java.nio.ByteOrder.nativeOrder()).asFloatBuffer();
    private static final FloatBuffer GB = java.nio.ByteBuffer.allocateDirect(MAXG * 4).order(java.nio.ByteOrder.nativeOrder()).asFloatBuffer();
    private static final Map<float[], Vbo> CACHE = new IdentityHashMap<>();
    private static BufferBuilder BB;
    private static int loc = -2, locG = -2, locProg = -1;
    private static Boolean irisOk; private static java.lang.reflect.Method irisUse; private static Object irisApi;
    private static final Matrix4f MV = new Matrix4f();
    private static final Matrix3f NM = new Matrix3f();

    private static final class Vbo { VertexBuffer opaque, blend, emis; }
    /** Шейп-кеи (морф) на видеокарте: дельты в float-текстуре, веса по кадрам — uniform MorphW. */
    private static final class Morph { int tex, K, S, F; float[] W; }
    private static final Morph NONE = new Morph();
    private static final Map<ArtMeshRenderer.Mesh, Morph> MORPH = new IdentityHashMap<>();
    private static final FloatBuffer MW = java.nio.ByteBuffer.allocateDirect(64 * 16).order(java.nio.ByteOrder.nativeOrder()).asFloatBuffer();
    private static int locMT = -2, locMW = -2;
    private static Morph cur = NONE;
    /** Карта нормалей: textures/artmesh/<имя>_normal_<ур>.png рядом с albedo; нет файла — без неё. */
    private static final Map<ArtMeshRenderer.Mesh, ResourceLocation> NRM = new IdentityHashMap<>();
    private static final ResourceLocation NONRM = new ResourceLocation("stalarts", "none");
    private static int nrmTex = -1, specTex = -1;
    private static float flowOn = 0f, timeS = 0f;
    private static final Map<ArtMeshRenderer.Mesh, ResourceLocation> SPC = new IdentityHashMap<>();
    private static ResourceLocation normalOf(ArtMeshRenderer.Mesh m) { return side(m, NRM, "_normal"); }
    private static ResourceLocation side(ArtMeshRenderer.Mesh m, Map<ArtMeshRenderer.Mesh, ResourceLocation> map, String suf) {
        ResourceLocation r = map.get(m);
        if (r != null) return r;
        r = NONRM;
        try {
            String p = m.albedo.getPath(); String n = p.substring(p.lastIndexOf('/') + 1); int k = n.indexOf("_albedo"); if (k > 0) n = n.substring(0, k);
            String pre = "textures/artmesh/" + n + suf + "_";
            if (Minecraft.getInstance().getResourceManager().getResource(new ResourceLocation(m.albedo.getNamespace(), pre + "0.png")).isPresent()) {
                ResourceLocation q = new ResourceLocation(m.albedo.getNamespace(), "artmesh/" + n + suf);
                Minecraft.getInstance().getTextureManager().register(q, new ArtMeshRenderer.MipTexture(pre));   // трилинейные мип-уровни, как у albedo
                r = q;
            }
        } catch (Throwable t) { r = NONRM; }
        map.put(m, r);
        return r;
    }
    /** Кривая свечения из блендера (artmesh/<имя>.glow, по кадрам 30 fps); нет файла — прежнее мерцание. */
    private static final float[] NOGLOW = new float[0];
    private static final Map<ArtMeshRenderer.Mesh, float[]> GLOWC = new IdentityHashMap<>();
    private static float[] glowCurve(ArtMeshRenderer.Mesh m) {
        float[] c = GLOWC.get(m);
        if (c != null) return c;
        c = NOGLOW;
        try {
            String p = m.albedo.getPath(); String n = p.substring(p.lastIndexOf('/') + 1); int k = n.indexOf("_albedo"); if (k > 0) n = n.substring(0, k);
            var res = Minecraft.getInstance().getResourceManager().getResource(new ResourceLocation(m.albedo.getNamespace(), "artmesh/" + n + ".glow"));
            if (res.isPresent()) try (var in = new java.io.DataInputStream(res.get().open())) {
                float[] q = new float[in.readInt()]; for (int i = 0; i < q.length; i++) q[i] = in.readFloat(); if (q.length > 0) c = q;
            }
        } catch (Throwable t) { c = NOGLOW; }
        GLOWC.put(m, c);
        return c;
    }

    private static Morph morph(ArtMeshRenderer.Mesh m) {
        Morph mo = MORPH.get(m);
        if (mo != null) return mo;
        mo = NONE;
        try {
            String p = m.albedo.getPath(); String n = p.substring(p.lastIndexOf('/') + 1); int k = n.indexOf("_albedo"); if (k > 0) n = n.substring(0, k);
            var res = Minecraft.getInstance().getResourceManager().getResource(new ResourceLocation(m.albedo.getNamespace(), "artmesh/" + n + ".morph"));
            if (res.isPresent()) try (var in = new java.io.DataInputStream(new java.io.BufferedInputStream(res.get().open()))) {
                Morph q = new Morph(); q.K = in.readInt(); q.S = in.readInt(); int N = in.readInt(); q.F = in.readInt();
                float[][] D = new float[N][q.K * 3]; for (int i = 0; i < N; i++) for (int j = 0; j < q.K * 3; j++) D[i][j] = in.readFloat();
                int[] sl = new int[N]; for (int i = 0; i < N; i++) sl[i] = in.readInt();
                q.W = new float[q.F * q.S * q.K]; for (int i = 0; i < q.W.length; i++) q.W[i] = in.readFloat();
                int rows = (N * 8 + 1023) / 1024;
                java.nio.IntBuffer ib = java.nio.ByteBuffer.allocateDirect(rows * 1024 * 16).order(java.nio.ByteOrder.nativeOrder()).asIntBuffer();
                for (int i = 0; i < N; i++) {
                    ib.put(0).put(0).put(0).put(Float.floatToRawIntBits(sl[i]));
                    for (int t = 0; t < 7; t++) for (int c = 0; c < 4; c++)
                        ib.put(c < 3 && t < q.K ? Float.floatToRawIntBits(D[i][t * 3 + c]) : 0);
                }
                ib.position(0);
                q.tex = GlStateManager._genTexture();
                GlStateManager._bindTexture(q.tex);
                GlStateManager._texParameter(3553, 10241, 9728); GlStateManager._texParameter(3553, 10240, 9728);
                GlStateManager._pixelStore(3314, 0); GlStateManager._pixelStore(3315, 0); GlStateManager._pixelStore(3316, 0); GlStateManager._pixelStore(3317, 4);
                GlStateManager._texImage2D(3553, 0, 0x8814, 1024, rows, 0, 0x1908, 0x1406, ib);
                GlStateManager._bindTexture(0);
                mo = q;
            }
        } catch (Throwable t) { mo = NONE; }
        MORPH.put(m, mo);
        return mo;
    }


    private static boolean shaderPack() {
        if (irisOk == null) {
            irisOk = false;
            try { Class<?> c = Class.forName("net.irisshaders.iris.api.v0.IrisApi"); irisApi = c.getMethod("getInstance").invoke(null);
                irisUse = c.getMethod("isShaderPackInUse"); irisOk = true; } catch (Throwable ignored) {}
        }
        if (!irisOk) return false;
        try { return (Boolean) irisUse.invoke(irisApi); } catch (Throwable t) { return false; }
    }

    public static void render(ArtMeshRenderer r, ArtMeshRenderer.Mesh m, float[] lod, ItemDisplayContext ctx, PoseStack ps,
                              MultiBufferSource buf, int light, int overlay) {
        boolean fp = ctx == ItemDisplayContext.FIRST_PERSON_LEFT_HAND || ctx == ItemDisplayContext.FIRST_PERSON_RIGHT_HAND;
        if (ctx == ItemDisplayContext.GUI || SH == null || m.gType == null || m.gType.length > MAXG
                || (m.albedo != null && m.albedo.getPath().contains("mica")) || shaderPack()) {   // слюда — марево через захват экрана
            GltfArts.renderMesh(r, m, lod, ctx, ps, buf, light, overlay); return;
        }
        // артефакт лежит внутри блока аномалии → свет там 0: берём уличный свет, чтобы аномалия его не затемняла
        if (ctx == ItemDisplayContext.GROUND && (light >>> 16 & 0xFFFF) < 48 && (light & 0xFFFF) < 48) light = (240 << 16) | 64;
        Matrix4f pose = ps.last().pose();
        float d2 = pose.m30() * pose.m30() + pose.m31() * pose.m31() + pose.m32() * pose.m32();
        if (d2 > 48 * 48) return;
        float[] L = (d2 < 12 * 12 || m.lods.length < 2 || m.lods[1] == null) ? m.lods[0] : m.lods[1];
        Vbo v = CACHE.get(L);
        if (v == null) { v = build(L); CACHE.put(L, v); }

        long t = net.minecraft.Util.getMillis();
        float flick = 0.82f + 0.12f * (float) Math.sin(t / 90.0) + 0.06f * (float) Math.sin(t / 23.0);
        float[] gc = glowCurve(m);
        if (gc != NOGLOW) { double fr = (t / 1000.0 * 30.0) % gc.length; int f0 = (int) fr; float a = (float) (fr - f0); flick = gc[f0] * (1 - a) + gc[(f0 + 1) % gc.length] * a; }
        r.animate(m, t, ctx);
        cur = morph(m);
        if (cur != NONE) {
            double fr = (t / 1000.0 * 30.0) % cur.F; int f0 = (int) fr, f1 = (f0 + 1) % cur.F; float a = (float) (fr - f0);
            MW.clear();
            for (int sl = 0; sl < 32; sl++) for (int k = 0; k < 8; k++) {
                float w = 0; if (sl < cur.S && k < cur.K) { int b = sl * cur.K + k; w = cur.W[f0 * cur.S * cur.K + b] * (1 - a) + cur.W[f1 * cur.S * cur.K + b] * a; }
                MW.put(w);
            }
            MW.flip();
        }
        Matrix4f[] gm = r.gm; float[] gl = r.gGlow; boolean[] vis = r.gVis; int ng = Math.min(gm.length, MAXG);
        FB.clear();
        for (int g = 0; g < ng; g++) {
            Matrix4f a = gm[g];
            FB.put(a.m00()).put(a.m10()).put(a.m20()).put(a.m30());
            FB.put(a.m01()).put(a.m11()).put(a.m21()).put(a.m31());
            FB.put(a.m02()).put(a.m12()).put(a.m22()).put(a.m32());
            if (!vis[g]) { FB.position(FB.position() - 12); for (int k = 0; k < 12; k++) FB.put(0f); }
        }
        FB.flip();
        GB.clear(); for (int g = 0; g < MAXG; g++) GB.put(g < ng ? gl[g] : 1f); GB.flip();
        MV.set(RenderSystem.getModelViewMatrix()).mul(pose);
        NM.set(ps.last().normal());
        var tm = Minecraft.getInstance().getTextureManager();
        Minecraft.getInstance().gameRenderer.lightTexture().turnOnLightLayer();
        int lm = RenderSystem.getShaderTexture(2);
        RenderSystem.enableDepthTest(); RenderSystem.depthFunc(515); RenderSystem.disableCull();
        { String ap = m.albedo.getPath(); flowOn = (ap.endsWith("/crystal_albedo") || ap.contains("fireball") || ap.contains("/flame_") || ap.contains("ember_egg")) ? 1f : 0f; }
        timeS = (float) ((t % 600000L) / 1000.0);
        ResourceLocation nr = normalOf(m); nrmTex = nr == NONRM ? -1 : tm.getTexture(nr).getId();
        ResourceLocation sr = side(m, SPC, "_spec"); specTex = sr == NONRM ? -1 : tm.getTexture(sr).getId();
        if (v.opaque != null) { draw(v.opaque, tm.getTexture(m.albedo).getId(), lm, light, 0, 1f, 0); }
        if (v.blend != null) { draw(v.blend, tm.getTexture(m.albedo).getId(), lm, light, 1, 1f, 1); }
        if (v.emis != null && m.emissive != null) { draw(v.emis, tm.getTexture(m.emissive).getId(), lm, light, 2, flick, 2); }
        // глубина прозрачных частей — после свечения, чтобы светящиеся пузырьки/ядро внутри кристалла не перекрывались,
        // но декали аномалий, нарисованные позже, не ложились поверх кристаллов
        if (v.blend != null) { draw(v.blend, tm.getTexture(m.albedo).getId(), lm, light, 0, 1f, 3); }
        RenderSystem.depthMask(true); RenderSystem.disableBlend(); RenderSystem.defaultBlendFunc(); RenderSystem.enableCull();
        Minecraft.getInstance().gameRenderer.lightTexture().turnOffLightLayer();
        r.halo(buf.getBuffer(GltfArts.haloType(ArtMeshRenderer.HALO)), pose, m, flick, ctx);
    }

    private static void draw(VertexBuffer vb, int tex, int lm, int light, int pass, float glow, int blend) {
        ShaderInstance s = SH;
        s.setSampler("Sampler0", tex); s.setSampler("Sampler2", lm);
        if (s.MODEL_VIEW_MATRIX != null) s.MODEL_VIEW_MATRIX.set(MV);
        if (s.PROJECTION_MATRIX != null) s.PROJECTION_MATRIX.set(RenderSystem.getProjectionMatrix());
        if (s.COLOR_MODULATOR != null) s.COLOR_MODULATOR.set(RenderSystem.getShaderColor());
        if (s.FOG_START != null) s.FOG_START.set(RenderSystem.getShaderFogStart());
        if (s.FOG_END != null) s.FOG_END.set(RenderSystem.getShaderFogEnd());
        if (s.FOG_COLOR != null) s.FOG_COLOR.set(RenderSystem.getShaderFogColor());
        var u = s.getUniform("NormalMat"); if (u != null) u.set(NM);
        u = s.getUniform("LightUV"); if (u != null) u.set((float) (light & 0xFFFF), (float) (light >>> 16 & 0xFFFF));
        u = s.getUniform("Pass"); if (u != null) u.set((float) pass);
        u = s.getUniform("Glow"); if (u != null) u.set(glow);
        u = s.getUniform("Flow"); if (u != null) u.set(flowOn);
        u = s.getUniform("Time"); if (u != null) u.set(timeS);
        u = s.getUniform("UseNM"); if (u != null) u.set(nrmTex >= 0 && pass < 2 ? 1f : 0f);
        s.setSampler("NormSampler", nrmTex >= 0 ? nrmTex : tex);
        u = s.getUniform("UseSpec"); if (u != null) u.set(specTex >= 0 && pass < 2 ? 1f : 0f);
        s.setSampler("SpecSampler", specTex >= 0 ? specTex : tex);
        RenderSystem.setupShaderLights(s);
        vb.bind();
        s.apply();
        if (locProg != s.getId()) { loc = GlStateManager._glGetUniformLocation(s.getId(), "Groups"); locG = GlStateManager._glGetUniformLocation(s.getId(), "GlowV");
            locMT = GlStateManager._glGetUniformLocation(s.getId(), "MorphTex"); locMW = GlStateManager._glGetUniformLocation(s.getId(), "MorphW"); locProg = s.getId(); }
        if (cur != NONE && locMT >= 0) {
            GlStateManager._activeTexture(0x84C0 + 4); GlStateManager._bindTexture(cur.tex); GlStateManager._activeTexture(0x84C0);
            GlStateManager._glUniform1i(locMT, 4);
            if (locMW >= 0) GlStateManager._glUniform4(locMW, MW);
        }
        if (loc >= 0) GlStateManager._glUniform4(loc, FB);
        if (locG >= 0) GlStateManager._glUniform4(locG, GB);
        if (blend == 0) { RenderSystem.disableBlend(); RenderSystem.depthMask(true); }
        else if (blend == 1) { RenderSystem.enableBlend(); RenderSystem.defaultBlendFunc(); RenderSystem.depthMask(false); }
        else if (blend == 3) { RenderSystem.disableBlend(); RenderSystem.depthMask(true); RenderSystem.colorMask(false, false, false, false); }
        else { RenderSystem.enableBlend(); GlStateManager._blendFunc(1, 1); RenderSystem.depthMask(false); }
        vb.draw();
        if (blend == 3) RenderSystem.colorMask(true, true, true, true);
        s.clear();
        VertexBuffer.unbind();
    }

    private static Vbo build(float[] L) {
        Vbo v = new Vbo();
        v.opaque = upload(L, 0); v.blend = upload(L, 1); v.emis = upload(L, 2);
        return v;
    }

    private static VertexBuffer upload(float[] L, int kind) {
        int n = L.length / 16;
        if (BB == null) BB = new BufferBuilder(1 << 20);
        BB.begin(VertexFormat.Mode.TRIANGLES, FMT);
        int cnt = 0;
        for (int i = 0; i + 2 < n; i += 3) {
            int b = i * 16;
            boolean bl = L[b + 15] > 0.5f;
            if (kind == 0 && bl) continue;
            if (kind == 1 && !bl) continue;
            if (kind == 2) {
                float e = 0; for (int k = 0; k < 3; k++) { int o = b + k * 16; e += L[o + 11] + L[o + 12] + L[o + 13]; }
                if (e < 0.01f) continue;
            }
            for (int k = 0; k < 3; k++) {
                int o = b + k * 16;
                float cr = kind == 2 ? L[o + 11] : L[o + 8], cg = kind == 2 ? L[o + 12] : L[o + 9], cb = kind == 2 ? L[o + 13] : L[o + 10];
                BB.vertex(L[o], L[o + 1], L[o + 2]).color(Math.min(1f, cr), Math.min(1f, cg), Math.min(1f, cb), 1f)
                        .uv(L[o + 6], L[o + 7]).overlayCoords((int) L[o + 14], Math.round((L[o + 14] - (int) L[o + 14]) * 32768f)).normal(L[o + 3], L[o + 4], L[o + 5]).endVertex();
            }
            cnt++;
        }
        BufferBuilder.RenderedBuffer rb = BB.end();
        if (cnt == 0) { rb.release(); return null; }
        VertexBuffer vb = new VertexBuffer(VertexBuffer.Usage.STATIC);
        vb.bind(); vb.upload(rb); VertexBuffer.unbind();
        return vb;
    }

    /** Сброс кэша при перезагрузке ресурсов. */
    public static void clear() { for (Morph q : MORPH.values()) if (q != NONE) GlStateManager._deleteTexture(q.tex); MORPH.clear(); GLOWC.clear(); NRM.clear(); SPC.clear();
        clear0(); }
    private static void clear0() { for (Vbo v : CACHE.values()) for (VertexBuffer b : new VertexBuffer[]{v.opaque, v.blend, v.emis}) if (b != null) b.close(); CACHE.clear(); }
}
