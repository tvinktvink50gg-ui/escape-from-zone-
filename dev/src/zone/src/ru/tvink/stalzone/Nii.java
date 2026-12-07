package ru.tvink.stalzone;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import ru.tvink.stalarts.anomaly.Anomaly;

import java.util.Arrays;

/**
 * Заброшенный НИИ: огороженная бетонным забором территория с КПП, трёхэтажный корпус с лабораториями,
 * подвал с пси-установкой. Аномалии и заражение стоят по смыслу:
 * разлив химии — «Кисель» и биозаражение, трансформаторная — «Электра», контейнер с отходами — радиация,
 * подвал — пси-излучение, во дворе гравитационные аномалии.
 */
final class Nii {
    private Nii() {}

    static final int W = 48, D = 44;
    static final BlockState AIR = Blocks.AIR.defaultBlockState();

    static boolean build(ServerLevel l, int cx, int cz, RandomSource r, boolean check) {
        if (Fields.theme(l, cx, cz) == Fields.Theme.NONE) return false;
        int rot = r.nextInt(4);
        int[] c = B.rotXZ(W / 2, D / 2, rot);
        int ox = cx - c[0], oz = cz - c[1];
        int[] hs = new int[9];
        int k = 0;
        for (int x = 0; x <= W; x += W / 2) for (int z = 0; z <= D; z += D / 2) {
            int[] q = B.rotXZ(Math.min(x, W - 1), Math.min(z, D - 1), rot);
            hs[k++] = B.surface(l, ox + q[0], oz + q[1]);
        }
        Arrays.sort(hs);
        if (check && hs[8] - hs[0] > 16) return false;
        if (!l.getBlockState(new BlockPos(cx, B.surface(l, cx, cz) - 1, cz)).getFluidState().isEmpty()) return false;
        B b = new B(l, ox, hs[4], oz, rot, r);
        ground(b);
        fence(b);
        booth(b);
        basement(b);
        building(b);
        yard(b);
        return true;
    }

    // ------------------------------------------------------------------ территория
    static void ground(B b) {
        RandomSource r = b.r;
        for (int x = 0; x < W; x++) for (int z = 0; z < D; z++) {
            b.foundation(x, -2, z, (r.nextInt(3) == 0 ? Blocks.COBBLESTONE : Blocks.STONE).defaultBlockState());
            int k = r.nextInt(100);
            BlockState s = (k < 45 ? Blocks.GRAY_CONCRETE : k < 63 ? Blocks.ANDESITE : k < 78 ? Blocks.CRACKED_STONE_BRICKS : k < 88 ? Blocks.COARSE_DIRT : k < 95 ? Blocks.STONE : Blocks.MOSS_BLOCK).defaultBlockState();
            b.set(x, -1, z, s);
            b.air(x, 0, z, x, 22, z);
            if (r.nextInt(100) < 5) b.set(x, 0, z, Blocks.MOSS_CARPET);
        }
        // дорожка от ворот к корпусу
        for (int z = 1; z < 24; z++) for (int x = 22; x <= 25; x++) b.set(x, -1, z, (r.nextInt(4) == 0 ? Blocks.CRACKED_STONE_BRICKS : Blocks.STONE_BRICKS).defaultBlockState());
        for (int z = 4; z < 23; z += 6) for (int x : new int[]{20, 27}) {
            b.set(x, 0, z, Blocks.ANDESITE_WALL); b.set(x, 1, z, Blocks.ANDESITE_WALL); b.set(x, 2, z, Blocks.ANDESITE_WALL);
            b.set(x, 3, z, r.nextInt(3) == 0 ? Blocks.LANTERN.defaultBlockState() : B.slab(Blocks.SMOOTH_STONE_SLAB, false));
        }
    }

    static void fence(B b) {
        RandomSource r = b.r;
        BlockState wire = B.mod("zcraft_decorations:barbed_wire_1", Blocks.IRON_BARS.defaultBlockState());
        for (int x = 0; x < W; x++) for (int z = 0; z < D; z++) {
            if (!(x == 0 || x == W - 1 || z == 0 || z == D - 1)) continue;
            if (z == 0 && x >= 21 && x <= 26) continue;   // ворота
            int seg = (x + z) / 3;
            boolean broken = new java.util.Random(seg * 31L + b.oy).nextInt(100) < 10 && !(x % 4 == 0 && z % 4 == 0);
            boolean post = (x % 4 == 0 && (z == 0 || z == D - 1)) || (z % 4 == 0 && (x == 0 || x == W - 1));
            if (broken) { if (r.nextBoolean()) b.set(x, 0, z, Blocks.ANDESITE_SLAB); continue; }
            for (int y = 0; y <= 2; y++) b.set(x, y, z, (post ? Blocks.STONE_BRICKS : Blocks.LIGHT_GRAY_CONCRETE).defaultBlockState());
            if (post) b.set(x, 3, z, Blocks.STONE_BRICK_WALL);
            else if (r.nextInt(100) < 75) b.set(x, 3, z, wire);
        }
        for (int y = 0; y <= 3; y++) { b.set(20, y, 0, Blocks.STONE_BRICKS); b.set(27, y, 0, Blocks.STONE_BRICKS); }
        b.set(20, 4, 0, B.mod("stalkercubedr:sign_1", Blocks.STONE_BRICK_SLAB.defaultBlockState()));
        // упавшая створка ворот
        for (int x = 21; x <= 23; x++) b.set(x, 0, 2, Blocks.IRON_TRAPDOOR.defaultBlockState());
    }

    static void booth(B b) {
        RandomSource r = b.r;
        for (int x = 13; x <= 17; x++) for (int z = 2; z <= 6; z++) {
            boolean e = x == 13 || x == 17 || z == 2 || z == 6;
            for (int y = 0; y <= 2; y++) b.set(x, y, z, e ? Blocks.WHITE_CONCRETE.defaultBlockState() : AIR);
            b.set(x, 3, z, Blocks.SMOOTH_STONE_SLAB);
        }
        b.set(17, 0, 4, AIR); b.set(17, 1, 4, AIR);                         // дверь к воротам
        for (int x = 14; x <= 16; x++) b.set(x, 1, 2, r.nextBoolean() ? Blocks.GLASS_PANE.defaultBlockState() : AIR);
        b.set(17, 1, 3, r.nextBoolean() ? Blocks.GLASS_PANE.defaultBlockState() : AIR);
        b.chest(14, 0, 5, Direction.EAST, "nii_guard");
        b.set(15, 0, 3, B.mod("stalkercubedr:chair_1", Blocks.SPRUCE_STAIRS.defaultBlockState()));
        b.set(16, 0, 5, B.slab(Blocks.SPRUCE_SLAB, true));
        b.set(16, 1, 5, B.mod("stalkercubedr:radioblock", Blocks.LEVER.defaultBlockState()));
    }

    // ------------------------------------------------------------------ корпус
    static final int X1 = 6, X2 = 41, Z1 = 24, Z2 = 39, TOP = 14;

    static void building(B b) {
        RandomSource r = b.r;
        // коробка
        for (int x = X1; x <= X2; x++) for (int z = Z1; z <= Z2; z++) {
            boolean e = x == X1 || x == X2 || z == Z1 || z == Z2;
            for (int y = 0; y <= TOP + 1; y++) {
                BlockState s;
                if (y == TOP + 1) s = e ? Blocks.LIGHT_GRAY_CONCRETE.defaultBlockState() : AIR;
                else if (y == 4 || y == 9 || y == TOP) s = e ? Blocks.SMOOTH_STONE.defaultBlockState() : Blocks.POLISHED_ANDESITE.defaultBlockState();
                else s = e ? Blocks.LIGHT_GRAY_CONCRETE.defaultBlockState() : AIR;
                b.set(x, y, z, s);
            }
            b.set(x, -1, z, Blocks.POLISHED_ANDESITE);
        }
        // окна
        for (int fl = 0; fl < 3; fl++) {
            int y0 = fl * 5 + 1;
            for (int x = X1 + 1; x < X2; x++) if ((x - X1) % 3 != 0) for (int z : new int[]{Z1, Z2}) for (int y = y0; y <= y0 + 1; y++) window(b, x, y, z);
            for (int z = Z1 + 1; z < Z2; z++) if ((z - Z1) % 3 != 0) for (int x : new int[]{X1, X2}) for (int y = y0; y <= y0 + 1; y++) window(b, x, y, z);
        }
        // коридор и комнаты
        for (int fl = 0; fl < 3; fl++) {
            int y0 = fl * 5;
            for (int x = X1 + 1; x < X2; x++) for (int y = y0; y <= y0 + 3; y++) {
                b.set(x, y, 30, Blocks.WHITE_CONCRETE); b.set(x, y, 33, Blocks.WHITE_CONCRETE);
            }
            for (int xp = X1 + 6; xp < X2; xp += 6) for (int y = y0; y <= y0 + 3; y++) {
                for (int z = Z1 + 1; z < 30; z++) if (!(fl == 0 && xp == 24)) b.set(xp, y, z, Blocks.WHITE_CONCRETE);
                for (int z = 34; z < Z2; z++) b.set(xp, y, z, Blocks.WHITE_CONCRETE);
            }
            // двери из коридора
            for (int xs = X1 + 1; xs < X2; xs += 6) {
                int dx = xs + 2;
                for (int y = y0; y <= y0 + 1; y++) { b.set(dx, y, 30, AIR); b.set(dx, y, 33, AIR); }
            }
            if (fl == 0) for (int y = 0; y <= 2; y++) for (int x = 22; x <= 25; x++) b.set(x, y, 30, AIR);
            // обстановка
            for (int xs = X1 + 1; xs < X2; xs += 6) {
                int xe = Math.min(xs + 4, X2 - 1);
                if (!(fl == 0 && xs >= 19 && xs <= 25)) room(b, xs, xe, Z1 + 1, 29, y0, Direction.SOUTH);
                if (!(xs == 37)) room(b, xs, xe, 34, Z2 - 1, y0, Direction.NORTH);
            }
            // мусор в коридоре
            for (int i = 0; i < 5; i++) {
                int x = X1 + 1 + r.nextInt(X2 - X1 - 1), z = 31 + r.nextInt(2);
                b.set(x, y0, z, r.nextInt(3) == 0 ? Blocks.COBWEB.defaultBlockState() : B.slab(Blocks.ANDESITE_SLAB, false));
            }
        }
        // вход
        for (int x = 22; x <= 25; x++) for (int y = 0; y <= 2; y++) b.set(x, y, Z1, AIR);
        for (int x = 21; x <= 26; x++) for (int z = 21; z <= 23; z++) b.set(x, 3, z, B.slab(Blocks.SMOOTH_STONE_SLAB, true));
        for (int y = 0; y <= 2; y++) { b.set(21, y, 21, Blocks.STONE_BRICK_WALL); b.set(26, y, 21, Blocks.STONE_BRICK_WALL); }
        b.set(23, 5, Z1 - 1, B.mod("stalkercubedr:plakat", Blocks.AIR.defaultBlockState()));
        // лестничная клетка: лестница через все этажи, на крышу и в подвал
        for (int y = -6; y <= TOP; y++) b.set(39, y, 38, Blocks.LADDER.defaultBlockState().setValue(LadderBlock.FACING, Direction.NORTH));
        b.set(39, TOP + 1, 38, AIR);
        // разрушения: провалы крыши и угол
        for (int h = 0; h < 2; h++) {
            int hx = X1 + 4 + r.nextInt(X2 - X1 - 8), hz = Z1 + 3 + r.nextInt(Z2 - Z1 - 6), rad = 2 + r.nextInt(2);
            for (int x = hx - rad; x <= hx + rad; x++) for (int z = hz - rad; z <= hz + rad; z++) {
                if ((x - hx) * (x - hx) + (z - hz) * (z - hz) > rad * rad + 1) continue;
                b.set(x, TOP, z, AIR);
                if (r.nextBoolean() && x > X1 && x < X2 && z > Z1 && z < Z2) b.set(x, 10, z, r.nextBoolean() ? Blocks.COBBLESTONE.defaultBlockState() : B.slab(Blocks.SMOOTH_STONE_SLAB, false));
            }
        }
        int cxr = r.nextBoolean() ? X1 : X2, czr = r.nextBoolean() ? Z1 : Z2;
        for (int x = X1; x <= X2; x++) for (int z = Z1; z <= Z2; z++) for (int y = 8; y <= TOP + 1; y++) {
            int d = Math.abs(x - cxr) + Math.abs(z - czr);
            if (d + (TOP + 1 - y) < 7) b.set(x, y, z, AIR);
        }
        // плющ и мох
        for (int x = X1; x <= X2; x++) for (int y = 0; y <= TOP; y++) {
            if (r.nextInt(14) == 0 && b.get(x, y, Z1 - 1).isAir()) b.set(x, y, Z1 - 1, Blocks.VINE.defaultBlockState().setValue(VineBlock.SOUTH, true));
            if (r.nextInt(14) == 0 && b.get(x, y, Z2 + 1).isAir()) b.set(x, y, Z2 + 1, Blocks.VINE.defaultBlockState().setValue(VineBlock.NORTH, true));
        }
        for (int x = X1 + 1; x < X2; x++) for (int z = Z1 + 1; z < Z2; z++) if (r.nextInt(8) == 0 && b.get(x, TOP, z).isSolid()) b.set(x, TOP + 1, z, Blocks.MOSS_CARPET);
    }

    static void window(B b, int x, int y, int z) {
        b.set(x, y, z, b.r.nextInt(100) < 45 ? Blocks.GLASS_PANE.defaultBlockState() : AIR);
    }

    /** Комната: лаборатория, кабинет, склад или разгромленная. door — сторона коридора. */
    static void room(B b, int x1, int x2, int z1, int z2, int y, Direction door) {
        RandomSource r = b.r;
        int k = r.nextInt(100);
        int back = door == Direction.SOUTH ? z1 : z2;          // стена напротив двери
        Direction toDoor = door;
        if (k < 40) {           // лаборатория
            for (int x = x1; x <= x2; x++) {
                b.set(x, y, back, B.slab(Blocks.QUARTZ_SLAB, true));
                BlockState on = switch (r.nextInt(7)) {
                    case 0 -> B.mod("stalkercubedr:labcontainer", Blocks.BREWING_STAND.defaultBlockState());
                    case 1 -> B.mod("stalkercubedr:labdetector", Blocks.DAYLIGHT_DETECTOR.defaultBlockState());
                    case 2 -> B.mod("stalkercubedr:computer", Blocks.OBSERVER.defaultBlockState());
                    case 3 -> Blocks.BREWING_STAND.defaultBlockState();
                    case 4 -> B.mod("stalkercubedr:scalesdevice", Blocks.AIR.defaultBlockState());
                    default -> AIR;
                };
                b.set(x, y + 1, back, B.facing(on, toDoor));
            }
            b.set(x1, y, (z1 + z2) / 2, Blocks.CAULDRON);
            if (r.nextBoolean()) b.chest(x2, y, (z1 + z2) / 2, Direction.WEST, "nii_lab");
            if (r.nextInt(4) == 0) for (int z = z1; z <= z2; z++) b.set(x2, y + 1, z, Blocks.IRON_BARS);
        } else if (k < 70) {    // кабинет
            int mz = (z1 + z2) / 2;
            b.set(x1 + 1, y, mz, B.slab(Blocks.SPRUCE_SLAB, true));
            b.set(x1 + 2, y, mz, B.slab(Blocks.SPRUCE_SLAB, true));
            b.set(x1 + 1, y + 1, mz, B.facing(B.mod("stalkercubedr:computer", Blocks.LECTERN.defaultBlockState()), toDoor));
            b.set(x1 + 1, y, mz + (door == Direction.SOUTH ? -1 : 1), B.mod("stalkercubedr:chair_2", Blocks.SPRUCE_STAIRS.defaultBlockState()));
            for (int x = x1; x <= x2; x++) if (r.nextInt(3) > 0) b.set(x, y, back, r.nextBoolean() ? Blocks.BOOKSHELF.defaultBlockState() : B.facing(B.mod("zcraft_decorations:filedrawer_1", Blocks.BARREL.defaultBlockState()), toDoor));
            if (r.nextInt(5) < 2) b.chest(x2, y, mz, Direction.WEST, "nii_office");
        } else if (k < 88) {    // склад
            for (int x = x1; x <= x2; x++) for (int z = z1; z <= z2; z++) if (r.nextInt(3) == 0 && z != (door == Direction.SOUTH ? z2 : z1)) {
                b.barrel(x, y, z, r.nextInt(5) == 0 ? "nii_office" : null);
                if (r.nextInt(3) == 0) b.set(x, y + 1, z, B.mod("zcraft_decorations:cardbox_1", Blocks.BARREL.defaultBlockState()));
            }
        } else {                // разгром
            for (int i = 0; i < 6; i++) {
                int x = x1 + r.nextInt(x2 - x1 + 1), z = z1 + r.nextInt(z2 - z1 + 1);
                b.set(x, y, z, r.nextBoolean() ? Blocks.COBBLESTONE.defaultBlockState() : B.mod("zcraft_decorations:broken_chair_1", Blocks.COBWEB.defaultBlockState()));
            }
        }
        if (r.nextInt(3) == 0) b.set(x1, y + 3, r.nextBoolean() ? z1 : z2, Blocks.COBWEB);
    }

    // ------------------------------------------------------------------ подвал
    static void basement(B b) {
        RandomSource r = b.r;
        for (int x = 7; x <= 40; x++) for (int z = 25; z <= 39; z++) for (int y = -7; y <= -2; y++) {
            boolean shell = x == 7 || x == 40 || z == 25 || z == 39 || y == -7;
            b.set(x, y, z, shell ? (r.nextInt(5) == 0 ? Blocks.CRACKED_STONE_BRICKS : Blocks.STONE_BRICKS).defaultBlockState() : AIR);
        }
        b.set(39, -1, 38, AIR);
        // пси-установка
        for (int x = 22; x <= 26; x++) for (int z = 30; z <= 34; z++) if (r.nextInt(3) > 0) b.set(x, -7, z, Blocks.SCULK);
        b.fill(23, -6, 31, 25, -6, 33, Blocks.IRON_BLOCK.defaultBlockState());
        b.set(24, -5, 32, Blocks.BEACON);
        b.set(23, -5, 31, Blocks.LIGHTNING_ROD); b.set(25, -5, 33, Blocks.LIGHTNING_ROD);
        b.set(23, -5, 33, Blocks.LIGHTNING_ROD); b.set(25, -5, 31, Blocks.LIGHTNING_ROD);
        b.contam(24, -4, 32, Contam.PSY, 3);
        b.contam(14, -6, 28, Contam.PSY, 2);
        b.contam(33, -6, 36, Contam.PSY, 2);
        // клетки и ящики
        for (int z = 26; z <= 38; z++) if (z % 4 != 0) for (int y = -6; y <= -4; y++) b.set(11, y, z, Blocks.IRON_BARS);
        b.chest(8, -6, 27, Direction.EAST, "nii_basement");
        b.chest(38, -6, 26, Direction.WEST, "nii_basement");
        for (int i = 0; i < 8; i++) b.set(8 + r.nextInt(31), -3, 26 + r.nextInt(12), Blocks.COBWEB);
        for (int i = 0; i < 5; i++) b.barrel(30 + r.nextInt(8), -6, 37 - r.nextInt(2), null);
    }

    // ------------------------------------------------------------------ двор
    static void yard(B b) {
        RandomSource r = b.r;
        // разлив химии
        for (int i = 0; i < 18; i++) {
            int x = 3 + r.nextInt(9), z = 4 + r.nextInt(9);
            b.set(x, -1, z, (r.nextBoolean() ? Blocks.LIME_TERRACOTTA : Blocks.GREEN_CONCRETE).defaultBlockState());
        }
        for (int i = 0; i < 7; i++) {
            int x = 2 + r.nextInt(11), z = 3 + r.nextInt(10);
            if (x >= 6 && x <= 8 && z >= 7 && z <= 9) continue;
            b.set(x, 0, z, r.nextBoolean() ? B.mod("stalkercubedr:barrel_1", Blocks.BARREL.defaultBlockState())
                    : Blocks.BARREL.defaultBlockState().setValue(BarrelBlock.FACING, Direction.from2DDataValue(r.nextInt(4))));
        }
        b.anomaly(7, 0, 8, Anomaly.KISSEL);
        b.contam(5, 0, 10, Contam.BIO, 2);
        b.contam(10, 0, 6, Contam.BIO, 1);
        b.set(2, 0, 2, B.mod("stalkercubedr:signgas", Blocks.AIR.defaultBlockState()));
        // трансформаторная
        for (int x = 35; x <= 45; x++) for (int z = 3; z <= 11; z++) {
            boolean e = x == 35 || x == 45 || z == 3 || z == 11;
            if (e && !(z == 11 && x >= 39 && x <= 40)) { b.set(x, 0, z, Blocks.IRON_BARS); b.set(x, 1, z, Blocks.IRON_BARS); }
        }
        for (int[] t : new int[][]{{37, 5}, {41, 5}}) {
            b.fill(t[0], 0, t[1], t[0] + 1, 1, t[1] + 1, Blocks.IRON_BLOCK.defaultBlockState());
            b.set(t[0], 2, t[1], Blocks.LIGHTNING_ROD); b.set(t[0] + 1, 2, t[1] + 1, Blocks.LIGHTNING_ROD);
        }
        b.set(36, 0, 9, B.facing(B.mod("zcraft_decorations:electric_box_1", Blocks.OBSERVER.defaultBlockState()), Direction.SOUTH));
        b.set(44, 2, 3, B.mod("stalkercubedr:voltagesign", Blocks.AIR.defaultBlockState()));
        b.anomaly(39, 0, 9, Anomaly.ELECTRA);
        if (r.nextBoolean()) b.anomaly(43, 0, 9, Anomaly.ELECTRA);
        // контейнер с отходами
        for (int x = 28; x <= 33; x++) for (int z = 13; z <= 17; z++) for (int y = 0; y <= 2; y++) {
            boolean e = x == 28 || x == 33 || z == 17 || y == 2;
            if (z == 13 && y < 2 && x > 28 && x < 33) { b.set(x, y, z, AIR); continue; }
            b.set(x, y, z, e || z == 13 ? (r.nextInt(3) == 0 ? Blocks.WEATHERED_CUT_COPPER : Blocks.EXPOSED_CUT_COPPER).defaultBlockState() : AIR);
        }
        b.barrel(29, 0, 16, null); b.barrel(32, 0, 16, null); b.set(30, 0, 16, B.mod("stalkercubedr:barrel_1", Blocks.BARREL.defaultBlockState()));
        b.contam(31, 0, 15, Contam.RAD, 3);
        b.contam(26, 0, 12, Contam.RAD, 1);
        b.contam(35, 0, 18, Contam.RAD, 1);
        b.set(28, 1, 12, B.mod("stalkercubedr:radsign", Blocks.AIR.defaultBlockState()));
        // гравитационные аномалии во дворе
        b.anomaly(14, 0, 17, r.nextBoolean() ? Anomaly.VORONKA : Anomaly.KARUSEL);
        if (r.nextBoolean()) b.anomaly(38, 0, 20, Anomaly.KARUSEL);
        // ржавые остатки техники
        b.fill(4, 0, 17, 7, 1, 19, Blocks.EXPOSED_COPPER.defaultBlockState());
        b.set(4, 2, 18, Blocks.WEATHERED_CUT_COPPER_SLAB); b.set(5, 2, 18, Blocks.WEATHERED_CUT_COPPER_SLAB);
        b.air(5, 1, 17, 6, 1, 17);
    }
}
