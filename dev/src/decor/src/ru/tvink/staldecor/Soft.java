package ru.tvink.staldecor;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/** Мягкие блоки: породы карьера, тропы и щебень сглаживаются вместе с землёй stalflora (форма и столкновения — тут, картинку рисует stalgraf). */
public final class Soft {
    private static final Set<String> NAMES = Set.of("clay_yellow", "clay_gray", "sand_brown", "lignite", "limestone", "crushed", "dirt_road"); private static final Map<Block, Integer> KIND = new ConcurrentHashMap<>(); public static final float ASK = 12345f;
    private static int kind(Block b) { Integer k = KIND.get(b); if (k == null) { var id = BuiltInRegistries.BLOCK.getKey(b); k = !id.getNamespace().equals(StalDecor.ID) ? 0 : NAMES.contains(id.getPath()) ? 1 : b instanceof Tiles.Layer ? 2 : 0; KIND.put(b, k); } return k; }
    public static boolean is(BlockState s) { return kind(s.getBlock()) == 1; } public static boolean layer(BlockState s) { return kind(s.getBlock()) == 2; }
    /** высота угла по верхам четырёх столбов (t — таблица 5×5 верхов). Перепад 1 — скат; 2–4 — скат у верхней кромки, ниже стенка (раньше при перепаде больше двух угол оставался вверху, и рядом с опущенным торчал клин); ровно на нашей породе — ровно, без кочек: там стоят вещи */
    public static float corner(BlockGetter l, int[] t, int dx, int dz, int x, int z) {
        int lo = Integer.MAX_VALUE, hi = Integer.MIN_VALUE; for (int i = dz - 1; i <= dz; i++) for (int j = dx - 1; j <= dx; j++) { int q = t[(i + 2) * 5 + j + 2]; if (q == Integer.MIN_VALUE) return vert(l, x + dx, t[12] - 1, z + dz); lo = Math.min(lo, q); hi = Math.max(hi, q); }
        if (hi - lo > 4) return Float.NaN; if (hi != lo) return hi - 1; BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos(); for (int i = dz - 1; i <= dz; i++) for (int j = dx - 1; j <= dx; j++) if (is(l.getBlockState(p.set(x + j, lo - 1, z + i)))) return lo; return ASK;
    }

    private static final Set<Block> EARTH = Set.of(Blocks.GRASS_BLOCK, Blocks.DIRT, Blocks.COARSE_DIRT, Blocks.PODZOL, Blocks.ROOTED_DIRT, Blocks.MUD, Blocks.MYCELIUM, Blocks.MOSS_BLOCK, Blocks.GRAVEL, Blocks.SAND, Blocks.RED_SAND, Blocks.CLAY);
    /** общая высота угла (x, z), где рядом лежит слой дороги: слои 1/8 блока сходятся без ступенек, край дороги спускается к земле, а земля выше дороги — к дороге. NaN — общей высоты нет */
    public static float vert(BlockGetter l, int x, int y, int z) {
        float lo = 99, hi = -99, sum = 0, g = 99, top = -99, wall = -99, fix = Float.NaN; int n = 0; BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos(); LevelReader w = l instanceof LevelReader r ? r : null;
        for (int i = 0; i < 4; i++) {
            int a = x - 1 + (i & 1), b = z - 1 + (i >> 1); if (w != null && !w.hasChunkAt(p.set(a, y, b))) return Float.NaN;
            for (int k = 3; k >= -3; k--) {
                BlockState s = l.getBlockState(p.set(a, y + k, b)); if (s.isAir()) continue; if (layer(s)) { float t = k + s.getValue(Tiles.Layer.N) / 8f; lo = Math.min(lo, t); hi = Math.max(hi, t); sum += t; n++; wall = Math.max(wall, k); break; } if (!s.getFluidState().isEmpty()) return Float.NaN; if (!s.canOcclude()) continue;
                if (k < 3 && (is(s) || EARTH.contains(s.getBlock()))) { g = Math.min(g, k + 1); top = Math.max(top, k + 1); } else { wall = Math.max(wall, k + 1); if (Float.isNaN(fix)) fix = k + 1; } break;
            }
        }
        if (n == 0 || hi - lo > 1.01f) return Float.NaN; float c = sum / n, m = (float) Math.floor(hi - .001f); if (m > lo - .001f && m < hi) c = m; if (Math.abs(fix - c) < .27f) c = fix; float base = (float) Math.ceil(lo - .001f) - 1; if (g <= base + .01f) c = base; if (top > -9) c = Math.max(c, Math.max(top - 1, Math.min(wall, top))); return y + c;      // ниже соседнего целого блока угол не опускать: бок соседа там не рисуется, будет дыра
    }
    /** верх слоя в четырёх углах клетки (00, 10, 11, 01), доли блока */
    public static float[] layer(BlockGetter l, BlockPos p, BlockState s) {
        float own = s.getValue(Tiles.Layer.N) / 8f; float[] h = new float[4]; for (int i = 0; i < 4; i++) { float f = vert(l, p.getX() + (i == 1 || i == 2 ? 1 : 0), p.getY(), p.getZ() + (i > 1 ? 1 : 0)); h[i] = Float.isNaN(f) ? own : Math.max(1 / 128f, Math.min(1, f - p.getY())); } return h;
    }
    private static final Map<Integer, VoxelShape> SHAPE = new ConcurrentHashMap<>();
    /** столкновения слоя — той же формы, что и картинка */
    public static VoxelShape solid(BlockGetter l, BlockPos p, BlockState s, VoxelShape flat) {
        if (l instanceof LevelChunk c) l = c.getLevel(); else if (l instanceof ChunkAccess || l == EmptyBlockGetter.INSTANCE) return flat; float[] h = layer(l, p, s); int key = 0; for (float f : h) key = key << 5 | Math.round(f * 16); int k0 = key;
        return SHAPE.computeIfAbsent(key, k -> { float a = (k0 >> 15 & 31) / 16f, b = (k0 >> 10 & 31) / 16f, c = (k0 >> 5 & 31) / 16f, d = (k0 & 31) / 16f; if (a == b && b == c && c == d) return Shapes.box(0, 0, 0, 1, Math.max(a, 1 / 16f), 1); VoxelShape v = Shapes.empty();
            for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) { float u = (j + .5f) / 4, w = (i + .5f) / 4, y = Math.max(1, Math.round(((a * (1 - u) + b * u) * (1 - w) + (d * (1 - u) + c * u) * w) * 16)) / 16f; v = Shapes.joinUnoptimized(v, Shapes.box(j / 4., 0, i / 4., (j + 1) / 4., y, (i + 1) / 4.), net.minecraft.world.phys.shapes.BooleanOp.OR); } return v.optimize(); });
    }
}
