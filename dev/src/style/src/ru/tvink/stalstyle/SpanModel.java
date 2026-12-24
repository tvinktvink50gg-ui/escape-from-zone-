package ru.tvink.stalstyle;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.client.model.BakedModelWrapper;
import net.minecraftforge.client.model.data.*;
import java.util.*;
/** Рисунок стены тянется на 4×4 блока по мировым координатам, плюс мягкие тёмные/светлые пятна — сетка блоков пропадает */
public final class SpanModel extends BakedModelWrapper<BakedModel> {
    static final ModelProperty<BlockPos> POS = new ModelProperty<>();
    static volatile Map<ResourceLocation, TextureAtlasSprite[]> BIG = Map.of();
    static final int N = 4;
    final boolean planar;      // у блоков со случайным поворотом рисунок берётся прямо по миру
    public SpanModel(BakedModel m, boolean planar) { super(m); this.planar = planar; }
    @Override public ModelData getModelData(BlockAndTintGetter l, BlockPos p, BlockState s, ModelData d) { return super.getModelData(l, p, s, d).derive().with(POS, p.immutable()).build(); }
    @Override public List<BakedQuad> getQuads(BlockState s, Direction side, RandomSource r) { return map(super.getQuads(s, side, r), null); }
    @Override public List<BakedQuad> getQuads(BlockState s, Direction side, RandomSource r, ModelData d, RenderType t) { return map(super.getQuads(s, side, r, d, t), d.get(POS)); }
    List<BakedQuad> map(List<BakedQuad> in, BlockPos p) {
        if (in.isEmpty()) return in; Map<ResourceLocation, TextureAtlasSprite[]> big = BIG; List<BakedQuad> out = null;
        for (int i = 0; i < in.size(); i++) {
            BakedQuad q = in.get(i); TextureAtlasSprite[] b = big.get(q.getSprite().contents().name()); BakedQuad n = q;
            if (b != null) n = remap(q, b, p, planar); else if (p != null && q.getTintIndex() < 0 && Cfg.tint > 0) n = tinted(q, q.getVertices().clone(), q.getSprite(), p);
            if (n != q && out == null) out = new ArrayList<>(in); if (out != null) out.set(i, n);
        }
        return out == null ? in : out;
    }
    static BakedQuad remap(BakedQuad q, TextureAtlasSprite[] bb, BlockPos p, boolean planar) {
        int[] v = q.getVertices().clone(); TextureAtlasSprite s = q.getSprite(), b = bb[0]; float su = s.getU1() - s.getU0(), sv = s.getV1() - s.getV0();
        float[] x = new float[4], y = new float[4], z = new float[4], u = new float[4], w = new float[4];
        for (int i = 0; i < 4; i++) { int o = i * 8; x[i] = f(v[o]); y[i] = f(v[o + 1]); z[i] = f(v[o + 2]); u[i] = (f(v[o + 4]) - s.getU0()) / su; w[i] = (f(v[o + 5]) - s.getV0()) / sv; }
        if (planar) for (int i = 0; i < 4; i++) switch (q.getDirection()) { case UP -> { u[i] = x[i]; w[i] = z[i]; } case DOWN -> { u[i] = x[i]; w[i] = 1 - z[i]; } case NORTH -> { u[i] = 1 - x[i]; w[i] = 1 - y[i]; } case SOUTH -> { u[i] = x[i]; w[i] = 1 - y[i]; } case WEST -> { u[i] = z[i]; w[i] = 1 - y[i]; } default -> { u[i] = 1 - z[i]; w[i] = 1 - y[i]; } }
        int tu = 0, tv = 0;
        if (p != null) {
            float ax = x[1] - x[0], ay = y[1] - y[0], az = z[1] - z[0], cx = x[3] - x[0], cy = y[3] - y[0], cz = z[3] - z[0]; float a = ax * ax + ay * ay + az * az, c = cx * cx + cy * cy + cz * cz, h = ax * cx + ay * cy + az * cz, det = a * c - h * h;
            if (det > 1e-9F) { tu = tile(u[1] - u[0], u[3] - u[0], a, c, h, det, ax, ay, az, cx, cy, cz, p); tv = tile(w[1] - w[0], w[3] - w[0], a, c, h, det, ax, ay, az, cx, cy, cz, p); }
            if (bb.length > 1) { int k = Math.floorDiv(tu, N) * 73856093 ^ Math.floorDiv(tv, N) * 19349663 ^ q.getDirection().ordinal() * 83492791; k = (k ^ k >>> 13) * 1274126177; b = bb[((k ^ k >>> 16) & 0x7FFFFFFF) % bb.length]; }
            tu = Math.floorMod(tu, N); tv = Math.floorMod(tv, N);
        }
        float bu = b.getU1() - b.getU0(), bv = b.getV1() - b.getV0();
        for (int i = 0; i < 4; i++) { int o = i * 8; v[o + 4] = Float.floatToRawIntBits(b.getU0() + bu * (tu + clamp(u[i])) / N); v[o + 5] = Float.floatToRawIntBits(b.getV0() + bv * (tv + clamp(w[i])) / N); }
        return p == null || Cfg.tint <= 0 || q.getTintIndex() >= 0 ? new BakedQuad(v, q.getTintIndex(), q.getDirection(), b, q.isShade(), q.hasAmbientOcclusion()) : tinted(q, v, b, p);
    }
    static float clamp(float t) { return t < 0 ? 0 : t > 1 ? 1 : t; }
    /** насколько плиток сдвинут этот блок вдоль оси текстуры: градиент координаты по граням, умноженный на место блока */
    static int tile(float d1, float d2, float a, float c, float h, float det, float ax, float ay, float az, float cx, float cy, float cz, BlockPos p) {
        float k1 = (c * d1 - h * d2) / det, k2 = (a * d2 - h * d1) / det; double g = (double) (k1 * ax + k2 * cx) * p.getX() + (double) (k1 * ay + k2 * cy) * p.getY() + (double) (k1 * az + k2 * cz) * p.getZ(); return (int) Math.floor(g + .5);
    }
    static BakedQuad tinted(BakedQuad q, int[] v, TextureAtlasSprite s, BlockPos p) {
        for (int i = 0; i < 4; i++) { int o = i * 8; float x = p.getX() + f(v[o]), y = p.getY() + f(v[o + 1]), z = p.getZ() + f(v[o + 2]); float n = noise(x * .19F, y * .23F, z * .19F) * .65F + noise(x * .061F + 9, y * .08F, z * .061F) * .75F, w = noise(x * .11F + 40, y * .09F, z * .11F);
            float k = 1 - Cfg.tint * (.06F + .15F * n + .02F); k = Math.max(.62F, Math.min(1, k)); int c = v[o + 3], r = c & 255, g = c >> 8 & 255, b = c >> 16 & 255; r = (int) (r * k); g = (int) (g * k * (1 - .012F * Cfg.tint * (1 - w))); b = (int) (b * k * (1 - .055F * Cfg.tint * (.5F + .5F * w))); v[o + 3] = c & 0xFF000000 | b << 16 | g << 8 | r; }
        return new BakedQuad(v, q.getTintIndex(), q.getDirection(), s, q.isShade(), q.hasAmbientOcclusion());
    }
    static float f(int i) { return Float.intBitsToFloat(i); }
    static float h(int x, int y, int z) { int n = x * 374761393 + y * 668265263 + z * 1274126177; n = (n ^ n >>> 13) * 1274126177; return ((n ^ n >>> 16) & 0xFFFF) / 32767.5F - 1; }
    static float noise(float x, float y, float z) {
        int X = (int) Math.floor(x), Y = (int) Math.floor(y), Z = (int) Math.floor(z); x -= X; y -= Y; z -= Z; x = x * x * (3 - 2 * x); y = y * y * (3 - 2 * y); z = z * z * (3 - 2 * z);
        float a = l(l(h(X, Y, Z), h(X + 1, Y, Z), x), l(h(X, Y + 1, Z), h(X + 1, Y + 1, Z), x), y), b = l(l(h(X, Y, Z + 1), h(X + 1, Y, Z + 1), x), l(h(X, Y + 1, Z + 1), h(X + 1, Y + 1, Z + 1), x), y); return l(a, b, z);
    }
    static float l(float a, float b, float t) { return a + (b - a) * t; }
}
