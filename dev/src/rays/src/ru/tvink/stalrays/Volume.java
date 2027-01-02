package ru.tvink.stalrays;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.util.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.*;
import net.minecraft.world.phys.*;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.joml.Vector3f;
import org.lwjgl.system.MemoryUtil;

import java.nio.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.stream.IntStream;

/**
 * Куда вокруг игрока попадает солнце: для каждой клетки — доля света (луч к солнцу сквозь блоки, с точной формой тонких стен и крыш) и свет неба.
 * Считается в фоне; видеокарта получает объёмную картинку RG8.
 */
final class Volume {
    private Volume() {}
    /** готовый расчёт: угол в мире, размер, точки */
    record Done(int x, int y, int z, int nx, int ny, int nz, ByteBuffer data) {}
    private static final ExecutorService POOL = Executors.newSingleThreadExecutor(r -> { Thread t = new Thread(r, "stalrays"); t.setDaemon(true); t.setPriority(Thread.MIN_PRIORITY); return t; });
    private static final ForkJoinPool FAN = new ForkJoinPool(Math.max(1, Math.min(4, Runtime.getRuntime().availableProcessors() / 3)), p -> { var t = ForkJoinPool.defaultForkJoinWorkerThreadFactory.newThread(p); t.setPriority(Thread.MIN_PRIORITY); t.setName("stalrays-" + t.getPoolIndex()); return t; }, null, false);
    private static volatile Done done; private static volatile boolean busy; private static long last; private static int lx, ly, lz; private static final Vector3f ldir = new Vector3f(); private static volatile int epoch; static volatile long ms;

    static void reset() { epoch++; Done d = done; done = null; if (d != null) MemoryUtil.memFree(d.data); last = 0; }
    static Done take() { Done d = done; done = null; return d; }

    /** раз в полсекунды, если игрок отошёл, солнце сдвинулось или прошло время (кто-то ломал блоки) */
    static void ask(ClientLevel w, Vec3 cam, Vector3f dir) {
        long now = System.currentTimeMillis(); if (busy || done != null || now - last < 450) return; int q = StalRays.quality, n = q >= 3 ? 160 : q == 2 ? 128 : 96, h = q >= 3 ? 96 : q == 2 ? 80 : 64;
        int x = Mth.floor(cam.x / 4) * 4 - n / 2, y = Mth.floor(cam.y / 4) * 4 - h * 5 / 12, z = Mth.floor(cam.z / 4) * 4 - n / 2; boolean far = Math.abs(x - lx) > 8 || Math.abs(y - ly) > 8 || Math.abs(z - lz) > 8; if (!far && ldir.dot(dir) > .999995f && now - last < 2200) return;
        busy = true; last = now; lx = x; ly = y; lz = z; ldir.set(dir); int e = epoch, sx0 = x >> 4, sz0 = z >> 4, cx = (x + n - 1 >> 4) - sx0 + 1, cz = (z + n - 1 >> 4) - sz0 + 1, sy0 = y >> 4, cy = (y + h - 1 >> 4) - sy0 + 1;
        LevelChunkSection[] sec = new LevelChunkSection[cx * cy * cz]; Object[] sky = new Object[cx * cy * cz]; List<BlockEntity> be = new ArrayList<>(); var le = w.getLightEngine().getLayerListener(LightLayer.SKY);
        for (int i = 0; i < cx; i++) for (int k = 0; k < cz; k++) { LevelChunk c = w.getChunkSource().getChunk(sx0 + i, sz0 + k, false); if (c != null) for (BlockEntity t : c.getBlockEntities().values()) { int Y = t.getBlockPos().getY() - y; if (Y >= 0 && Y < h && own(t.getBlockState().getBlock())) be.add(t); } for (int j = 0; j < cy; j++) { int o = i + (k + j * cz) * cx, si = sy0 + j - w.getMinSection(); if (c != null && si >= 0 && si < c.getSections().length) { LevelChunkSection s = c.getSections()[si]; if (!s.hasOnlyAir()) sec[o] = s; } SectionPos sp = SectionPos.of(sx0 + i, sy0 + j, sz0 + k); DataLayer d = le.getDataLayerData(sp); sky[o] = d != null ? d : (Object) (c == null ? 15 : w.getBrightness(LightLayer.SKY, new BlockPos((sx0 + i) * 16 + 8, (sy0 + j) * 16 + 8, (sz0 + k) * 16 + 8))); } }
        Vector3f d = new Vector3f(dir); int S = q >= 3 ? 4 : q == 2 ? 2 : 1;
        POOL.execute(() -> { try { long t0 = System.nanoTime(); Done r = new Job(x, y, z, n, h, sec, sky, sx0, sy0, sz0, cx, cy, cz, d, S, be).run(); ms = (System.nanoTime() - t0) / 1000000; if (e == epoch) done = r; else MemoryUtil.memFree(r.data); } catch (Throwable t) { StalRays.LOG.warn("расчёт света", t); } finally { busy = false; } });
    }

    // ------------------------------------------------------------ чем блок закрывает свет
    private static final int AIR = 0, SOLID = 1, LEAF = 2; private static volatile int[] CLS = new int[0]; private static final int B0 = 7; private static final List<float[]> BOX = new ArrayList<>(); private static final Map<FloatBuffer, Integer> KEY = new HashMap<>();
    /** сколько света проходит сквозь листву: обычная, редкая … густая */
    private static final float[] THIN = {1, 0, .62f, .86f, .7f, .5f, .3f};
    private static int cls(BlockState s) {
        int id = Block.BLOCK_STATE_REGISTRY.getId(s); int[] c = CLS; if (id < 0) return AIR; if (c.length == 0) synchronized (BOX) { if (CLS.length == 0) { int[] n = new int[Block.BLOCK_STATE_REGISTRY.size() + 64]; Arrays.fill(n, -1); CLS = n; } c = CLS; } if (id >= c.length) return AIR; int v = c[id]; if (v < 0) c[id] = v = make(s); return v;
    }
    private static int make(BlockState s) {
        try {
            if (s.isAir() || s.getRenderShape() == RenderShape.INVISIBLE) return AIR; Block b = s.getBlock(); if (b instanceof LeavesBlock) return LEAF; if (b instanceof AbstractGlassBlock || b instanceof IronBarsBlock) return AIR; String n = BuiltInRegistries.BLOCK.getKey(b).toString(); if (n.matches(".*(window_boarded|boards).*")) return LEAF; if (n.matches(".*(glass|window|steklo|okno|_pane).*")) return AIR; if (n.matches(".*(leaves|foliage|listva).*")) return LEAF;
            if (own(b)) return AIR; boolean tree = n.startsWith("stalflora:tree_") && !n.contains("puddle");
            VoxelShape v = s.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO); if (v.isEmpty()) return tree ? crown(s) : AIR; if (Block.isShapeFullBlock(v)) return s.canOcclude() || !s.propagatesSkylightDown(EmptyBlockGetter.INSTANCE, BlockPos.ZERO) ? SOLID : AIR;
            return box(v, 0);
        } catch (Throwable t) { return AIR; }
    }

    private static int box(VoxelShape v, int grid) {
        List<AABB> l = v.toAabbs(); if (l.isEmpty()) return AIR; if (l.size() > 16 || BOX.size() > 24000) l = List.of(v.bounds()); int g = BOX.size() > 24000 ? 2 : grid; float[] f = new float[l.size() * 6]; int i = 0;
        for (AABB a : l) { double[] e = {a.minX, a.minY, a.minZ, a.maxX, a.maxY, a.maxZ}; for (int k = 0; k < 6; k++) f[i++] = g == 0 ? (float) e[k] : (float) (k < 3 ? Math.floor(e[k] * g + .01) : Math.ceil(e[k] * g - .01)) / g; }
        synchronized (BOX) { Integer k = KEY.get(FloatBuffer.wrap(f)); if (k == null) { if (BOX.size() > 32000) return LEAF; k = BOX.size() + B0; BOX.add(f); KEY.put(FloatBuffer.wrap(f), k); } return k; }
    }
    /** клетка кроны: сколько в ней листьев — столько света она и задержит */
    private static int crown(BlockState s) {
        float a = 0; var m = Minecraft.getInstance().getBlockRenderer().getBlockModel(s); RandomSource r = RandomSource.create(0);
        for (int k = 0; k < 7; k++) for (BakedQuad q : m.getQuads(s, k < 6 ? Direction.from3DDataValue(k) : null, r, net.minecraftforge.client.model.data.ModelData.EMPTY, null)) { int[] v = q.getVertices(); int t = v.length / 4; float[] p = new float[12]; for (int i = 0; i < 4; i++) for (int c = 0; c < 3; c++) p[i * 3 + c] = Float.intBitsToFloat(v[i * t + c]); a += tri(p, 0, 3, 6) + tri(p, 0, 6, 9); }
        float o = (float) Math.exp(-a * .07f); return o > .93f ? AIR : o > .78f ? 3 : o > .6f ? 4 : o > .4f ? 5 : 6;
    }
    private static float tri(float[] p, int a, int b, int c) { float x = p[b] - p[a], y = p[b + 1] - p[a + 1], z = p[b + 2] - p[a + 2], u = p[c] - p[a], v = p[c + 1] - p[a + 1], w = p[c + 2] - p[a + 2], i = y * w - z * v, j = z * u - x * w, k = x * v - y * u; return (float) Math.sqrt(i * i + j * j + k * k) / 2; }

    // ------------------------------------------------------------ вещи, у которых форма своя в каждой клетке: staldecor:decor, stalprops:free
    private static final Map<Block, Boolean> OWN = new ConcurrentHashMap<>(); private static boolean own(Block b) { return OWN.computeIfAbsent(b, k -> { String n = BuiltInRegistries.BLOCK.getKey(k).toString(); return n.equals("staldecor:decor") || n.equals("stalprops:free"); }); }
    private record One(BlockEntity t) implements BlockGetter {
        @Override public BlockEntity getBlockEntity(BlockPos p) { return t; } @Override public BlockState getBlockState(BlockPos p) { return t.getBlockState(); } @Override public net.minecraft.world.level.material.FluidState getFluidState(BlockPos p) { return t.getBlockState().getFluidState(); } @Override public int getHeight() { return 384; } @Override public int getMinBuildHeight() { return -64; }
    }
    private static java.lang.reflect.Field key; private static final java.util.regex.Pattern AIRY = java.util.regex.Pattern.compile("id=(picket(_.*)?|picketb_gate|cage|crane_gantry|mast|antenna.*|radar|overhead_line|wires?|glass_case|chain_ride|glovebox|bus_stop_new|balcony_glazed|play_tower),"); private static final Map<VoxelShape, Integer> SHAPE = Collections.synchronizedMap(new WeakHashMap<>());
    private static int thing(BlockEntity t) {
        VoxelShape v = t.getBlockState().getCollisionShape(new One(t), t.getBlockPos()); if (v.isEmpty()) return AIR;
        try { if (t.getClass().getSimpleName().equals("DecorBE")) { if (key == null) key = t.getClass().getField("key"); if (AIRY.matcher(String.valueOf(key.get(t))).find()) return 4; } } catch (Throwable e) { return AIR; }
        Integer k = SHAPE.get(v); if (k == null) SHAPE.put(v, k = box(v, 8)); return k;
    }

    private record Job(int x0, int y0, int z0, int n, int h, LevelChunkSection[] sec, Object[] sky, int sx, int sy, int sz, int cx, int cy, int cz, Vector3f d, int S, List<BlockEntity> be) {
        Done run() throws Exception {
            short[] o = new short[n * n * h]; byte[] sk = new byte[n * n * h]; int[] top = {-1};
            FAN.submit(() -> IntStream.range(0, h).parallel().forEach(y -> { int wy = y0 + y, j = (wy >> 4) - sy; boolean any = false; for (int z = 0; z < n; z++) for (int x = 0; x < n; x++) { int wx = x0 + x, wz = z0 + z, q = (wx >> 4) - sx + ((wz >> 4) - sz + j * cz) * cx, i = x + (z + y * n) * n; Object l = sky[q]; sk[i] = (byte) (l instanceof DataLayer a ? a.get(wx & 15, wy & 15, wz & 15) : (Integer) l); LevelChunkSection s = sec[q]; if (s == null) continue; int c = cls(s.getBlockState(wx & 15, wy & 15, wz & 15)); if (c != 0) { o[i] = (short) c; any = true; } } if (any) synchronized (top) { top[0] = Math.max(top[0], y); } })).get();
            for (BlockEntity t : be) { BlockPos p = t.getBlockPos(); int x = p.getX() - x0, y = p.getY() - y0, z = p.getZ() - z0; if (x < 0 || y < 0 || z < 0 || x >= n || y >= h || z >= n) continue; int c = thing(t); if (c != AIR) { o[x + (z + y * n) * n] = (short) c; top[0] = Math.max(top[0], y); } }
            byte[] v = light(o, top[0]);
            ByteBuffer b = MemoryUtil.memAlloc(n * n * h * 2);
            // внутри сплошных блоков — среднее по соседям: на гранях не будет тёмной каймы
            for (int y = 0; y < h; y++) for (int z = 0; z < n; z++) for (int x = 0; x < n; x++) { int i = x + (z + y * n) * n, a = v[i] & 255, s = sk[i] * 17; if (o[i] == SOLID) { int c = 0, p = 0, q = 0; for (int k = 0; k < 6; k++) { int X = x + (k == 0 ? 1 : k == 1 ? -1 : 0), Y = y + (k == 2 ? 1 : k == 3 ? -1 : 0), Z = z + (k == 4 ? 1 : k == 5 ? -1 : 0); if (X < 0 || Y < 0 || Z < 0 || X >= n || Y >= h || Z >= n) continue; int m = X + (Z + Y * n) * n; if (o[m] == SOLID) continue; c++; p += v[m] & 255; q += sk[m] * 17; } if (c > 0) { a = p / c; s = q / c; } } b.put(i * 2, (byte) a).put(i * 2 + 1, (byte) s); }
            return new Done(x0, y0, z0, n, h, n, b);
        }
        /**
         * Лучи пускаем от солнца вниз сквозь весь объём: решётка с шагом в клетку, сдвинутая вдоль света. В каждом слое у каждой клетки ровно один луч — он и записывает, сколько света дошло.
         * Один проход вместо отдельного луча из каждой клетки; S проходов со сдвигом дают мягкий край.
         */
        private byte[] light(short[] o, int T) throws Exception {
            int[] N = {n, h, n}, st = {1, n * n, n}; float[] D = {d.x, d.y, d.z}; int A = Math.abs(D[1]) >= Math.abs(D[0]) && Math.abs(D[1]) >= Math.abs(D[2]) ? 1 : Math.abs(D[0]) >= Math.abs(D[2]) ? 0 : 2, B = A == 0 ? 1 : 0, C = A == 2 ? 1 : 2, L = N[A], sg = D[A] > 0 ? -1 : 1, a0 = D[A] > 0 ? L - 1 : 0;
            float b = -D[B] / Math.abs(D[A]), c = -D[C] / Math.abs(D[A]); float[][] J = S == 1 ? new float[][]{{0, 0}} : S == 2 ? new float[][]{{-.25f, -.25f}, {.25f, .25f}} : new float[][]{{-.375f, -.125f}, {.125f, -.375f}, {.375f, .125f}, {-.125f, .375f}}; float[][] bx; synchronized (BOX) { bx = BOX.toArray(new float[0][]); } byte[] v = new byte[n * n * h]; int part = 255 / J.length + 1;
            float mb = b * (L - 1), mc = c * (L - 1); int i0 = (int) Math.floor(Math.min(0, -mb)) - 1, i1 = N[B] + (int) Math.ceil(Math.max(0, -mb)) + 1, j0 = (int) Math.floor(Math.min(0, -mc)) - 1, j1 = N[C] + (int) Math.ceil(Math.max(0, -mc)) + 1;
            for (float[] q : J) FAN.submit(() -> IntStream.range(j0, j1).parallel().forEach(j -> { for (int i = i0; i < i1; i++) {
                float pb = i + .5f + q[0], pc = j + .5f + q[1]; int k0 = 0, k1 = L - 1;                                    // слои, в которых луч внутри объёма
                if (Math.abs(b) > 1e-5f) { float u = (0 - pb) / b, w = (N[B] - 1e-3f - pb) / b; k0 = Math.max(k0, (int) Math.ceil(Math.min(u, w))); k1 = Math.min(k1, (int) Math.floor(Math.max(u, w))); } else if (pb < 0 || pb >= N[B]) continue;
                if (Math.abs(c) > 1e-5f) { float u = (0 - pc) / c, w = (N[C] - 1e-3f - pc) / c; k0 = Math.max(k0, (int) Math.ceil(Math.min(u, w))); k1 = Math.min(k1, (int) Math.floor(Math.max(u, w))); } else if (pc < 0 || pc >= N[C]) continue;
                float t = 1; for (int k = k0; k <= k1; k++) {
                    float B1 = pb + b * k, C1 = pc + c * k; int cb = (int) B1, cc = (int) C1, ca = a0 + sg * k; if (cb < 0 || cc < 0 || cb >= N[B] || cc >= N[C]) break; int at = ca * st[A] + cb * st[B] + cc * st[C];
                    if (k > k0) t = step(o, bx, t, A, B, C, st, N, ca - sg + .5f, B1 - b, C1 - c, sg, b, c, ca - sg, (int) (B1 - b), (int) (C1 - c)); else if (o[at] == SOLID) t = 0; if (t < .02f) break;
                    v[at] = (byte) Math.min(255, (v[at] & 255) + Math.round(t * part));
                } } })).get();
            return v;
        }
        /** от середины слоя до середины следующего: какие клетки задел луч и что в них */
        private float step(short[] o, float[][] bx, float t, int A, int B, int C, int[] st, int[] N, float pa, float pb, float pc, int sg, float b, float c, int ca, int cb, int cc) {
            float tb = b > 1e-6f ? (cb + 1 - pb) / b : b < -1e-6f ? (cb - pb) / b : 9, tc = c > 1e-6f ? (cc + 1 - pc) / c : c < -1e-6f ? (cc - pc) / c : 9, ta = .5f; int q = o[ca * st[A] + cb * st[B] + cc * st[C]]; if (q >= B0 && wall(bx[q - B0], A, B, C, pa - ca, pb - cb, pc - cc, sg, b, c)) return 0;
            for (int i = 0; i < 4; i++) {
                float m = Math.min(ta, Math.min(tb, tc)); if (m >= 1) return t; if (m == ta) { ca += sg; ta = 9; } else if (m == tb) { cb += b > 0 ? 1 : -1; tb = 9; } else { cc += c > 0 ? 1 : -1; tc = 9; } if (cb < 0 || cc < 0 || ca < 0 || cb >= N[B] || cc >= N[C] || ca >= N[A]) return t;
                q = o[ca * st[A] + cb * st[B] + cc * st[C]]; if (q == AIR) continue; if (q == SOLID) return 0; if (q < B0) t *= THIN[q]; else if (wall(bx[q - B0], A, B, C, pa - ca, pb - cb, pc - cc, sg, b, c)) return 0;
            } return t;
        }
        /** тонкая стена, дверь, скат крыши: пересекает ли отрезок её коробки */
        private static boolean wall(float[] x, int A, int B, int C, float pa, float pb, float pc, float da, float db, float dc) {
            for (int i = 0; i < x.length; i += 6) { float lo = 0, hi = 1; for (int k = 0; k < 3; k++) { int ax = k == 0 ? A : k == 1 ? B : C; float p = k == 0 ? pa : k == 1 ? pb : pc, e = k == 0 ? da : k == 1 ? db : dc; if (Math.abs(e) < 1e-6f) { if (p < x[i + ax] || p > x[i + 3 + ax]) { lo = 2; break; } continue; } float u = (x[i + ax] - p) / e, w = (x[i + 3 + ax] - p) / e; lo = Math.max(lo, Math.min(u, w)); hi = Math.min(hi, Math.max(u, w)); } if (lo <= hi) return true; } return false;
        }
    }
}
