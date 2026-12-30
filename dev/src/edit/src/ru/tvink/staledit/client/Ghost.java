package ru.tvink.staledit.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import java.util.concurrent.CompletableFuture;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.block.ModelBlockRenderer;
import net.minecraft.client.renderer.texture.*;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.lighting.LevelLightEngine;
import net.minecraft.world.level.material.FluidState;
import net.minecraftforge.client.model.data.ModelData;
import org.joml.Matrix4f;
import ru.tvink.staledit.*;

/** Призрак: весь дом одной сеткой в видеопамяти, собирается в фоне */
final class Ghost {
    final Clip c; private VertexBuffer vb; private CompletableFuture<BufferBuilder> job; private boolean empty, dead;
    Ghost(Clip c) { this.c = c; var mc = Minecraft.getInstance(); BlockPos at = mc.player.blockPosition(); job = CompletableFuture.supplyAsync(() -> bake(new View(c, mc.level, at)), net.minecraft.Util.backgroundExecutor()); }
    boolean ready() { return vb != null || empty; }
    void close() { dead = true; if (vb != null) vb.close(); vb = null; }

    /** клетки куска как мир: грани между соседями не рисуются, свет полный */
    record View(Clip c, net.minecraft.client.multiplayer.ClientLevel w, BlockPos at) implements BlockAndTintGetter {
        @Override public float getShade(Direction d, boolean s) { return w.getShade(d, s); } @Override public LevelLightEngine getLightEngine() { return w.getLightEngine(); } @Override public int getBlockTint(BlockPos p, ColorResolver r) { return w.getBlockTint(at, r); }
        @Override public int getBrightness(LightLayer l, BlockPos p) { return l == LightLayer.SKY ? 15 : 0; } @Override public int getRawBrightness(BlockPos p, int d) { return 15; }
        @Override public BlockEntity getBlockEntity(BlockPos p) { return null; } @Override public BlockState getBlockState(BlockPos p) { BlockState s = c.get(p.getX(), p.getY(), p.getZ()); return s == null ? Blocks.AIR.defaultBlockState() : s; }
        @Override public FluidState getFluidState(BlockPos p) { return getBlockState(p).getFluidState(); } @Override public int getHeight() { return c.sy; } @Override public int getMinBuildHeight() { return 0; }
    }
    private static final class Sink implements VertexConsumer {
        final BufferBuilder b; double x, y, z; int r = 255, g = 255, l = 255; float u, v; int n; Sink(BufferBuilder b) { this.b = b; }
        @Override public VertexConsumer vertex(double a, double c, double d) { x = a; y = c; z = d; return this; } @Override public VertexConsumer color(int a, int c, int d, int e) { r = a; g = c; l = d; return this; } @Override public VertexConsumer uv(float a, float c) { u = a; v = c; return this; }
        @Override public VertexConsumer overlayCoords(int a, int c) { return this; } @Override public VertexConsumer uv2(int a, int c) { return this; } @Override public VertexConsumer normal(float a, float c, float d) { return this; } @Override public void defaultColor(int a, int c, int d, int e) { } @Override public void unsetDefaultColor() { }
        @Override public void endVertex() { b.vertex(x, y, z).uv(u, v).color(r, g, l, 255).endVertex(); n++; }
    }
    private static BufferBuilder bake(View w) {
        Clip c = w.c; BufferBuilder b = new BufferBuilder(1 << 21); b.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_TEX_COLOR); Sink k = new Sink(b); var br = Minecraft.getInstance().getBlockRenderer(); ModelBlockRenderer mr = br.getModelRenderer(); RandomSource rnd = RandomSource.create(); PoseStack ps = new PoseStack(); BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int y = 0; y < c.sy && k.n < 6_000_000; y++) for (int z = 0; z < c.sz; z++) for (int x = 0; x < c.sx; x++) {
            BlockState s = c.get(x, y, z); if (s == null || s.isAir() || s.getRenderShape() == RenderShape.INVISIBLE) continue; p.set(x, y, z); ps.pushPose(); ps.translate(x, y, z);
            try {
                if (s.getRenderShape() == RenderShape.MODEL) { BakedModel m = br.getBlockModel(s); ModelData d = ModelData.EMPTY; CompoundTag t = c.be.get(c.i(x, y, z)); if (t != null) { BlockEntity e = BlockEntity.loadStatic(p.immutable(), s, t); if (e != null) d = e.getModelData(); } d = m.getModelData(w, p, s, d); long seed = s.getSeed(p); rnd.setSeed(seed); for (RenderType rt : m.getRenderTypes(s, rnd, d)) mr.tesselateWithoutAO(w, m, s, p, ps, k, true, rnd, seed, OverlayTexture.NO_OVERLAY, d, rt); }
                else { var sh = s.getShape(w, p); if (!sh.isEmpty()) { TextureAtlasSprite i = br.getBlockModelShaper().getParticleIcon(s); for (var a : sh.toAabbs()) cube(k, x, y, z, a, i); } }      // сундуки и прочее, что рисует не модель, — коробкой
            } catch (Exception e) { /* блок не хочет рисоваться вне мира — без него */ } ps.popPose();
        }
        return b;
    }
    private static void cube(Sink k, int x, int y, int z, net.minecraft.world.phys.AABB a, TextureAtlasSprite i) {
        double[][] v = {{a.minX, a.minY, a.minZ}, {a.maxX, a.minY, a.minZ}, {a.maxX, a.minY, a.maxZ}, {a.minX, a.minY, a.maxZ}, {a.minX, a.maxY, a.minZ}, {a.maxX, a.maxY, a.minZ}, {a.maxX, a.maxY, a.maxZ}, {a.minX, a.maxY, a.maxZ}}; int[][] f = {{0, 1, 2, 3}, {7, 6, 5, 4}, {4, 5, 1, 0}, {6, 7, 3, 2}, {7, 4, 0, 3}, {5, 6, 2, 1}}; int[] sh = {128, 255, 204, 204, 153, 153}; float[][] uv = {{i.getU0(), i.getV0()}, {i.getU1(), i.getV0()}, {i.getU1(), i.getV1()}, {i.getU0(), i.getV1()}};
        for (int q = 0; q < 6; q++) for (int e = 0; e < 4; e++) { double[] t = v[f[q][e]]; k.vertex(x + t[0], y + t[1], z + t[2]).color(sh[q], sh[q], sh[q], 255).uv(uv[e][0], uv[e][1]).endVertex(); }
    }
    /** o — угол повёрнутого куска в мире, k — четверти */
    void draw(PoseStack ps, Matrix4f proj, double x, double y, double z, int k) {
        if (job != null && job.isDone()) { try { BufferBuilder b = job.join(); BufferBuilder.RenderedBuffer r = b.end(); empty = r.isEmpty(); if (!empty && !dead) { vb = new VertexBuffer(VertexBuffer.Usage.STATIC); vb.bind(); vb.upload(r); VertexBuffer.unbind(); } else r.release(); } catch (Exception e) { StalEdit.LOG.error("[редактор] призрак", e); empty = true; } job = null; } if (vb == null) return;
        ps.pushPose(); ps.translate(x, y, z); switch (k) { case 1 -> ps.translate(c.sz, 0, 0); case 2 -> ps.translate(c.sx, 0, c.sz); case 3 -> ps.translate(0, 0, c.sx); default -> { } } ps.mulPose(com.mojang.math.Axis.YP.rotationDegrees(-90 * k)); Matrix4f m = new Matrix4f(ps.last().pose()); ps.popPose();
        RenderSystem.setShaderTexture(0, TextureAtlas.LOCATION_BLOCKS); RenderSystem.setShader(GameRenderer::getPositionTexColorShader); RenderSystem.enableDepthTest(); RenderSystem.depthFunc(515); RenderSystem.depthMask(true); RenderSystem.enablePolygonOffset(); RenderSystem.polygonOffset(-1, -1); vb.bind();
        RenderSystem.colorMask(false, false, false, false); vb.drawWithShader(m, proj, RenderSystem.getShader()); RenderSystem.colorMask(true, true, true, true); RenderSystem.enableBlend(); RenderSystem.defaultBlendFunc(); RenderSystem.setShaderColor(.92f, 1, .92f, .9f); vb.drawWithShader(m, proj, RenderSystem.getShader());   // сперва глубина — внутренности дома не просвечивают
        RenderSystem.setShaderColor(1, 1, 1, 1); VertexBuffer.unbind(); RenderSystem.polygonOffset(0, 0); RenderSystem.disablePolygonOffset(); RenderSystem.disableBlend();
    }
}
