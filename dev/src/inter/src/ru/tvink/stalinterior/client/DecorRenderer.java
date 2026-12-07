package ru.tvink.stalinterior.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.ShaderInstance;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.inventory.InventoryMenu;
import org.joml.Matrix4f;
import ru.tvink.stalinterior.DecorEntity;

import java.util.Map;
import java.util.WeakHashMap;

/**
 * Декор (перила через Shift+ПКМ): геометрия блоков запекается в VBO один раз и рисуется
 * как обычные блоки чанка (те же шейдеры и затенение граней). Пересборка — только при смене частей или света.
 */
public class DecorRenderer extends EntityRenderer<DecorEntity> {
    public DecorRenderer(EntityRendererProvider.Context c) { super(c); shadowRadius = 0; }

    @Override public void render(DecorEntity e, float yaw, float pt, PoseStack pose, MultiBufferSource buf, int light) {
        draw(e, pose, buf, light);
        super.render(e, yaw, pt, pose, buf, light);
    }

    @Override public boolean shouldRender(DecorEntity e, net.minecraft.client.renderer.culling.Frustum f, double x, double y, double z) {
        return e.distanceToSqr(x, y, z) < 64 * 64 && super.shouldRender(e, f, x, y, z);
    }

    private static final class Cache { int ver = -1, light; VertexBuffer cut, tr; void close() { if (cut != null) cut.close(); if (tr != null) tr.close(); cut = tr = null; } }
    private static final Map<DecorEntity, Cache> CACHE = new WeakHashMap<>();
    private static BufferBuilder BC, BT;
    private static Boolean irisOk; private static java.lang.reflect.Method irisUse; private static Object irisApi;

    static boolean shaderPack() {
        if (irisOk == null) {
            irisOk = false;
            try { Class<?> c = Class.forName("net.irisshaders.iris.api.v0.IrisApi"); irisApi = c.getMethod("getInstance").invoke(null);
                irisUse = c.getMethod("isShaderPackInUse"); irisOk = true; } catch (Throwable ignored) {}
        }
        if (!irisOk) return false;
        try { return (Boolean) irisUse.invoke(irisApi); } catch (Throwable t) { return false; }
    }

    public static void draw(DecorEntity e, PoseStack pose, MultiBufferSource buf, int light) {
        if (shaderPack()) { drawOld(e, pose, buf, light); return; }
        Cache c = CACHE.computeIfAbsent(e, k -> new Cache());
        if (c.ver != e.ver || c.light != light) { c.close(); build(c, e, light); c.ver = e.ver; c.light = light; }
        Matrix4f mv = new Matrix4f(RenderSystem.getModelViewMatrix()).mul(pose.last().pose());
        if (c.cut != null) layer(RenderType.cutout(), c.cut, mv);
        if (c.tr != null) layer(RenderType.translucent(), c.tr, mv);
    }

    private static void layer(RenderType rt, VertexBuffer vb, Matrix4f mv) {
        rt.setupRenderState();
        ShaderInstance sh = RenderSystem.getShader();
        if (sh != null) {
            if (sh.CHUNK_OFFSET != null) sh.CHUNK_OFFSET.set(0f, 0f, 0f);
            vb.bind(); vb.drawWithShader(mv, RenderSystem.getProjectionMatrix(), sh); VertexBuffer.unbind();
        }
        rt.clearRenderState();
    }

    /** Захват вершин renderSingleBlock: четырёхугольники с затенением граней как у блоков в чанке. */
    private static final class Grab implements VertexConsumer {
        final BufferBuilder b; double x, y, z; int r = 255, g = 255, bl = 255, a = 255; float u, v; int l2; float nx, ny = 1, nz; int n;
        Grab(BufferBuilder b) { this.b = b; }
        public VertexConsumer vertex(double x, double y, double z) { this.x = x; this.y = y; this.z = z; return this; }
        public VertexConsumer color(int r, int g, int b, int a) { this.r = r; this.g = g; this.bl = b; this.a = a; return this; }
        public VertexConsumer uv(float u, float v) { this.u = u; this.v = v; return this; }
        public VertexConsumer overlayCoords(int u, int v) { return this; }
        public VertexConsumer uv2(int u, int v) { this.l2 = (u & 0xFFFF) | (v << 16); return this; }
        public VertexConsumer normal(float x, float y, float z) { nx = x; ny = y; nz = z; return this; }
        public void endVertex() {
            float ax = Math.abs(nx), ay = Math.abs(ny), az = Math.abs(nz);
            float sh = ay >= ax && ay >= az ? (ny > 0 ? 1f : 0.5f) : (az >= ax ? 0.8f : 0.6f);
            b.vertex(x, y, z).color((int) (r * sh), (int) (g * sh), (int) (bl * sh), a).uv(u, v).uv2(l2 & 0xFFFF, l2 >>> 16).normal(nx, ny, nz).endVertex();
            n++;
        }
        public void defaultColor(int r, int g, int b, int a) {}
        public void unsetDefaultColor() {}
    }

    private static void build(Cache c, DecorEntity e, int light) {
        if (BC == null) { BC = new BufferBuilder(1 << 16); BT = new BufferBuilder(1 << 14); }
        BC.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.BLOCK); BT.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.BLOCK);
        Grab gc = new Grab(BC), gt = new Grab(BT);
        MultiBufferSource src = t -> t.toString().contains("translucent") ? gt : gc;
        drawOld(e, new PoseStack(), src, light);
        c.cut = upload(BC.end(), gc.n); c.tr = upload(BT.end(), gt.n);
    }

    private static VertexBuffer upload(BufferBuilder.RenderedBuffer rb, int n) {
        if (n < 4) { rb.release(); return null; }
        VertexBuffer vb = new VertexBuffer(VertexBuffer.Usage.STATIC); vb.bind(); vb.upload(rb); VertexBuffer.unbind(); return vb;
    }

    static void drawOld(DecorEntity e, PoseStack pose, MultiBufferSource buf, int light) {
        var brd = Minecraft.getInstance().getBlockRenderer();
        pose.pushPose();
        if (Math.abs(e.sy - 1f) > 1e-4) { pose.translate(0, e.pivot, 0); pose.scale(1, e.sy, 1); pose.translate(0, -e.pivot, 0); }
        for (int i = 0; i < e.st.size(); i++) {
            var r = e.rel.get(i);
            pose.pushPose();
            pose.translate(r.getX(), r.getY(), r.getZ());
            try { brd.renderSingleBlock(e.st.get(i), pose, buf, light, OverlayTexture.NO_OVERLAY); } catch (Throwable ignored) {}
            pose.popPose();
        }
        pose.popPose();
    }

    @Override public ResourceLocation getTextureLocation(DecorEntity e) { return InventoryMenu.BLOCK_ATLAS; }
}
