package ru.tvink.staledit;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;

/** Кисть по земле. Столбики, на которых что-то построено или растёт дерево, не трогает */
final class Land {
    static final int UP = 0, SMOOTH = 1, FLAT = 2, PAINT = 3;
    static void brush(ServerLevel w, BlockPos c, int mode, int r, int dir, int level, BlockState mat, Map<Long, float[]> acc) {
        int R = r + 2, n = 2 * R + 1; int[] h = new int[n * n]; for (int x = 0; x < n; x++) for (int z = 0; z < n; z++) h[z * n + x] = Ops.surface(w, c.getX() + x - R, c.getZ() + z - R); Random q = new Random();
        for (int x = 2; x < n - 2; x++) for (int z = 2; z < n - 2; z++) {
            double d = Math.hypot(x - R, z - R) / (r + .5); final int y = h[z * n + x]; if (d > 1 || y == Integer.MIN_VALUE || Math.abs(y - c.getY()) > r + 24) continue; double f = .5 + .5 * Math.cos(Math.PI * d); int X = c.getX() + x - R, Z = c.getZ() + z - R, t = y;
            switch (mode) {
                case PAINT -> { if (mat != null && Kind.ground(w.getBlockState(new BlockPos(X, y, Z))) && (d < .75 || q.nextDouble() < (1 - d) * 3)) { Rec.put(w, new BlockPos(X, y, Z), mat, null); BlockPos up = new BlockPos(X, y + 1, Z); BlockState p = w.getBlockState(up); if (!p.isAir() && Kind.soft(p) && p.getFluidState().isEmpty() && !p.canSurvive(w, up)) Rec.put(w, up, Ops.AIR, null); } continue; }
                case FLAT -> t = y + Integer.signum(level - y) * Math.min(Math.abs(level - y), f > .3 || q.nextDouble() < f * 3 ? 2 : 0);
                case SMOOTH -> { double a = 0, b = 0; for (int i = -2; i < 3; i++) for (int j = -2; j < 3; j++) { int v = h[(z + j) * n + x + i]; if (v == Integer.MIN_VALUE) continue; double k = 1.0 / (1 + i * i + j * j); a += v * k; b += k; } int m = (int) Math.round(a / b); t = y + Integer.signum(m - y); }
                default -> { float[] v = acc.computeIfAbsent((long) X << 32 | Z & 0xFFFFFFFFL, k -> new float[]{y, 0}); v[1] += (float) (dir * f * .34); t = Math.round(v[0] + v[1]); }   // купол, а не столбы: высота копится плавно
            }
            if (t != y) set(w, X, Z, y, t);
        }
    }
    static void set(ServerLevel w, int x, int z, int y, int t) {
        if (t <= w.getMinBuildHeight() + 1 || t > w.getMaxBuildHeight() - 4) return; BlockState top = w.getBlockState(new BlockPos(x, y, z)), sub = w.getBlockState(new BlockPos(x, y - 1, z)), a = w.getBlockState(new BlockPos(x, y + 1, z)), b = w.getBlockState(new BlockPos(x, y + 2, z)); if (top.is(Blocks.BEDROCK)) return;
        boolean wet = Ops.wet(a) && a.getBlock() instanceof LiquidBlock; if (!Kind.ground(sub) || sub.is(Blocks.BEDROCK)) sub = Blocks.DIRT.defaultBlockState(); if (top.is(Blocks.GRASS_BLOCK) && sub.is(Blocks.GRASS_BLOCK)) sub = Blocks.DIRT.defaultBlockState(); boolean plant = !wet && !a.isAir() && Kind.soft(a) && a.getFluidState().isEmpty();
        if (plant) { Rec.put(w, new BlockPos(x, y + 2, z), b.is(a.getBlock()) ? Ops.AIR : b, null); Rec.put(w, new BlockPos(x, y + 1, z), Ops.AIR, null); }
        for (int i = y; i < t; i++) Rec.put(w, new BlockPos(x, i, z), i < y ? sub : sub, null); for (int i = y; i > t; i--) Rec.put(w, new BlockPos(x, i, z), wet ? Blocks.WATER.defaultBlockState() : Ops.AIR, null);
        Rec.put(w, new BlockPos(x, t, z), top, null); if (plant) { Rec.put(w, new BlockPos(x, t + 1, z), a, null); if (b.is(a.getBlock())) Rec.put(w, new BlockPos(x, t + 2, z), b, null); }
    }
}
