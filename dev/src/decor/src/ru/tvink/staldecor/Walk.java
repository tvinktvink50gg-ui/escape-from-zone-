package ru.tvink.staldecor;

import net.minecraft.core.*;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.pathfinder.BlockPathTypes;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.*;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Как мобы ходят мимо вещей неполной формы. Обычная игра знает только «пусто» и «блок»: через тонкую стенку она строит путь насквозь, а на ковёр, лужу и любую мелочь запрыгивает.
 * Здесь: низкое (до шага) и то, что у края клетки, — проход; остальное — «забор»: обойти, а не прыгать сверху.
 */
public final class Walk {
    private static final double STEP = .57; private static final Map<BlockState, Integer> MASK = new ConcurrentHashMap<>();      // биты: 1 — занята середина, 2/4/8/16 — выход на север/юг/запад/восток
    private Walk() {}

    public static BlockPathTypes type(BlockGetter l, BlockPos p, VoxelShape s) {
        if (s.isEmpty()) return BlockPathTypes.OPEN; double lo = s.min(Direction.Axis.Y); if (s.max(Direction.Axis.Y) <= STEP && lo < .01 && !thing(l, p.below())) return BlockPathTypes.OPEN; return pass(l, p, mask(s, lo < .01 && thing(l, p.below()) ? 0 : STEP)) ? BlockPathTypes.OPEN : BlockPathTypes.FENCE;
    }
    /** блоки других модов, форма которых от места не зависит: панели, решётки, мебель. null — решать игре */
    public static BlockPathTypes other(BlockGetter l, BlockPos p, BlockState s) {
        Integer m = MASK.get(s);
        if (m == null) {
            if (s.isAir() || s.getBlock() instanceof EntityBlock || s.is(net.minecraft.tags.BlockTags.CLIMBABLE) || s.getBlock() instanceof DoorBlock || s.getBlock() instanceof StairBlock || s.getBlock() instanceof LeavesBlock) m = 0;
            else { if (s.getBlock().hasDynamicShape()) return null; VoxelShape v = s.getCollisionShape(l, p); m = v.isEmpty() || v.max(Direction.Axis.Y) <= STEP ? 0 : mask(v, STEP); } MASK.put(s, m);
        }
        return m == 0 || pass(l, p, m) ? null : BlockPathTypes.FENCE;
    }
    private static boolean thing(BlockGetter l, BlockPos p) { BlockState s = l.getBlockState(p); return s.getBlock() instanceof DecorBlock; }
    /** занятые части клетки: сетка 8×8, моб шириной 0,6 идёт серединой */
    private static int mask(VoxelShape s, double step) {
        long g = 0; for (AABB b : s.toAabbs()) { if (b.maxY <= step && b.minY < .01) continue; int x0 = (int) Math.floor(b.minX * 8 + .01), x1 = (int) Math.ceil(b.maxX * 8 - .01), z0 = (int) Math.floor(b.minZ * 8 + .01), z1 = (int) Math.ceil(b.maxZ * 8 - .01); for (int z = Math.max(0, z0); z < Math.min(8, z1); z++) for (int x = Math.max(0, x0); x < Math.min(8, x1); x++) g |= 1L << (z * 8 + x); }
        int m = 0; for (int i = 0; i < 64; i++) { if ((g >> i & 1) == 0) continue; int x = i & 7, z = i >> 3; boolean cx = x > 0 && x < 7, cz = z > 0 && z < 7; if (x > 1 && x < 6 && z > 1 && z < 6) m |= 1; if (cx && z < 2) m |= 2; if (cx && z > 5) m |= 4; if (cz && x < 2) m |= 8; if (cz && x > 5) m |= 16; } return m;
    }
    /** середина свободна, а занятый край прижат к сплошному блоку (или свободны все четыре выхода) */
    private static boolean pass(BlockGetter l, BlockPos p, int m) {
        if ((m & 1) != 0) return false; if (m == 0) return true; Direction[] d = {Direction.NORTH, Direction.SOUTH, Direction.WEST, Direction.EAST}; for (int i = 0; i < 4; i++) if ((m >> i + 1 & 1) != 0) { BlockPos q = p.relative(d[i]); BlockState s = l.getBlockState(q); if (!s.isFaceSturdy(l, q, d[i].getOpposite())) return false; } return true;
    }
    /** моб стоит в клетке с неполной формой: прыгать стоит, только если он и правда в ней увяз */
    public static boolean stuck(Mob m) {                                                     // форму спрашивать именно для моба: сглаженная земля stalflora без него отвечает целым кубом
        BlockPos p = m.blockPosition(); VoxelShape s = m.level().getBlockState(p).getCollisionShape(m.level(), p, CollisionContext.of(m)); AABB b = m.getBoundingBox(); double w = Math.min(.05, b.getXsize() / 4); AABB in = new AABB(b.minX + w, b.minY + .02, b.minZ + w, b.maxX - w, b.minY + .5, b.maxZ - w).move(-p.getX(), -p.getY(), -p.getZ()); for (AABB a : s.toAabbs()) if (a.intersects(in)) return true; return false;
    }
}
