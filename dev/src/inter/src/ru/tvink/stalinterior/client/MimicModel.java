package ru.tvink.stalinterior.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.block.model.ItemOverrides;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.client.ChunkRenderTypeSet;
import net.minecraftforge.client.model.IDynamicBakedModel;
import net.minecraftforge.client.model.data.ModelData;
import ru.tvink.stalinterior.MimicBE;
import ru.tvink.stalinterior.MimicBlock;

import java.util.ArrayList;
import java.util.List;

/** Рисует исходный блок: сжатым в тонкую панель или сдвинутым на несколько пикселей. */
public class MimicModel implements IDynamicBakedModel, net.minecraftforge.client.extensions.IForgeBakedModel {
    final BakedModel fallback;
    public MimicModel(BakedModel fallback) { this.fallback = fallback; }

    static BakedModel src(BlockState m) { return Minecraft.getInstance().getBlockRenderer().getBlockModel(m); }

    @Override public List<BakedQuad> getQuads(BlockState state, Direction side, RandomSource rand, ModelData data, RenderType rt) {
        BlockState m = data.get(MimicBE.MIMIC);
        if (m == null || state == null) return side == null ? fallback.getQuads(state, null, rand) : List.<BakedQuad>of();
        if (side != null) return List.of();
        BakedModel sm = src(m);
        List<BakedQuad> out = new ArrayList<>();
        boolean thin = state.getBlock() instanceof MimicBlock mb && mb.thin;
        int[] off = data.get(MimicBE.OFFSET);
        Direction f = thin ? state.getValue(MimicBlock.FACING) : null;
        float t = thin ? state.getValue(MimicBlock.THICK) / 16f : 0;
        List<BakedQuad> in = new ArrayList<>();
        net.minecraftforge.client.extensions.IForgeBakedModel fm = (net.minecraftforge.client.extensions.IForgeBakedModel) sm;
        for (Direction d : Direction.values()) in.addAll(fm.getQuads(m, d, rand, ModelData.EMPTY, rt));
        in.addAll(fm.getQuads(m, null, rand, ModelData.EMPTY, rt));
        int shape = thin ? state.getValue(MimicBlock.SHAPE) : 0;
        Direction f2 = thin ? MimicBlock.side(state) : null;
        if (thin && shape == 1 && f2 != null) {          // угол: две панели
            out.addAll(squish(in, f, t, null));
            out.addAll(squish(in, f2, t, null));
            return out;
        }
        if (thin && shape == 2 && f2 != null) return squish(in, f, t, f2);   // столбик
        float[] sc = data.get(MimicBE.SCALE);
        float sy = sc == null ? 1f : sc[0];
        float piv = 0;
        if (!thin && Math.abs(sy - 1f) > 1e-4) piv = sc[1] == MimicBE.AUTO ? minY(m, fm, rand) : sc[1] / 16f;
        for (BakedQuad q : in) {
            int[] v = q.getVertices().clone();
            int stride = v.length / 4;
            for (int i = 0; i < 4; i++) {
                int b = i * stride;
                float[] p = {Float.intBitsToFloat(v[b]), Float.intBitsToFloat(v[b + 1]), Float.intBitsToFloat(v[b + 2])};
                if (thin) {
                    int ax = f.getAxis().ordinal();
                    float lo = f.getAxisDirection() == Direction.AxisDirection.POSITIVE ? 1 - t : 0;
                    p[ax] = lo + p[ax] * t;
                } else if (off != null) {
                    p[1] = piv + (p[1] - piv) * sy;
                    p[0] += off[0] / 16f; p[1] += off[1] / 16f; p[2] += off[2] / 16f;
                }
                v[b] = Float.floatToRawIntBits(p[0]); v[b + 1] = Float.floatToRawIntBits(p[1]); v[b + 2] = Float.floatToRawIntBits(p[2]);
            }
            out.add(new BakedQuad(v, q.getTintIndex(), q.getDirection(), q.getSprite(), q.isShade()));
        }
        return out;
    }

    static final java.util.Map<BlockState, Float> MINY = new java.util.concurrent.ConcurrentHashMap<>();
    /** низ модели — опорная точка для растяжения (у дверей SBM это пол, а не клетка блока) */
    static float minY(BlockState m, net.minecraftforge.client.extensions.IForgeBakedModel fm, RandomSource rand) {
        return MINY.computeIfAbsent(m, k -> {
            List<BakedQuad> in = new ArrayList<>();
            for (Direction d : Direction.values()) in.addAll(fm.getQuads(m, d, rand, ModelData.EMPTY, null));
            in.addAll(fm.getQuads(m, null, rand, ModelData.EMPTY, null));
            float mn = Float.MAX_VALUE;
            for (BakedQuad q : in) { int[] v = q.getVertices(); int st = v.length / 4;
                for (int i = 0; i < 4; i++) mn = Math.min(mn, Float.intBitsToFloat(v[i * st + 1])); }
            return mn == Float.MAX_VALUE ? 0f : mn;
        });
    }

    /** сжать все квады к стороне f (и, если задано, ещё к стороне f2) до толщины t */
    static List<BakedQuad> squish(List<BakedQuad> in, Direction f, float t, Direction f2) {
        List<BakedQuad> out = new ArrayList<>();
        for (BakedQuad q : in) {
            int[] v = q.getVertices().clone(); int stride = v.length / 4;
            for (int i = 0; i < 4; i++) {
                int b = i * stride;
                float[] p = {Float.intBitsToFloat(v[b]), Float.intBitsToFloat(v[b + 1]), Float.intBitsToFloat(v[b + 2])};
                for (Direction d : new Direction[]{f, f2}) {
                    if (d == null) continue;
                    int ax = d.getAxis().ordinal();
                    float lo = d.getAxisDirection() == Direction.AxisDirection.POSITIVE ? 1 - t : 0;
                    p[ax] = lo + p[ax] * t;
                }
                v[b] = Float.floatToRawIntBits(p[0]); v[b + 1] = Float.floatToRawIntBits(p[1]); v[b + 2] = Float.floatToRawIntBits(p[2]);
            }
            out.add(new BakedQuad(v, q.getTintIndex(), q.getDirection(), q.getSprite(), q.isShade()));
        }
        return out;
    }

    @Override public ChunkRenderTypeSet getRenderTypes(BlockState state, RandomSource rand, ModelData data) {
        BlockState m = data.get(MimicBE.MIMIC);
        return m == null ? ChunkRenderTypeSet.of(RenderType.solid()) : ((net.minecraftforge.client.extensions.IForgeBakedModel) src(m)).getRenderTypes(m, rand, ModelData.EMPTY);
    }

    @Override public TextureAtlasSprite getParticleIcon(ModelData data) {
        BlockState m = data.get(MimicBE.MIMIC);
        return m == null ? fallback.getParticleIcon() : ((net.minecraftforge.client.extensions.IForgeBakedModel) src(m)).getParticleIcon(ModelData.EMPTY);
    }

    @Override public boolean useAmbientOcclusion() { return true; }
    /** у сдвинутого декора AO даёт чёрные пятна (свет берётся из соседних блоков) — выключаем */
    public boolean useAmbientOcclusion(BlockState state) { return !(state != null && state.getBlock() instanceof MimicBlock mb && !mb.thin); }
    public boolean useAmbientOcclusion(BlockState state, RenderType rt) { return useAmbientOcclusion(state); }
    @Override public boolean isGui3d() { return true; }
    @Override public boolean usesBlockLight() { return true; }
    @Override public boolean isCustomRenderer() { return false; }
    @Override public TextureAtlasSprite getParticleIcon() { return fallback.getParticleIcon(); }
    @Override public ItemOverrides getOverrides() { return ItemOverrides.EMPTY; }
    @Override public net.minecraft.client.renderer.block.model.ItemTransforms getTransforms() { return net.minecraft.client.renderer.block.model.ItemTransforms.NO_TRANSFORMS; }
}
