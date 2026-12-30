package ru.tvink.staledit;

import java.util.*;
import net.minecraft.core.BlockPos;

/** Что сейчас у одного редактора */
final class Session {
    final Deque<Rec.Op> undo = new ArrayDeque<>(), redo = new ArrayDeque<>();
    Sel sel; Clip hold; Sel src; Rec.Op stroke; int level; final Map<Long, float[]> acc = new HashMap<>();
    /** выделение: коробка и, если дом найден сам, его пятно в плане */
    static final class Sel {
        final BlockPos a, b; BitSet foot; boolean ground; /** зелень на крыше: стоит на доме, а не на земле */ Set<BlockPos> more = Set.of();
        Sel(BlockPos p, BlockPos q) { a = new BlockPos(Math.min(p.getX(), q.getX()), Math.min(p.getY(), q.getY()), Math.min(p.getZ(), q.getZ())); b = new BlockPos(Math.max(p.getX(), q.getX()), Math.max(p.getY(), q.getY()), Math.max(p.getZ(), q.getZ())); }
        int w() { return b.getX() - a.getX() + 1; } int h() { return b.getY() - a.getY() + 1; } int l() { return b.getZ() - a.getZ() + 1; }
        boolean in(int x, int z) { return x >= a.getX() && z >= a.getZ() && x <= b.getX() && z <= b.getZ() && (foot == null || foot.get((z - a.getZ()) * w() + x - a.getX())); }
        long volume() { return (long) w() * h() * l(); }
    }
}
