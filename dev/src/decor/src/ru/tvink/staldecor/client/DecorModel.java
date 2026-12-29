package ru.tvink.staldecor.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.*;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.client.ChunkRenderTypeSet;
import net.minecraftforge.client.model.data.ModelData;
import ru.tvink.staldecor.*;

import it.unimi.dsi.fastutil.longs.*;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Клетка вещи в общей сетке чанка: свои грани, свет сторон запечён в цвет вершин по гладкой нормали.
 * Готовые BakedQuad не храним: на карте миллионы граней, они занимали сотни мегабайт, и при быстром полёте игра вставала на сборке мусора. Помним только, какая грань в какой клетке, остальное считаем на месте.
 */
public final class DecorModel implements BakedModel {
    private final BakedModel base; private static final Map<Geo.Key, Faces> CACHE = new ConcurrentHashMap<>(); private static final Map<String, TextureAtlasSprite> SPRITE = new ConcurrentHashMap<>(); private static volatile Map.Entry<Geo.Key, List<BakedQuad>> ghost;
    DecorModel(BakedModel b) { base = b; clear(); }
    static void clear() { CACHE.clear(); SPRITE.clear(); ghost = null; }
    private static TextureAtlasSprite sprite(String id) { return SPRITE.computeIfAbsent(id, i -> Minecraft.getInstance().getTextureAtlas(InventoryMenu.BLOCK_ATLAS).apply(new ResourceLocation(StalDecor.ID, "block/" + i))); }
    /** сетка огромной вещи: свой цвет в углах, общий рисунок краски 128 точек на блок (см. detail.py) */
    private record Fine(Geo.Mesh m, byte[] rgb) {} private static final Map<String, Optional<Fine>> FINE = new ConcurrentHashMap<>();
    private static Optional<Fine> fine(String id) {
        try (var in = DecorModel.class.getResourceAsStream("/assets/staldecor/mesh/" + id + ".dt")) {
            if (in == null) return Optional.empty(); var d = new java.io.DataInputStream(new java.io.BufferedInputStream(in, 1 << 16)); d.readInt(); int n = d.readInt(); List<float[]> t = new ArrayList<>(n);
            for (int i = 0; i < n; i++) { float[] v = new float[33]; for (int q = 0; q < 3; q++) { int o = q * 11; for (int a = 0; a < 3; a++) v[o + a] = d.readFloat() * Geo.scale; for (int a = 0; a < 3; a++) v[o + 3 + a] = d.readByte() / 127f; for (int a = 0; a < 3; a++) v[o + 6 + a] = d.readUnsignedByte() / 255f; v[o + 9] = d.readUnsignedShort() / 65535f; v[o + 10] = d.readUnsignedShort() / 65535f; } t.add(v); }
            t = Geo.pair(t, 11); Geo.Mesh m = new Geo.Mesh(); m.n = t.size(); m.p = new float[m.n * 12]; m.nr = new byte[m.n * 12]; m.uv = new float[m.n * 8]; byte[] c = new byte[m.n * 12];
            for (int i = 0; i < m.n; i++) { float[] v = t.get(i); for (int q = 0; q < 4; q++) { int o = q * 11; for (int a = 0; a < 3; a++) { m.p[i * 12 + q * 3 + a] = v[o + a]; m.nr[i * 12 + q * 3 + a] = (byte) Math.round(v[o + 3 + a] * 127); c[i * 12 + q * 3 + a] = (byte) Math.round(v[o + 6 + a] * 255); } m.uv[i * 8 + q * 2] = v[o + 9]; m.uv[i * 8 + q * 2 + 1] = v[o + 10]; } }
            return Optional.of(new Fine(m, c));
        } catch (java.io.IOException e) { throw new java.io.UncheckedIOException(e); }
    }
    /** номера граней по клеткам */
    private record Faces(Geo.Mesh m, byte[] rgb, Geo.Form f, TextureAtlasSprite s, Long2ObjectOpenHashMap<int[]> at) {}
    private static Faces faces(Geo.Key k) {
        Faces a = CACHE.get(k); if (a != null) return a; Optional<Fine> big = FINE.computeIfAbsent(k.id(), DecorModel::fine); Geo.Mesh m = big.isPresent() ? big.get().m : Geo.mesh(k.id()); Geo.Form f = new Geo.Form(); Geo.turn(k, f); Set<Long> cells = big.isPresent() ? Geo.form(k).cells : null;
        long[] c = new long[m.n]; Long2IntOpenHashMap n = new Long2IntOpenHashMap(); float[] v = new float[12];
        for (int i = 0; i < m.n; i++) { long q = Geo.face(m, k.b(), i, f, k.b() == 0, v); if (cells != null && q != Geo.NONE && !cells.contains(q)) q = near(cells, q); c[i] = q; if (q != Geo.NONE) n.addTo(q, 1); }
        Long2ObjectOpenHashMap<int[]> at = new Long2ObjectOpenHashMap<>(n.size()); for (int i = 0; i < m.n; i++) { if (c[i] == Geo.NONE) continue; int[] l = at.get(c[i]); if (l == null) at.put(c[i], l = new int[n.get(c[i])]); int r = n.addTo(c[i], -1); l[l.length - r] = i; }
        a = new Faces(m, big.map(Fine::rgb).orElse(null), f, sprite(big.isPresent() ? "detail" : k.id()), at); if (CACHE.size() > 4000) CACHE.clear(); CACHE.put(k, a); return a;
    }
    private static long near(Set<Long> cells, long c) { for (int far = 1; far < 4; far++) for (int t = 0; t < 27; t++) { int x = t % 3 - 1, y = t / 3 % 3 - 1, z = t / 9 - 1; if (Math.abs(x) + Math.abs(y) + Math.abs(z) != far) continue; long q = Geo.cell(Geo.cx(c) + x, Geo.cy(c) + y, Geo.cz(c) + z); if (cells.contains(q)) return q; } return Geo.NONE; }
    /** грани клетки c, координаты — от клетки o */
    private static void build(Geo.Key k, Faces a, long c, long o, List<BakedQuad> out) {
        int[] l = a.at.get(c); if (l == null) return; Geo.Mesh m = a.m; Geo.Form f = a.f; TextureAtlasSprite s = a.s; float u0 = s.getU0(), v0 = s.getV0(), du = s.getU1() - u0, dv = s.getV1() - v0; int bx = Geo.cx(o), by = Geo.cy(o), bz = Geo.cz(o); float[] v = new float[6];
        for (int i : l) {
            int[] d = new int[32]; float ax = 0, ay = 0, az = 0;
            for (int q = 0; q < 4; q++) {
                int w = q * 8, p = i * 12 + q * 3; Geo.corner(m, k.b(), i * 4 + q, v); float nx = v[3], ny = v[4], nz = v[5], rx = nx * f.cos + nz * f.sin, rz = -nx * f.sin + nz * f.cos, L = Math.max(1e-4f, (float) Math.sqrt(rx * rx + ny * ny + rz * rz)); rx /= L; ny /= L; rz /= L; ax += rx; ay += ny; az += rz; float g = 255 * Math.min(1, rx * rx * .62f + rz * rz * .8f + ny * ny * (ny > 0 ? 1 : .5f)), r = 1, e = 1, b = 1; if (a.rgb != null) { r = (a.rgb[p] & 255) / 255f; e = (a.rgb[p + 1] & 255) / 255f; b = (a.rgb[p + 2] & 255) / 255f; }
                d[w] = Float.floatToRawIntBits(f.x(v[0], v[2]) - bx); d[w + 1] = Float.floatToRawIntBits(v[1] + f.dy - by); d[w + 2] = Float.floatToRawIntBits(f.z(v[0], v[2]) - bz); d[w + 3] = 0xFF000000 | Math.round(g * b) << 16 | Math.round(g * e) << 8 | Math.round(g * r); d[w + 4] = Float.floatToRawIntBits(u0 + du * m.uv[i * 8 + q * 2]); d[w + 5] = Float.floatToRawIntBits(v0 + dv * m.uv[i * 8 + q * 2 + 1]); d[w + 7] = ((byte) (rx * 127) & 255) | ((byte) (ny * 127) & 255) << 8 | ((byte) (rz * 127) & 255) << 16;
            }
            out.add(new BakedQuad(d, -1, Direction.getNearest(ax, ay, az), s, false, false));
        }
    }
    /** вся вещь от главной клетки — для призрака при установке; помним одну последнюю */
    static List<BakedQuad> all(Geo.Key k) { var g = ghost; if (g != null && g.getKey().equals(k)) return g.getValue(); List<BakedQuad> o = new ArrayList<>(); Faces a = faces(k); for (long c : a.at.keySet()) build(k, a, c, 0, o); ghost = Map.entry(k, o); return o; }
    @Override public List<BakedQuad> getQuads(BlockState st, Direction side, RandomSource r, ModelData data, RenderType t) {
        DecorBE.Look k = side == null ? data.get(DecorBE.LOOK) : null; if (k == null) return List.of(); Faces a = faces(k.key()); int[] l = a.at.get(k.cell()); if (l == null && k.miss().length == 0) return List.of(); List<BakedQuad> o = new ArrayList<>(l == null ? 8 : l.length); build(k.key(), a, k.cell(), k.cell(), o); for (long c : k.miss()) build(k.key(), a, c, k.cell(), o); return o;
    }
    @Override public TextureAtlasSprite getParticleIcon(ModelData d) { DecorBE.Look k = d.get(DecorBE.LOOK); return k == null ? base.getParticleIcon() : sprite(k.key().id()); }
    @Override public ChunkRenderTypeSet getRenderTypes(BlockState s, RandomSource r, ModelData d) { return ChunkRenderTypeSet.of(RenderType.solid()); }
    @Override public List<BakedQuad> getQuads(BlockState s, Direction d, RandomSource r) { return List.of(); }
    @Override public boolean useAmbientOcclusion() { return false; } @Override public boolean isGui3d() { return true; } @Override public boolean usesBlockLight() { return true; } @Override public boolean isCustomRenderer() { return false; } @Override public TextureAtlasSprite getParticleIcon() { return base.getParticleIcon(); } @Override public ItemOverrides getOverrides() { return ItemOverrides.EMPTY; }
}
