package ru.tvink.stalgraf;

import me.jellysquid.mods.sodium.client.SodiumClientMod;
import me.jellysquid.mods.sodium.client.model.light.data.QuadLightData;
import me.jellysquid.mods.sodium.client.model.quad.BakedQuadView;
import me.jellysquid.mods.sodium.client.render.chunk.compile.buffers.ChunkModelBuilder;
import me.jellysquid.mods.sodium.client.render.chunk.compile.pipeline.BlockRenderContext;
import me.jellysquid.mods.sodium.client.render.chunk.terrain.*;
import me.jellysquid.mods.sodium.client.render.chunk.terrain.material.Material;
import me.jellysquid.mods.sodium.client.render.chunk.vertex.format.ChunkVertexEncoder;
import me.jellysquid.mods.sodium.client.util.ModelQuadUtil;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.core.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import org.embeddedt.embeddium.render.ShaderModBridge;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Земля. В углу каждой грани — доли восьми материалов от четырёх соседних столбов (карта смешения) и гладкая нормаль по высотам соседей;
 * картинку по этим долям рисует шейдер (world.glsl). Форма склонов и ходьба — прежние, stalflora.
 */
public final class Ground {
    /** материал с лишним битом: 8 земля, 16 вода, 32 лужа, 64 стекло */
    static final class Mat extends Material { final int bit; Mat(Material m, int bit) { super(m.pass, m.alphaCutoff, m.mipped); this.bit = bit; } @Override public int bits() { return super.bits() | bit; } }
    private static final Map<Integer, Mat> MATS = new ConcurrentHashMap<>();
    static Material mat(Material m, int bit) { if (m instanceof Mat) return m; return MATS.computeIfAbsent(System.identityHashCode(m) * 31 + bit, k -> new Mat(m, bit)); }

    private static final Map<Block, Integer> KIND = new ConcurrentHashMap<>(); private static final int WALL = -2;
    /** 0 трава, 1 листва, 2 грунт, 3 грязь, 4 щебень, 5 глина и песок, 6 уголь, 7 камень; −1 — не земля */
    static int kind(Block b) { Integer k = KIND.get(b); if (k == null) KIND.put(b, k = look(b)); return k; }
    private static int look(Block b) {
        ResourceLocation r = BuiltInRegistries.BLOCK.getKey(b); String p = r.getPath();
        if (r.getNamespace().equals("minecraft")) return switch (p) { case "grass_block", "mycelium", "moss_block" -> 0; case "podzol" -> 1; case "dirt", "coarse_dirt", "rooted_dirt" -> 2; case "mud" -> 3; case "gravel" -> 4; case "sand" -> 5; case "stone" -> 7; default -> -1; };
        if (r.getNamespace().equals("staldecor")) return switch (p) { case "clay_yellow", "sand_brown" -> 5; case "clay_gray", "lignite" -> 6; case "limestone" -> 7; case "dirt_road", "dirt_road_layer" -> 3; case "crushed", "crushed_layer" -> 4; default -> -1; }; return -1;
    }
    /** породы, тропы и щебень staldecor: форму склона даёт GroundShape (его дополняет staldecor.Soft), а рисуем её мы */
    private static final Map<Block, Boolean> SOFT = new ConcurrentHashMap<>(); private static java.lang.invoke.MethodHandle SHAPE; static { if (net.minecraftforge.fml.ModList.get().isLoaded("stalflora")) try { SHAPE = java.lang.invoke.MethodHandles.publicLookup().unreflect(Class.forName("ru.tvink.stalflora.GroundShape").getMethod("corners", net.minecraft.world.level.BlockGetter.class, BlockPos.class)); } catch (Throwable t) { StalGraf.LOG.warn("Картинка Зоны: склоны", t); } }
    static boolean soft(Block b) { Boolean k = SOFT.get(b); if (k == null) { ResourceLocation r = BuiltInRegistries.BLOCK.getKey(b); SOFT.put(b, k = r.getNamespace().equals("staldecor") && kind(b) >= 0 && !r.getPath().endsWith("_layer")); } return k; }
    private static final float[] FLAT = new float[4];
    /** насколько опущены углы верха (00, 10, 11, 01) */
    private static float[] shape(Buf b, BlockRenderContext c) { if (SHAPE == null || !soft(c.state().getBlock())) return FLAT; long k = c.pos().asLong(); if (b.at != k || b.of != c.localSlice()) { b.at = k; b.of = c.localSlice(); float[] h; try { h = (float[]) SHAPE.invoke((net.minecraft.world.level.BlockGetter) c.localSlice(), c.pos()); } catch (Throwable t) { h = null; } b.sh = h == null ? FLAT : h; } return b.sh; }
    private static float lift(float[] h, float x, float y, float z) { return y < .999f ? 0 : (h[0] * (1 - x) + h[1] * x) * (1 - z) + (h[3] * (1 - x) + h[2] * x) * z; }
    private static int light(BlockAndTintGetter l, BlockPos p) { return net.minecraft.client.renderer.LevelRenderer.getLightColor(l, p.above()); }
    /** чем присыпан край у дорог и стен */
    private static int edge(Block b) { String p = BuiltInRegistries.BLOCK.getKey(b).getPath(); return p.startsWith("crushed") ? 4 : 2; }

    static final class Buf { final ChunkVertexEncoder.Vertex[] v = ChunkVertexEncoder.Vertex.uninitializedQuad(); final BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos(); final int[] w = new int[4], lay = new int[4], ao = new int[4], nx = new int[4], nz = new int[4]; final float[] top = new float[4]; long at = Long.MIN_VALUE; Object of; float[] sh = FLAT; }
    private static final ThreadLocal<Buf> BUF = ThreadLocal.withInitial(Buf::new);
    static boolean on() { return Cfg.ground() > 0 && Patch.live() && !Tex.bad && SodiumClientMod.options().performance.useCompactVertexFormat && !ShaderModBridge.areShadersEnabled(); }

    /** true — грань нарисована (или не нужна) */
    public static boolean write(BlockRenderContext c, ChunkModelBuilder out, Material m, BakedQuadView q, QuadLightData light, int[] col) {
        int k = kind(c.state().getBlock()); if (k < 0) return false; Direction d = q.getLightFace(); if (d == Direction.DOWN) return false; Buf b = BUF.get(); float[] sh = shape(b, c); if (!on()) return sh != FLAT && plain(b, sh, c, out, m, q, light, col);
        if (d == Direction.UP && q.getSprite() != null && q.getSprite().contents().name().getPath().endsWith("_f")) return true;      // рваный край дороги: переход рисует шейдер
        for (int i = 0; i < 4; i++) { float x = q.getX(i), z = q.getZ(i); if (!(x < .001f || x > .999f) || !(z < .001f || z > .999f)) return false; } if (d.getAxis() != Direction.Axis.Y) { TextureAtlasSprite s = q.getSprite(); if (s != null && s.contents().name().getPath().contains("overlay")) return true; }
        int lit = sh != FLAT ? light(c.localSlice(), c.pos()) : 0; boolean up = d == Direction.UP; BlockPos p = c.pos(); BlockAndTintGetter l = c.localSlice();
        for (int i = 0; i < 4; i++) { if (up) corner(b, l, p, q.getX(i) > .5f ? 1 : 0, q.getZ(i) > .5f ? 1 : 0, i, k); else { boolean t = q.getY(i) > .01f; int s = k == 0 || k == 1 ? 2 : k; b.w[i] = t && k < 2 ? 1 << k * 4 & 0xFFFF | 0 : 0; b.w[i] = t && k < 2 ? pack(k, 6, s, 9) : pack(s, 15, 0, 0); b.nx[i] = 127 + d.getStepX() * 74; b.nz[i] = 127 + d.getStepZ() * 74; b.ao[i] = t ? 250 : 232;      // стенка между ступенями освещена как крутой склон, иначе на откосах чёрные клинья
             } }
        int r = up && Math.abs(yy(q, sh, 0) - yy(q, sh, 2)) > Math.abs(yy(q, sh, 1) - yy(q, sh, 3)) + .001f ? 1 : 0;
        for (int j = 0; j < 4; j++) {
            int i = j + r & 3; ChunkVertexEncoder.Vertex v = b.v[j]; v.x = c.origin().x() + q.getX(i); v.y = c.origin().y() + yy(q, sh, i); v.z = c.origin().z() + q.getZ(i); int a = b.ao[i]; v.color = 0xFF000000 | a << 16 | a << 8 | a; v.u = (b.w[i] & 0xFFFF) / 32768f; v.v = (b.w[i] >>> 16) / 32768f;
            int lt = ModelQuadUtil.mergeBakedLight(up && lit != 0 ? ModelQuadUtil.mergeBakedLight(q.getLight(i), lit) : q.getLight(i), light.lm[i]); v.light = Math.min(240, lt & 0xFFFF) | b.nx[i] << 8 | (Math.min(240, lt >>> 16) | b.nz[i] << 8) << 16;
        }
        out.getVertexBuffer(q.getNormalFace()).push(b.v, mat(m, 8)); return true;
    }
    private static float yy(BakedQuadView q, float[] h, int i) { return q.getY(i) + lift(h, q.getX(i), q.getY(i), q.getZ(i)); }
    /** шейдер выключен: обычная грань, только по форме склона */
    private static boolean plain(Buf b, float[] h, BlockRenderContext c, ChunkModelBuilder out, Material m, BakedQuadView q, QuadLightData light, int[] col) {
        boolean up = q.getLightFace() == Direction.UP; int lit = up ? light(c.localSlice(), c.pos()) : 0; for (int i = 0; i < 4; i++) { ChunkVertexEncoder.Vertex v = b.v[i]; v.x = c.origin().x() + q.getX(i); v.y = c.origin().y() + yy(q, h, i); v.z = c.origin().z() + q.getZ(i); int t = col != null ? col[i] : 0xFFFFFFFF, a = Math.round(255 * (up ? Math.max(light.br[i], .9f) : light.br[i])), o = q.getColor(i); int r = (t & 255) * (o & 255) / 255, g = (t >> 8 & 255) * (o >> 8 & 255) / 255, l = (t >> 16 & 255) * (o >> 16 & 255) / 255; v.color = a << 24 | l << 16 | g << 8 | r; v.u = q.getTexU(i); v.v = q.getTexV(i); v.light = ModelQuadUtil.mergeBakedLight(up ? ModelQuadUtil.mergeBakedLight(q.getLight(i), lit) : q.getLight(i), light.lm[i]); }
        out.getVertexBuffer(q.getNormalFace()).push(b.v, m); return true;
    }
    private static int pack(int a, int na, int b, int nb) { return na << a * 4 | nb << b * 4; }
    private static void corner(Buf b, BlockAndTintGetter l, BlockPos p, int dx, int dz, int i, int self) {
        int wall = 0, w = 0; for (int j = 0; j < 4; j++) {
            int x = p.getX() + dx - 1 + (j & 1), z = p.getZ() + dz - 1 + (j >> 1); int lay = self; float top = part(l.getBlockState(b.p.set(p.getX(), p.getY(), p.getZ()))) - 1, own = top;
            if (x != p.getX() || z != p.getZ()) { lay = -1; for (int y = 2; y >= -2; y--) { BlockState s = l.getBlockState(b.p.set(x, p.getY() + y, z)); boolean solid = s.canOcclude() || !s.getFluidState().isEmpty(); int k = kind(s.getBlock()); if (k < 0 && !solid) { if (s.isAir() || !layer(s)) continue; }
                top = y + part(s) - 1; if (k >= 0) { lay = k; if (y == 2) { top = 0; wall++; } } else { lay = edge(s.getBlock()); top = Math.min(own, y); if (y > 0) { wall++; top = own; } } break; } if (lay < 0) { lay = self; top = own; } }
            b.lay[j] = lay; b.top[j] = top;
        }
        int[] n = b.lay; for (int j = 0; j < 4; j++) { int t = 0; for (int q = 0; q < 4; q++) if (n[q] == n[j]) t++; w = w & ~(15 << n[j] * 4) | (t == 4 ? 15 : t * 4 - (t == 3 ? 1 : 0)) << n[j] * 4; }
        float gx = (b.top[1] + b.top[3] - b.top[0] - b.top[2]) * .5f, gz = (b.top[2] + b.top[3] - b.top[0] - b.top[1]) * .5f; gx = Math.max(-1.1f, Math.min(1.1f, gx)); gz = Math.max(-1.1f, Math.min(1.1f, gz)); float s = .85f, e = (float) Math.sqrt(gx * gx * s * s + gz * gz * s * s + 1);
        b.w[i] = w; b.nx[i] = 127 + Math.round(-gx * s / e * 126); b.nz[i] = 127 + Math.round(-gz * s / e * 126); b.ao[i] = 255 - Math.min(3, wall) * 34;
    }
    private static float part(BlockState s) { return layer(s) ? s.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.LAYERS) / 8f : 1; }
    private static boolean layer(BlockState s) { return BuiltInRegistries.BLOCK.getKey(s.getBlock()).getPath().endsWith("_layer"); }

    /** вода, лужа, стекло — по картинке */
    private static final Map<ResourceLocation, Integer> BIT = new ConcurrentHashMap<>();
    public static Material tag(Material m, TextureAtlasSprite s, boolean fluid) {
        if (s == null || m instanceof Mat || ShaderModBridge.areShadersEnabled()) return m; int b = BIT.computeIfAbsent(s.contents().name(), k -> { String p = k.getPath(); return p.contains("puddle") ? 32 : p.contains("water") ? 16 : p.contains("glass") || p.contains("window") ? 64 : 0; });
        if (b == 16 && !fluid) b = 0; if (b == 64 && m.pass != DefaultTerrainRenderPasses.TRANSLUCENT) b = 0; return b == 0 ? m : mat(m, b);
    }
}
