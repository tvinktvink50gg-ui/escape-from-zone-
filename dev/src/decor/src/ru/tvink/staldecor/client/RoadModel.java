package ru.tvink.staldecor.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.BlockModelShaper;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.client.ChunkRenderTypeSet;
import net.minecraftforge.client.model.BakedModelWrapper;
import net.minecraftforge.client.model.data.*;
import net.minecraftforge.registries.ForgeRegistries;
import ru.tvink.staldecor.*;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/** Дорога: рисунок лежит на 4×4 блока по месту в мире (сетки блоков не видно), разные покрытия заходят друг на друга рваным краем. Края — тот же верх блока, нарисованный второй раз с вырезом (как бока травы), поэтому не мерцают. */
public final class RoadModel extends BakedModelWrapper<BakedModel> {
    /** кто на кого заходит: дальний в списке — сверху; soil — обычная земля и трава рядом */
    private static final List<String> RANK = List.of("asphalt_plates", "asphalt_city", "asphalt", "asphalt_oil", "asphalt_broken", "asphalt_holes", "asphalt_moss", "asphalt_dirt", "asphalt_leaves", "crushed", "dirt_road", "soil", "lignite");
    private static final int[] PICS = {2, 3, 3, 2, 3, 3, 3, 2, 3, 2, 2, 0, 0}; private static final int SOIL = 11, N = 4;      // после SOIL — породы со своим краем, сами они не дорога
   
    private static final Set<String> EARTH = Set.of("grass_block", "dirt", "coarse_dirt", "rooted_dirt", "podzol", "mud", "gravel", "sand", "clay_yellow", "clay_gray", "sand_brown", "limestone");
    /** блок → место в RANK; собирается один раз при загрузке моделей, дальше только читается (спрашивают много потоков сразу) */
    private static volatile Map<Block, Integer> KIND = Map.of(); private static final Map<String, TextureAtlasSprite> PIC = new ConcurrentHashMap<>();
    private record Look(BlockPos p, byte[] edge, float[] h) {} private static final ModelProperty<Look> LOOK = new ModelProperty<>(); private static final ChunkRenderTypeSet ONE = ChunkRenderTypeSet.of(RenderType.solid()), TWO = ChunkRenderTypeSet.of(RenderType.solid(), RenderType.cutoutMipped());
    private static final int[][] D = {{0, -1}, {0, 1}, {-1, 0}, {1, 0}, {-1, -1}, {1, -1}, {-1, 1}, {1, 1}};
    private final int kind; private RoadModel(BakedModel m, int kind) { super(m); this.kind = kind; }

    static void wrap(Map<ResourceLocation, BakedModel> models) {
        PIC.clear(); Map<Block, Integer> k = new IdentityHashMap<>();
        for (Block b : ForgeRegistries.BLOCKS) { ResourceLocation id = ForgeRegistries.BLOCKS.getKey(b); String n = id.getPath(); boolean own = id.getNamespace().equals(StalDecor.ID); int i = own ? RANK.indexOf(n.endsWith("_layer") ? n.substring(0, n.length() - 6) : n) : -1; if (i < 0 && EARTH.contains(n) && (own || id.getNamespace().equals("minecraft"))) i = SOIL; if (i < 0) continue; k.put(b, i); if (own && i < SOIL) for (BlockState s : b.getStateDefinition().getPossibleStates()) models.computeIfPresent(BlockModelShaper.stateToModelLocation(s), (q, m) -> new RoadModel(m, RANK.indexOf(n.endsWith("_layer") ? n.substring(0, n.length() - 6) : n))); }
        KIND = k;
    }
    private static TextureAtlasSprite pic(String n) { return PIC.computeIfAbsent(n, q -> Minecraft.getInstance().getTextureAtlas(InventoryMenu.BLOCK_ATLAS).apply(new ResourceLocation(StalDecor.ID, "block/road/" + q))); }
    /** покрытие рядом: на этой высоте, на ступеньку выше (слой уклона) или ниже */
    private static int kind(BlockAndTintGetter l, BlockPos p) {
        Map<Block, Integer> m = KIND; int k = m.getOrDefault(l.getBlockState(p).getBlock(), -1), u = m.getOrDefault(l.getBlockState(p.above()).getBlock(), -1); if (u >= 0 && u < SOIL) return u; if (k >= 0) return k; k = m.getOrDefault(l.getBlockState(p.below()).getBlock(), -1); return k < SOIL && l.getBlockState(p).isAir() ? k : -1;
    }
    @Override public ModelData getModelData(BlockAndTintGetter l, BlockPos p, BlockState s, ModelData d) {
        byte[] e = null; int[] near = new int[8]; for (int i = 0; i < 8; i++) { int k = near[i] = kind(l, p.offset(D[i][0], 0, D[i][1])); if (k <= kind) near[i] = -1; }
        for (int i = 0; i < 8; i++) { int k = near[i]; if (k < 0) continue; if (i > 3 && (near[D[i][1] < 0 ? 0 : 1] == k || near[D[i][0] < 0 ? 2 : 3] == k)) continue; if (e == null) { e = new byte[8]; Arrays.fill(e, (byte) -1); } e[i] = (byte) k; }
        return super.getModelData(l, p, s, d).derive().with(LOOK, new Look(p.immutable(), e, s.getBlock() instanceof Tiles.Layer ? Soft.layer(l, p, s) : null)).build();
    }
    private static int mark(BlockState s) { return s != null && s.getBlock() instanceof Tiles.Road ? s.getValue(Tiles.Road.MARK) : 0; }
    @Override public ChunkRenderTypeSet getRenderTypes(BlockState s, RandomSource r, ModelData d) { Look k = d.get(LOOK); return k != null && k.edge != null || mark(s) > 0 ? TWO : ONE; }
    @Override public List<BakedQuad> getQuads(BlockState s, Direction side, RandomSource r) { return getQuads(s, side, r, ModelData.EMPTY, null); }
    @Override public List<BakedQuad> getQuads(BlockState s, Direction side, RandomSource r, ModelData d, RenderType t) {
        List<BakedQuad> in = super.getQuads(s, side, r, ModelData.EMPTY, null); Look k = d.get(LOOK); if (in.isEmpty() || k == null) return in; boolean cut = t != null && t == RenderType.cutoutMipped(); int x = k.p.getX(), z = k.p.getZ(); List<BakedQuad> out = new ArrayList<>(in.size() + 3);
        for (BakedQuad q0 : in) { BakedQuad q = k.h == null ? q0 : slope(q0, k.h);
            if (q.getDirection() != Direction.UP) { if (!cut) out.add(side(q, k.p)); continue; }
            if (!cut) { int a = Math.floorDiv(x, N), b = Math.floorDiv(z, N), u = Math.floorMod(x, N), v = Math.floorMod(z, N); out.add(top(q, pic(RANK.get(kind) + "_" + hash(a, b) % PICS[kind]), k.p, (i, j) -> (u + i) / N, (i, j) -> (v + j) / N)); if (t != null) continue; }
            if (k.edge != null) for (int o = 0; o < PICS.length; o++) for (int i = 0; i < 8; i++) if (k.edge[i] == o) edge(out, q, k.p, i, pic(RANK.get(o) + "_f"));
            int m = mark(s); if (m > 0) { int row = (m - 1) / 2, c = hash(x, z) & 3; boolean ax = (m & 1) == 0; if (ax) out.add(top(q, pic("marks"), k.p, (i, j) -> (c + j) / 4, (i, j) -> (row + i) / 3)); else out.add(top(q, pic("marks"), k.p, (i, j) -> (c + i) / 4, (i, j) -> (row + j) / 3)); }
        }
        return out;
    }
    /** бок слоя на уклоне: простой асфальт (без листьев и пятен), по месту в мире — чтобы ступенька в 1/8 блока не читалась полосой */
    private BakedQuad side(BakedQuad q, BlockPos p) {
        if (q.getDirection().getAxis().isVertical()) return tint(q, q.getVertices().clone(), q.getSprite(), p); boolean ns = q.getDirection().getAxis() == Direction.Axis.Z; TextureAtlasSprite s = pic((kind == 0 || kind == 1 || kind > 8 ? RANK.get(kind) : "asphalt") + "_1"); int[] d = q.getVertices().clone(); int a = Math.floorMod(ns ? p.getX() : p.getZ(), N), b = 3 - Math.floorMod(p.getY() + p.getX() / 4 + p.getZ() / 4, N); float u0 = s.getU0(), v0 = s.getV0(), du = s.getU1() - u0, dv = s.getV1() - v0;
        for (int i = 0; i < 4; i++) { int o = i * 8; d[o + 4] = Float.floatToRawIntBits(u0 + du * (a + (ns ? f(d[o]) : f(d[o + 2]))) / N); d[o + 5] = Float.floatToRawIntBits(v0 + dv * (b + 1 - f(d[o + 1])) / N); } return tint(q, d, s, p);
    }
    private static void edge(List<BakedQuad> out, BakedQuad q, BlockPos p, int i, TextureAtlasSprite s) {
        if (i < 4) { int c = Math.floorMod(i < 2 ? p.getX() : p.getZ(), N); UV far = switch (i) { case 0 -> (x, z) -> z; case 1 -> (x, z) -> 1 - z; case 2 -> (x, z) -> x; default -> (x, z) -> 1 - x; }; out.add(top(q, s, p, i < 2 ? (x, z) -> (c + x) / 4 : (x, z) -> (c + z) / 4, (x, z) -> far.at(x, z) / 2)); return; }
        int c = hash(p.getX(), p.getZ()) & 3; boolean e = D[i][0] > 0, h = D[i][1] > 0; out.add(top(q, s, p, (x, z) -> { float a = e ? 1 - x : x; return (c + ((c & 1) == 0 ? a : 1 - a)) / 4; }, (x, z) -> 1 - (h ? 1 - z : z) / 2));
    }
    /** верх слоя — по углам, общим с соседями */
    private static BakedQuad slope(BakedQuad q, float[] h) { int[] d = q.getVertices().clone(); for (int i = 0; i < 4; i++) { int o = i * 8; if (f(d[o + 1]) < .01f) continue; float x = f(d[o]), z = f(d[o + 2]); d[o + 1] = Float.floatToRawIntBits((h[0] * (1 - x) + h[1] * x) * (1 - z) + (h[3] * (1 - x) + h[2] * x) * z); } return new BakedQuad(d, q.getTintIndex(), q.getDirection(), q.getSprite(), q.isShade(), q.hasAmbientOcclusion()); }
    private interface UV { float at(float x, float z); }
    private static BakedQuad top(BakedQuad q, TextureAtlasSprite s, BlockPos p, UV u, UV v) {
        int[] d = q.getVertices().clone(); float u0 = s.getU0(), v0 = s.getV0(), du = s.getU1() - u0, dv = s.getV1() - v0; for (int i = 0; i < 4; i++) { int o = i * 8; float x = f(d[o]), z = f(d[o + 2]); d[o + 4] = Float.floatToRawIntBits(u0 + du * u.at(x, z)); d[o + 5] = Float.floatToRawIntBits(v0 + dv * v.at(x, z)); } return tint(q, d, s, p);
    }
    /** плавные пятна темнее-светлее на десятки метров */
    private static BakedQuad tint(BakedQuad q, int[] d, TextureAtlasSprite s, BlockPos p) {
        boolean up = q.getDirection() == Direction.UP;
        for (int i = 0; i < 4; i++) { int o = i * 8; float x = p.getX() + f(d[o]), z = p.getZ() + f(d[o + 2]), k = 1 - .11f * (1 + noise(x * .045f, z * .045f) * .8f + noise(x * .17f + 50, z * .17f) * .45f) / 1.4f; int g = Math.round((up ? 255 : 222) * Math.max(.7f, Math.min(1, k))); d[o + 3] = 0xFF000000 | g << 16 | g << 8 | g; } return new BakedQuad(d, -1, q.getDirection(), s, up && q.isShade(), up && q.hasAmbientOcclusion());      // бока слоёв и целых клеток одной светлоты: иначе на уклоне тёмные заплаты
    }
    private static float f(int i) { return Float.intBitsToFloat(i); }
    private static int hash(int x, int z) { int n = x * 374761393 + z * 668265263; n = (n ^ n >>> 13) * 1274126177; return (n ^ n >>> 16) & 0x7FFFFFFF; }
    private static float noise(float x, float z) { int a = (int) Math.floor(x), b = (int) Math.floor(z); x -= a; z -= b; x = x * x * (3 - 2 * x); z = z * z * (3 - 2 * z); float p = v(a, b) + (v(a + 1, b) - v(a, b)) * x, q = v(a, b + 1) + (v(a + 1, b + 1) - v(a, b + 1)) * x; return p + (q - p) * z; }
    private static float v(int x, int z) { return (hash(x, z) & 0xFFFF) / 32767.5f - 1; }
}
