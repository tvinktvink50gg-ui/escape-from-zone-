package ru.tvink.stalzone;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.Half;
import ru.tvink.stalarts.anomaly.Anomaly;

import java.util.*;

/** Заброшенная деревня: хаты-мазанки вдоль грунтовых дорог, сараи, развалины, колодец, свалка с фоном. */
final class Village {
    private Village() {}

    static final BlockState AIR = Blocks.AIR.defaultBlockState();

    static boolean build(ServerLevel l, int cx, int cz, RandomSource r, boolean check) {
        Fields.Theme theme = Fields.theme(l, cx, cz);
        if (theme == Fields.Theme.NONE) return false;
        if (!l.getBlockState(new BlockPos(cx, B.surface(l, cx, cz) - 1, cz)).getFluidState().isEmpty()) return false;
        if (check) {
            int mn = 999, mx = -999;
            for (int dx = -30; dx <= 30; dx += 15) for (int dz = -30; dz <= 30; dz += 15) {
                int y = B.surface(l, cx + dx, cz + dz); mn = Math.min(mn, y); mx = Math.max(mx, y);
            }
            if (mx - mn > 20) return false;
        }
        boolean axisX = r.nextBoolean();
        int mainLen = 40 + r.nextInt(8), crossLen = 30 + r.nextInt(12);
        // дороги
        for (int u = -mainLen; u <= mainLen; u++) for (int v = -1; v <= 1; v++) road(l, w(cx, cz, u, v, axisX), r);
        for (int v = -crossLen; v <= crossLen; v++) for (int u = -1; u <= 1; u++) road(l, w(cx, cz, u, v, axisX), r);
        well(l, cx, cz, r);

        // участки под дома: {u, v-сторона(±1), вдоль главной?}
        List<int[]> slots = new ArrayList<>();
        for (int u : new int[]{-36, -24, -12, 12, 24, 36}) for (int s : new int[]{-1, 1}) slots.add(new int[]{u, s, 1});
        for (int v : new int[]{-34, -22, 22, 34}) for (int s : new int[]{-1, 1}) slots.add(new int[]{v, s, 0});
        Collections.shuffle(slots, new Random(r.nextLong()));
        int houses = 7 + r.nextInt(4), cellar = r.nextInt(3), built = 0;
        for (int[] sl : slots) {
            if (built >= houses) break;
            int u, v, fu, fv;   // точка фасада и направление к дороге
            if (sl[2] == 1) { u = sl[0]; v = 4 * sl[1]; fu = 0; fv = -sl[1]; }
            else { v = sl[0]; u = 4 * sl[1]; fu = -sl[1]; fv = 0; }
            if (Math.abs(u) > mainLen - 4 && sl[2] == 1 || Math.abs(v) > crossLen - 2 && sl[2] == 0) continue;
            int[] p = w(cx, cz, u, v, axisX);
            int[] f = axisX ? new int[]{fu, fv} : new int[]{fv, fu};
            int rot = f[1] == -1 ? 0 : f[0] == 1 ? 1 : f[1] == 1 ? 2 : 3;
            int kind = r.nextInt(100);
            boolean ok = house(l, p[0], p[1], rot, r, kind < 55 ? 0 : kind < 80 ? 1 : 2, built == cellar);
            if (ok) built++;
        }
        // свалка у конца дороги: бочки, радиационный очаг
        int[] dump = w(cx, cz, (r.nextBoolean() ? 1 : -1) * (mainLen + 6), r.nextInt(9) - 4, axisX);
        dump(l, dump[0], dump[1], r);
        // аномальное поле неподалёку
        double ang = r.nextDouble() * Math.PI * 2;
        int fx = cx + (int) (Math.cos(ang) * (55 + r.nextInt(15))), fz = cz + (int) (Math.sin(ang) * (55 + r.nextInt(15)));
        Fields.field(l, fx, fz, r);
        return true;
    }

    static int[] w(int cx, int cz, int u, int v, boolean axisX) { return axisX ? new int[]{cx + u, cz + v} : new int[]{cx + v, cz + u}; }

    static void road(ServerLevel l, int[] p, RandomSource r) {
        int y = B.surface(l, p[0], p[1]) - 1;
        BlockPos pos = new BlockPos(p[0], y, p[1]);
        BlockState s = l.getBlockState(pos);
        if (!(s.is(Blocks.GRASS_BLOCK) || s.is(Blocks.DIRT) || s.is(Blocks.PODZOL) || s.is(Blocks.COARSE_DIRT) || s.is(Blocks.SAND)
                || s.is(Blocks.MYCELIUM) || s.is(Blocks.ROOTED_DIRT) || s.is(Blocks.SNOW_BLOCK) || s.is(Blocks.MUD))) return;
        int k = r.nextInt(100);
        BlockState n = k < 55 ? Blocks.DIRT_PATH.defaultBlockState() : k < 78 ? Blocks.COARSE_DIRT.defaultBlockState() : k < 92 ? Blocks.GRAVEL.defaultBlockState() : s;
        l.setBlock(pos, n, 2);
        BlockState up = l.getBlockState(pos.above());
        if (!up.isAir() && up.canBeReplaced() && up.getFluidState().isEmpty() && !(up.getBlock() instanceof ContamBlock))
            l.setBlock(pos.above(), AIR, 2);
    }

    static void well(ServerLevel l, int cx, int cz, RandomSource r) {
        int y = B.surface(l, cx, cz);
        B b = new B(l, cx - 1, y, cz - 1, 0, r);
        for (int x = 0; x < 3; x++) for (int z = 0; z < 3; z++) {
            b.foundation(x, -2, z, Blocks.COBBLESTONE.defaultBlockState());
            boolean mid = x == 1 && z == 1;
            if (mid) { b.set(x, -1, z, Blocks.WATER); b.set(x, -2, z, Blocks.WATER); b.set(x, -3, z, Blocks.WATER); b.set(x, 0, z, AIR); }
            else { b.set(x, -1, z, Blocks.COBBLESTONE); b.set(x, 0, z, r.nextInt(3) == 0 ? Blocks.MOSSY_COBBLESTONE : Blocks.COBBLESTONE); }
        }
        b.set(0, 1, 1, Blocks.SPRUCE_FENCE); b.set(2, 1, 1, Blocks.SPRUCE_FENCE);
        b.set(0, 2, 1, Blocks.SPRUCE_LOG.defaultBlockState().setValue(RotatedPillarBlock.AXIS, Direction.Axis.X));
        b.set(1, 2, 1, Blocks.SPRUCE_LOG.defaultBlockState().setValue(RotatedPillarBlock.AXIS, Direction.Axis.X));
        b.set(2, 2, 1, Blocks.SPRUCE_LOG.defaultBlockState().setValue(RotatedPillarBlock.AXIS, Direction.Axis.X));
        b.set(1, 1, 1, Blocks.CHAIN);
    }

    static void dump(ServerLevel l, int x, int z, RandomSource r) {
        int y = B.surface(l, x, z);
        if (!l.getBlockState(new BlockPos(x, y - 1, z)).getFluidState().isEmpty()) return;
        B b = new B(l, x, y, z, r.nextInt(4), r);
        for (int i = 0; i < 7; i++) {
            int dx = r.nextInt(7) - 3, dz = r.nextInt(7) - 3;
            int yy = B.surface(l, b.pos(dx, 0, dz).getX(), b.pos(dx, 0, dz).getZ()) - y;
            if (Math.abs(yy) > 3) continue;
            BlockState junk = switch (r.nextInt(6)) {
                case 0 -> B.mod("stalkercubedr:barrel_1", Blocks.BARREL.defaultBlockState());
                case 1 -> B.mod("stalkercubedr:trashcontainer", Blocks.IRON_BLOCK.defaultBlockState());
                case 2 -> Blocks.EXPOSED_COPPER.defaultBlockState();
                case 3 -> Blocks.BARREL.defaultBlockState().setValue(BarrelBlock.FACING, Direction.EAST);
                case 4 -> B.mod("stalkercubedr:bucket", Blocks.CAULDRON.defaultBlockState());
                default -> Blocks.COARSE_DIRT.defaultBlockState();
            };
            b.set(dx, yy, dz, junk);
        }
        b.set(0, 0, 0, B.contamState(Contam.RAD, 2));
        b.set(2, 0, 1, B.contamState(Contam.RAD, 1));
        b.set(-3, B.surface(l, b.pos(-3, 0, -3).getX(), b.pos(-3, 0, -3).getZ()) - y, -3, B.mod("stalkercubedr:radsign", Blocks.OAK_SIGN.defaultBlockState()));
    }

    // ------------------------------------------------------------------ дома
    /** kind: 0 — хата, 1 — развалины, 2 — сарай. Точка (px,pz) — середина фасада, rot — куда смотрит фасад. */
    static boolean house(ServerLevel l, int px, int pz, int rot, RandomSource r, int kind, boolean cellar) {
        int W = kind == 2 ? 9 : 7, D = kind == 2 ? 11 : (r.nextBoolean() ? 9 : 7);
        int[] off = B.rotXZ(W / 2, 0, rot);
        int ox = px - off[0], oz = pz - off[1];
        // высота — медиана по углам и центру
        int[] hs = new int[5];
        int k = 0;
        for (int[] c : new int[][]{{0, 0}, {W - 1, 0}, {0, D - 1}, {W - 1, D - 1}, {W / 2, D / 2}}) {
            int[] q = B.rotXZ(c[0], c[1], rot);
            hs[k++] = B.surface(l, ox + q[0], oz + q[1]);
        }
        int[] sorted = hs.clone(); Arrays.sort(sorted);
        if (sorted[4] - sorted[0] > 7) return false;
        int gy = sorted[2];
        int[] q = B.rotXZ(W / 2, D / 2, rot);
        if (!l.getBlockState(new BlockPos(ox + q[0], B.surface(l, ox + q[0], oz + q[1]) - 1, oz + q[1])).getFluidState().isEmpty()) return false;
        B b = new B(l, ox, gy, oz, rot, r);
        // площадка
        for (int x = 0; x < W; x++) for (int z = 0; z < D; z++) {
            b.foundation(x, -2, z, r.nextInt(4) == 0 ? Blocks.MOSSY_COBBLESTONE.defaultBlockState() : Blocks.COBBLESTONE.defaultBlockState());
            b.air(x, 0, z, x, 9, z);
        }
        if (kind == 2) barn(b, W, D);
        else hut(b, W, D, kind == 1, cellar);
        yard(l, b, W, D, gy);
        return true;
    }

    static BlockState wall(RandomSource r) {
        int k = r.nextInt(100);
        return (k < 58 ? Blocks.CALCITE : k < 82 ? Blocks.WHITE_TERRACOTTA : k < 94 ? Blocks.DIORITE : Blocks.MOSSY_COBBLESTONE).defaultBlockState();
    }

    static void hut(B b, int W, int D, boolean ruin, boolean cellar) {
        RandomSource r = b.r;
        BlockState log = Blocks.STRIPPED_SPRUCE_LOG.defaultBlockState();
        Block roofB = r.nextBoolean() ? Blocks.SPRUCE_STAIRS : Blocks.DARK_OAK_STAIRS;
        Block roofSlab = roofB == Blocks.SPRUCE_STAIRS ? Blocks.SPRUCE_SLAB : Blocks.DARK_OAK_SLAB;
        // пол
        for (int x = 0; x < W; x++) for (int z = 0; z < D; z++)
            b.set(x, -1, z, r.nextInt(100) < (ruin ? 45 : 85) ? Blocks.SPRUCE_PLANKS.defaultBlockState() : Blocks.COARSE_DIRT.defaultBlockState());
        // стены
        for (int x = 0; x < W; x++) for (int z = 0; z < D; z++) {
            boolean edgeX = x == 0 || x == W - 1, edgeZ = z == 0 || z == D - 1;
            if (!edgeX && !edgeZ) continue;
            int top = ruin ? r.nextInt(4) : 3;
            for (int y = 0; y <= top; y++) {
                BlockState s;
                if (edgeX && edgeZ) s = log;
                else if (y == 3) s = Blocks.SPRUCE_PLANKS.defaultBlockState();
                else s = r.nextInt(100) < (ruin ? 20 : 6) ? AIR : wall(r);
                b.set(x, y, z, s);
            }
        }
        int mid = W / 2;
        // дверной проём
        b.set(mid, 0, 0, AIR); b.set(mid, 1, 0, AIR);
        if (!ruin && r.nextInt(3) > 0) {
            BlockState door = Blocks.SPRUCE_DOOR.defaultBlockState().setValue(DoorBlock.FACING, Direction.SOUTH).setValue(DoorBlock.OPEN, r.nextBoolean());
            b.set(mid, 0, 0, door.setValue(DoorBlock.HALF, net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER));
            b.set(mid, 1, 0, door.setValue(DoorBlock.HALF, net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER));
        }
        // окна
        int[][] win = {{1, 0}, {W - 2, 0}, {0, 2}, {0, D - 3}, {W - 1, 2}, {W - 1, D - 3}, {mid, D - 1}};
        for (int[] wv : win) if (b.get(wv[0], 1, wv[1]).isSolid() || ruin)
            b.set(wv[0], 1, wv[1], r.nextInt(100) < 35 ? Blocks.GLASS_PANE.defaultBlockState() : AIR);
        // крыша (конёк вдоль глубины)
        if (!ruin) {
            int half = (W + 1) / 2;
            for (int kk = 0; kk <= half; kk++) {
                int y = 3 + kk, xl = kk - 1, xr = W - kk;
                for (int z = -1; z <= D; z++) {
                    if (xl < xr) {
                        if (r.nextInt(100) >= 7) b.set(xl, y, z, B.stairs(roofB, Direction.EAST, false));
                        if (r.nextInt(100) >= 7) b.set(xr, y, z, B.stairs(roofB, Direction.WEST, false));
                    } else if (xl == xr && r.nextInt(100) >= 7) b.set(xl, y, z, B.slab(roofSlab, false));
                }
                if (kk >= 1) for (int x = kk; x <= W - 1 - kk; x++) {
                    b.set(x, y, 0, Blocks.SPRUCE_PLANKS.defaultBlockState());
                    b.set(x, y, D - 1, Blocks.SPRUCE_PLANKS.defaultBlockState());
                }
            }
            // печь и труба
            b.set(W - 2, 0, D - 2, B.facing(Blocks.FURNACE, Direction.NORTH));
            for (int y = 1; y <= 3 + half; y++) b.set(W - 2, y, D - 2, Blocks.BRICKS);
        } else {
            // обвалившиеся балки и мусор
            for (int i = 0; i < 3; i++) b.set(1 + r.nextInt(W - 2), 0, 1 + r.nextInt(D - 2), Blocks.SPRUCE_LOG.defaultBlockState().setValue(RotatedPillarBlock.AXIS, Direction.Axis.X));
            for (int i = 0; i < 4; i++) b.set(1 + r.nextInt(W - 2), 0, 1 + r.nextInt(D - 2), r.nextBoolean() ? Blocks.COBBLESTONE.defaultBlockState() : Blocks.MOSSY_COBBLESTONE_SLAB.defaultBlockState());
            for (int i = 0; i < 6; i++) b.set(1 + r.nextInt(W - 2), 0, 1 + r.nextInt(D - 2), r.nextBoolean() ? Blocks.GRASS.defaultBlockState() : Blocks.FERN.defaultBlockState());
            if (r.nextInt(5) < 2) b.chest(1, 0, D - 2, Direction.EAST, "village_house");
            return;
        }
        // обстановка
        if (r.nextBoolean()) {
            b.set(1, 0, D - 3, Blocks.RED_BED.defaultBlockState().setValue(BedBlock.FACING, Direction.SOUTH).setValue(BedBlock.PART, BedPart.FOOT));
            b.set(1, 0, D - 2, Blocks.RED_BED.defaultBlockState().setValue(BedBlock.FACING, Direction.SOUTH).setValue(BedBlock.PART, BedPart.HEAD));
        } else b.set(1, 0, D - 2, B.mod("stalkercubedr:matress", Blocks.BROWN_CARPET.defaultBlockState()));
        b.set(W - 2, 0, 2, B.slab(Blocks.SPRUCE_SLAB, true));
        BlockState onTable = switch (r.nextInt(5)) {
            case 0 -> B.mod("stalkercubedr:oldtv", Blocks.FLOWER_POT.defaultBlockState());
            case 1 -> B.mod("stalkercubedr:radioblock", Blocks.FLOWER_POT.defaultBlockState());
            case 2 -> B.mod("stalkercubedr:teapot", Blocks.FLOWER_POT.defaultBlockState());
            case 3 -> Blocks.CANDLE.defaultBlockState();
            default -> AIR;
        };
        b.set(W - 2, 1, 2, B.facing(onTable, Direction.WEST));
        b.set(W - 3, 0, 2, B.stairs(Blocks.SPRUCE_STAIRS, Direction.WEST, false));
        b.chest(1, 0, 1, Direction.EAST, "village_house");
        if (r.nextBoolean()) b.set(mid, 0, D - 2, B.mod("stalkercubedr:chair_1", Blocks.SPRUCE_STAIRS.defaultBlockState()));
        for (int i = 0; i < 3; i++) {
            int x = r.nextBoolean() ? 1 : W - 2, z = r.nextBoolean() ? 1 : D - 2;
            if (b.get(x, 2, z).isAir()) b.set(x, 2, z, Blocks.COBWEB);
        }
        // плющ снаружи
        for (int x = 0; x < W; x++) for (int y = 0; y < 3; y++) if (r.nextInt(9) == 0 && b.get(x, y, -1).isAir())
            b.set(x, y, -1, Blocks.VINE.defaultBlockState().setValue(VineBlock.SOUTH, true));
        if (cellar) cellar(b, W, D);
    }

    /** Погреб под хатой: лаз с лестницей, сундук, бочки и радиационный очаг. */
    static void cellar(B b, int W, int D) {
        int mid = W / 2;
        b.fill(mid - 2, -6, 1, mid + 2, -2, 5, Blocks.COBBLESTONE.defaultBlockState());
        b.air(mid - 1, -5, 2, mid + 1, -3, 4);
        b.set(mid, -1, 2, Blocks.SPRUCE_TRAPDOOR.defaultBlockState().setValue(TrapDoorBlock.HALF, Half.TOP).setValue(TrapDoorBlock.FACING, Direction.SOUTH));
        b.set(mid, -2, 2, AIR);
        for (int y = -5; y <= -2; y++) b.set(mid, y, 2, Blocks.LADDER.defaultBlockState().setValue(LadderBlock.FACING, Direction.SOUTH));
        b.chest(mid - 1, -5, 4, Direction.EAST, "village_cellar");
        b.barrel(mid + 1, -5, 4, null);
        b.barrel(mid + 1, -4, 4, null);
        b.set(mid + 1, -5, 3, B.mod("stalkercubedr:barrel_1", Blocks.BARREL.defaultBlockState()));
        b.contam(mid, -5, 4, Contam.RAD, 2);
        b.set(mid - 1, -3, 4, Blocks.COBWEB);
    }

    static void barn(B b, int W, int D) {
        RandomSource r = b.r;
        for (int x = 0; x < W; x++) for (int z = 0; z < D; z++) b.set(x, -1, z, r.nextInt(3) == 0 ? Blocks.COARSE_DIRT.defaultBlockState() : Blocks.DIRT.defaultBlockState());
        for (int x = 0; x < W; x++) for (int z = 0; z < D; z++) {
            boolean ex = x == 0 || x == W - 1, ez = z == 0 || z == D - 1;
            if (!ex && !ez) continue;
            for (int y = 0; y <= 3; y++) {
                BlockState s = ex && ez || z % 4 == 0 && ex || x % 4 == 0 && ez ? Blocks.SPRUCE_LOG.defaultBlockState()
                        : r.nextInt(100) < 14 ? AIR : (r.nextInt(5) == 0 ? Blocks.STRIPPED_SPRUCE_WOOD : Blocks.SPRUCE_PLANKS).defaultBlockState();
                b.set(x, y, z, s);
            }
        }
        b.air(W / 2 - 1, 0, 0, W / 2 + 1, 2, 0);
        int half = (W + 1) / 2;
        for (int kk = 0; kk <= half; kk++) {
            int y = 3 + kk, xl = kk - 1, xr = W - kk;
            for (int z = -1; z <= D; z++) {
                if (r.nextInt(100) < 12) continue;
                if (xl < xr) { b.set(xl, y, z, B.stairs(Blocks.DARK_OAK_STAIRS, Direction.EAST, false)); b.set(xr, y, z, B.stairs(Blocks.DARK_OAK_STAIRS, Direction.WEST, false)); }
                else if (xl == xr) b.set(xl, y, z, B.slab(Blocks.DARK_OAK_SLAB, false));
            }
            if (kk >= 1) for (int x = kk; x <= W - 1 - kk; x++) { b.set(x, y, 0, Blocks.SPRUCE_PLANKS.defaultBlockState()); b.set(x, y, D - 1, Blocks.SPRUCE_PLANKS.defaultBlockState()); }
        }
        b.air(W / 2 - 1, 0, 0, W / 2 + 1, 2, 0);
        for (int i = 0; i < 6; i++) {
            int x = 1 + r.nextInt(W - 2), z = 3 + r.nextInt(D - 4);
            b.set(x, 0, z, Blocks.HAY_BLOCK);
            if (r.nextBoolean()) b.set(x, 1, z, Blocks.HAY_BLOCK);
        }
        b.barrel(1, 0, D - 2, r.nextBoolean() ? "village_house" : null);
        b.set(W - 2, 0, D - 2, Blocks.CHIPPED_ANVIL);
        b.set(W - 2, 0, D - 3, Blocks.COMPOSTER);
        if (r.nextInt(3) == 0) b.chest(1, 0, D - 3, Direction.EAST, "village_house");
        b.set(W / 2, 0, D - 2, B.mod("stalkercubedr:bolts", Blocks.CHAIN.defaultBlockState()));
    }

    /** Покосившийся забор вокруг двора (по рельефу). */
    static void yard(ServerLevel l, B b, int W, int D, int gy) {
        RandomSource r = b.r;
        BlockState fence = (r.nextBoolean() ? Blocks.SPRUCE_FENCE : Blocks.OAK_FENCE).defaultBlockState();
        for (int x = -2; x <= W + 1; x++) for (int z = -2; z <= D + 2; z++) {
            boolean edge = x == -2 || x == W + 1 || z == D + 2;
            if (!edge || z < 1) continue;
            if (r.nextInt(100) < 35) continue;
            BlockPos p = b.pos(x, 0, z);
            int y = B.surface(l, p.getX(), p.getZ());
            if (Math.abs(y - gy) > 4) continue;
            BlockPos fp = new BlockPos(p.getX(), y, p.getZ());
            BlockState at = l.getBlockState(fp), below = l.getBlockState(fp.below());
            if ((at.isAir() || at.canBeReplaced()) && at.getFluidState().isEmpty() && B.ground(below)) l.setBlock(fp, fence, 2);
        }
    }
}
