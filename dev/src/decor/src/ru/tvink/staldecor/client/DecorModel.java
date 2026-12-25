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

import java.lang.ref.SoftReference;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/** Клетка вещи в общей сетке чанка: свои треугольники, свет сторон запечён в цвет вершин по гладкой нормали. */
public final class DecorModel implements BakedModel {
    private final BakedModel base; private static final Map<Geo.Key, SoftReference<Map<Long, List<BakedQuad>>>> CACHE = new ConcurrentHashMap<>();
    DecorModel(BakedModel b) { base = b; CACHE.clear(); }
    static void clear() { CACHE.clear(); }
    private static TextureAtlasSprite sprite(String id) { return Minecraft.getInstance().getTextureAtlas(InventoryMenu.BLOCK_ATLAS).apply(new ResourceLocation(StalDecor.ID, "block/" + id)); }
    static Map<Long, List<BakedQuad>> quads(Geo.Key k) { var r = CACHE.get(k); var m = r == null ? null : r.get(); if (m == null) CACHE.put(k, new SoftReference<>(m = make(k))); return m; }
    /** огромные вещи: свой цвет в углах, общий рисунок краски 128 точек на блок (см. detail.py) */
    private record Fine(int n, float[] p, byte[] nr, float[] rgb, float[] uv) {} private static final Map<String, Optional<Fine>> FINE = new ConcurrentHashMap<>();
    private static Optional<Fine> fine(String id) {
        try (var in = DecorModel.class.getResourceAsStream("/assets/staldecor/mesh/" + id + ".dt")) {
            if (in == null) return Optional.empty(); var d = new java.io.DataInputStream(new java.io.BufferedInputStream(in, 1 << 16)); d.readInt(); int n = d.readInt(); Fine f = new Fine(n, new float[n * 9], new byte[n * 9], new float[n * 9], new float[n * 6]);
            for (int i = 0; i < n * 3; i++) { for (int a = 0; a < 3; a++) f.p[i * 3 + a] = d.readFloat() * Geo.scale; for (int a = 0; a < 3; a++) f.nr[i * 3 + a] = d.readByte(); for (int a = 0; a < 3; a++) f.rgb[i * 3 + a] = d.readUnsignedByte() / 255f; f.uv[i * 2] = d.readUnsignedShort() / 65535f; f.uv[i * 2 + 1] = d.readUnsignedShort() / 65535f; } return Optional.of(f);
        } catch (java.io.IOException e) { throw new java.io.UncheckedIOException(e); }
    }
    private static int fl(float a) { return (int) Math.floor(a); }
    private static Map<Long, List<BakedQuad>> makeFine(Geo.Key k, Fine m) {
        Geo.Form f = Geo.form(k); TextureAtlasSprite s = sprite("detail"); Map<Long, List<BakedQuad>> out = new HashMap<>(); float u0 = s.getU0(), v0 = s.getV0(), du = s.getU1() - u0, dv = s.getV1() - v0; float[] v = new float[9];
        for (int i = 0; i < m.n; i++) {
            float ax = 0, ay = 0, az = 0; for (int q = 0; q < 3; q++) { int o = i * 9 + q * 3; v[q * 3] = f.x(m.p[o], m.p[o + 2]); v[q * 3 + 1] = m.p[o + 1] + f.dy; v[q * 3 + 2] = f.z(m.p[o], m.p[o + 2]); float nx = m.nr[o] / 127f, nz = m.nr[o + 2] / 127f; ax += nx * f.cos + nz * f.sin; ay += m.nr[o + 1] / 127f; az += -nx * f.sin + nz * f.cos; }
            float l = Math.max(1e-4f, (float) Math.sqrt(ax * ax + ay * ay + az * az)), cx = (v[0] + v[3] + v[6]) / 3, cy = (v[1] + v[4] + v[7]) / 3, cz = (v[2] + v[5] + v[8]) / 3; long c = 0; boolean ok = false;
            for (int t = 0; t < 27 && !ok; t++) { float h = t < 4 ? .012f + t * .12f : 0; int dx = t < 4 ? 0 : t % 3 - 1, dy = t < 4 ? 0 : t / 3 % 3 - 1, dz = t < 4 ? 0 : t / 9 - 1; c = Geo.cell(fl(cx - ax / l * h) + dx, fl(Math.max(cy - ay / l * h, f.dy + 5e-4f)) + dy, fl(cz - az / l * h) + dz); ok = f.cells.contains(c); }
            if (!ok) continue; int bx = Geo.cx(c), by = Geo.cy(c), bz = Geo.cz(c); int[] d = new int[32];
            for (int q = 0; q < 4; q++) { int j = Math.min(q, 2), p = i * 9 + j * 3, o = q * 8; float nx = m.nr[p] / 127f, ny = m.nr[p + 1] / 127f, nz = m.nr[p + 2] / 127f, rx = nx * f.cos + nz * f.sin, rz = -nx * f.sin + nz * f.cos, L = Math.max(1e-4f, (float) Math.sqrt(rx * rx + ny * ny + rz * rz)); rx /= L; ny /= L; rz /= L; float g = 255 * Math.min(1, rx * rx * .62f + rz * rz * .8f + ny * ny * (ny > 0 ? 1 : .5f));
                d[o] = Float.floatToRawIntBits(v[j * 3] - bx); d[o + 1] = Float.floatToRawIntBits(v[j * 3 + 1] - by); d[o + 2] = Float.floatToRawIntBits(v[j * 3 + 2] - bz); d[o + 3] = 0xFF000000 | Math.round(g * m.rgb[p + 2]) << 16 | Math.round(g * m.rgb[p + 1]) << 8 | Math.round(g * m.rgb[p]); d[o + 4] = Float.floatToRawIntBits(u0 + du * m.uv[i * 6 + j * 2]); d[o + 5] = Float.floatToRawIntBits(v0 + dv * m.uv[i * 6 + j * 2 + 1]); d[o + 7] = ((byte) (rx * 127) & 255) | ((byte) (ny * 127) & 255) << 8 | ((byte) (rz * 127) & 255) << 16; }
            out.computeIfAbsent(c, z -> new ArrayList<>()).add(new BakedQuad(d, -1, Direction.getNearest(ax, ay, az), s, false, false));
        }
        return out;
    }
    private static Map<Long, List<BakedQuad>> make(Geo.Key k) {
        Optional<Fine> big = FINE.computeIfAbsent(k.id(), DecorModel::fine); if (big.isPresent()) return makeFine(k, big.get());
        Geo.Mesh m = Geo.mesh(k); Geo.Form f = Geo.form(k); TextureAtlasSprite s = sprite(k.id()); Map<Long, List<BakedQuad>> out = new HashMap<>(); float u0 = s.getU0(), v0 = s.getV0(), du = s.getU1() - u0, dv = s.getV1() - v0;
        for (var e : f.tris.entrySet()) { int bx = Geo.cx(e.getKey()), by = Geo.cy(e.getKey()), bz = Geo.cz(e.getKey()); List<BakedQuad> l = new ArrayList<>(e.getValue().length);
            for (int i : e.getValue()) { int[] d = new int[32]; float ax = 0, ay = 0, az = 0; for (int q = 0; q < 4; q++) { int c = Math.min(q, 2), p = i * 9 + c * 3, o = q * 8; float x = m.p[p], z = m.p[p + 2], nx = m.nr[p] / 127f, ny = m.nr[p + 1] / 127f, nz = m.nr[p + 2] / 127f, rx = nx * f.cos + nz * f.sin, rz = -nx * f.sin + nz * f.cos, L = Math.max(1e-4f, (float) Math.sqrt(rx * rx + ny * ny + rz * rz)); rx /= L; ny /= L; rz /= L; if (q < 3) { ax += rx; ay += ny; az += rz; } d[o] = Float.floatToRawIntBits(f.x(x, z) - bx); d[o + 1] = Float.floatToRawIntBits(m.p[p + 1] + f.dy - by); d[o + 2] = Float.floatToRawIntBits(f.z(x, z) - bz); int g = Math.round(255 * (rx * rx * .62f + rz * rz * .8f + ny * ny * (ny > 0 ? 1 : .5f))); g = Math.min(255, g); d[o + 3] = 0xFF000000 | g << 16 | g << 8 | g; d[o + 4] = Float.floatToRawIntBits(u0 + du * m.uv[i * 6 + c * 2]); d[o + 5] = Float.floatToRawIntBits(v0 + dv * m.uv[i * 6 + c * 2 + 1]); d[o + 7] = ((byte) (rx * 127) & 255) | ((byte) (ny * 127) & 255) << 8 | ((byte) (rz * 127) & 255) << 16; } l.add(new BakedQuad(d, -1, Direction.getNearest(ax, ay, az), s, false, false)); } out.put(e.getKey(), l); } return out;
    }
    @Override public List<BakedQuad> getQuads(BlockState st, Direction side, RandomSource r, ModelData data, RenderType t) {
        DecorBE.Look k = side == null ? data.get(DecorBE.LOOK) : null; if (k == null) return List.of(); var q = quads(k.key()); List<BakedQuad> a = q.getOrDefault(k.cell(), List.of()); if (k.miss().length == 0) return a; List<BakedQuad> o = new ArrayList<>(a); int cx = Geo.cx(k.cell()), cy = Geo.cy(k.cell()), cz = Geo.cz(k.cell());
        for (long c : k.miss()) for (BakedQuad b : q.getOrDefault(c, List.of())) o.add(move(b, Geo.cx(c) - cx, Geo.cy(c) - cy, Geo.cz(c) - cz)); return o;
    }
    static BakedQuad move(BakedQuad b, int x, int y, int z) { int[] d = b.getVertices().clone(); for (int i = 0; i < 4; i++) { d[i * 8] = Float.floatToRawIntBits(Float.intBitsToFloat(d[i * 8]) + x); d[i * 8 + 1] = Float.floatToRawIntBits(Float.intBitsToFloat(d[i * 8 + 1]) + y); d[i * 8 + 2] = Float.floatToRawIntBits(Float.intBitsToFloat(d[i * 8 + 2]) + z); } return new BakedQuad(d, -1, b.getDirection(), b.getSprite(), false, false); }
    @Override public TextureAtlasSprite getParticleIcon(ModelData d) { DecorBE.Look k = d.get(DecorBE.LOOK); return k == null ? base.getParticleIcon() : sprite(k.key().id()); }
    @Override public ChunkRenderTypeSet getRenderTypes(BlockState s, RandomSource r, ModelData d) { return ChunkRenderTypeSet.of(RenderType.solid()); }
    @Override public List<BakedQuad> getQuads(BlockState s, Direction d, RandomSource r) { return List.of(); }
    @Override public boolean useAmbientOcclusion() { return false; } @Override public boolean isGui3d() { return true; } @Override public boolean usesBlockLight() { return true; } @Override public boolean isCustomRenderer() { return false; } @Override public TextureAtlasSprite getParticleIcon() { return base.getParticleIcon(); } @Override public ItemOverrides getOverrides() { return ItemOverrides.EMPTY; }
}
