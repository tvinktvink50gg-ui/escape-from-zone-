package ru.tvink.stalinterior;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.VoxelShape;
import team.creative.littletiles.common.action.LittleAction;
import team.creative.littletiles.common.block.entity.BETiles;
import team.creative.littletiles.common.block.little.element.LittleElement;
import team.creative.littletiles.common.block.mc.BlockTile;
import team.creative.littletiles.common.grid.LittleGrid;
import team.creative.littletiles.common.math.box.LittleBox;

import java.util.ArrayList;
import java.util.List;

/** Связка с LittleTiles: тонкая стена делается настоящими «маленькими блоками», остальная клетка остаётся свободной. */
public final class LtCompat {
    private LtCompat() {}
    static Boolean on;
    public static boolean loaded() {
        if (on == null) on = net.minecraftforge.fml.ModList.get().isLoaded("littletiles");
        return on;
    }

    /** true — получилось; false — блок LittleTiles не принимает, остаётся наш вариант */
    public static boolean make(Level lv, BlockPos p, BlockState src, VoxelShape shape) {
        if (!loaded()) return false;
        try { return Impl.make(lv, p, src, shape); } catch (Throwable t) { return false; }
    }

    /** поставить воксели (координаты в сетке grid, начало — minCorner блока origin) мини-блоками; вернуть занятые клетки */
    public static List<BlockPos> place(Level lv, BlockPos origin, ObjVox.Result r, int grid, int rot, int ox, int oz) {
        return Impl.place(lv, origin, r, grid, rot, ox, oz);
    }

    public static int[] optimize(net.minecraft.server.level.ServerLevel lv, BlockPos c, int r) {
        try { return Impl.optimize(lv, c, r); } catch (Throwable t) { return new int[3]; }
    }

    static final class Impl {
        static int[] optimize(net.minecraft.server.level.ServerLevel lv, BlockPos c, int r) {
            int[] res = new int[3]; List<BETiles> list = new ArrayList<>();
            for (int cx = (c.getX() - r) >> 4; cx <= (c.getX() + r) >> 4; cx++)
                for (int cz = (c.getZ() - r) >> 4; cz <= (c.getZ() + r) >> 4; cz++) {
                    var ch = lv.getChunkSource().getChunkNow(cx, cz); if (ch == null) continue;
                    for (var be : ch.getBlockEntities().values())
                        if (be instanceof BETiles t && t.getBlockPos().distSqr(c) <= (double) r * r) list.add(t);
                }
            for (BETiles t : list) {
                res[0]++;
                try { if (t.optimizeTiles()) res[1]++; if (t.convertBlockToVanilla()) res[2]++; } catch (Throwable ignored) {}
            }
            return res;
        }

        static List<BlockPos> place(Level lv, BlockPos origin, ObjVox.Result r, int grid, int rot, int ox, int oz) {
            BlockState base = net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(new net.minecraft.resources.ResourceLocation("littletiles", "colored_clean")).defaultBlockState();
            if (base.isAir()) base = net.minecraft.world.level.block.Blocks.WHITE_CONCRETE.defaultBlockState();
            // клетка -> цвет -> набор вокселей
            java.util.Map<BlockPos, java.util.Map<Integer, java.util.Set<Long>>> cells = new java.util.HashMap<>();
            for (var e : r.vox.entrySet()) {
                long k = e.getKey();
                int x = ObjVox.Result.kx(k), y = ObjVox.Result.ky(k), z = ObjVox.Result.kz(k);
                int rx, rz;
                switch (rot & 3) { case 1 -> { rx = r.sz - 1 - z; rz = x; } case 2 -> { rx = r.sx - 1 - x; rz = r.sz - 1 - z; } case 3 -> { rx = z; rz = r.sx - 1 - x; } default -> { rx = x; rz = z; } }
                int wx = rx + ox, wy = y, wz = rz + oz;
                BlockPos cell = origin.offset(Math.floorDiv(wx, grid), Math.floorDiv(wy, grid), Math.floorDiv(wz, grid));
                long lk = ObjVox.Result.key(Math.floorMod(wx, grid), Math.floorMod(wy, grid), Math.floorMod(wz, grid));
                cells.computeIfAbsent(cell, q -> new java.util.HashMap<>()).computeIfAbsent(e.getValue(), q -> new java.util.HashSet<>()).add(lk);
            }
            List<BlockPos> done = new ArrayList<>();
            LittleGrid g = LittleGrid.get(grid);
            for (var ce : cells.entrySet()) {
                BlockPos p = ce.getKey();
                if (!lv.getBlockState(p).canBeReplaced()) continue;
                lv.setBlock(p, BlockTile.getStateByAttribute(lv, p, 0), 3);
                if (!(lv.getBlockEntity(p) instanceof BETiles be)) continue;
                be.convertTo(g);
                final BlockState fb = base;
                be.updateTiles(i -> {
                    for (var col : ce.getValue().entrySet()) i.noneStructureTiles().add(new LittleElement(fb, col.getKey()), merge(col.getValue(), grid));
                });
                done.add(p);
            }
            return done;
        }

        /** жадное слияние вокселей одного цвета в коробки */
        static List<LittleBox> merge(java.util.Set<Long> set, int n) {
            boolean[][][] f = new boolean[n][n][n];
            for (long k : set) f[ObjVox.Result.kx(k)][ObjVox.Result.ky(k)][ObjVox.Result.kz(k)] = true;
            List<LittleBox> out = new ArrayList<>();
            for (int y = 0; y < n; y++) for (int z = 0; z < n; z++) for (int x = 0; x < n; x++) {
                if (!f[x][y][z]) continue;
                int x2 = x; while (x2 + 1 < n && f[x2 + 1][y][z]) x2++;
                int z2 = z; outer: while (z2 + 1 < n) { for (int i = x; i <= x2; i++) if (!f[i][y][z2 + 1]) break outer; z2++; }
                int y2 = y; outer2: while (y2 + 1 < n) { for (int i = x; i <= x2; i++) for (int j = z; j <= z2; j++) if (!f[i][y2 + 1][j]) break outer2; y2++; }
                for (int i = x; i <= x2; i++) for (int j = z; j <= z2; j++) for (int l = y; l <= y2; l++) f[i][l][j] = false;
                out.add(new LittleBox(x, y, z, x2 + 1, y2 + 1, z2 + 1));
            }
            return out;
        }

        static boolean make(Level lv, BlockPos p, BlockState src, VoxelShape shape) {
            if (!LittleAction.isBlockValid(src)) return false;
            List<LittleBox> boxes = new ArrayList<>();
            for (AABB a : shape.toAabbs())
                boxes.add(new LittleBox(r(a.minX), r(a.minY), r(a.minZ), r(a.maxX), r(a.maxY), r(a.maxZ)));
            if (boxes.isEmpty()) return false;
            lv.setBlock(p, BlockTile.getStateByAttribute(lv, p, 0), 3);
            if (!(lv.getBlockEntity(p) instanceof BETiles be)) return false;
            be.convertTo(LittleGrid.get(16));
            be.updateTiles(i -> i.noneStructureTiles().add(new LittleElement(src, -1), boxes));
            return true;
        }
        static int r(double v) { return (int) Math.round(v * 16); }
    }
}
