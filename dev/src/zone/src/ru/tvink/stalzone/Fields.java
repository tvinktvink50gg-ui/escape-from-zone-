package ru.tvink.stalzone;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BiomeTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.common.Tags;
import ru.tvink.stalarts.anomaly.Anomaly;

import java.util.ArrayList;
import java.util.Deque;
import java.util.List;

/**
 * Аномальные поля по биомам:
 * жара/пустыни — «Жарка» и термозаражение; болота и реки — «Кисель», «Пар», биозаражение;
 * горы и снег — «Электра», «Трамплин»; леса — «Мясорубка», «Карусель», в мрачных лесах пси-фон;
 * равнины — гравитационные «Воронка» и «Карусель», иногда «Электра», радиационный фон.
 * Плюс скрытые радиационные пятна, которые находишь только по счётчику Гейгера.
 */
public final class Fields {
    private Fields() {}

    public enum Theme { HOT, WET, COLD, FOREST, DARK, PLAINS, NONE }

    static void plan(ServerLevel l, ChunkPos cp, Deque<Runnable> jobs) {
        RandomSource r = RandomSource.create(l.getSeed() ^ cp.toLong() * 0x9E3779B97F4A7C15L ^ 0x51A1L);
        boolean field = r.nextDouble() < ZoneConfig.fieldChance;
        boolean hot = r.nextDouble() < ZoneConfig.hotspotChance;
        long seed = r.nextLong();
        if (field) jobs.add(() -> { if (l.hasChunk(cp.x, cp.z)) field(l, cp.getMinBlockX() + 3 + (int) (seed & 7) + 2, cp.getMinBlockZ() + 3 + (int) ((seed >> 3) & 7) + 2, RandomSource.create(seed)); });
        if (hot) jobs.add(() -> { if (l.hasChunk(cp.x, cp.z)) hotspot(l, cp.getMinBlockX() + 4 + (int) ((seed >> 6) & 7), cp.getMinBlockZ() + 4 + (int) ((seed >> 9) & 7), RandomSource.create(seed ^ 77)); });
    }

    public static Theme theme(ServerLevel l, int x, int z) {
        Holder<Biome> b = l.getBiome(new BlockPos(x, B.surface(l, x, z), z));
        if (b.is(BiomeTags.IS_OCEAN) || b.is(BiomeTags.IS_DEEP_OCEAN)) return Theme.NONE;
        if (b.is(Tags.Biomes.IS_SWAMP) || b.is(BiomeTags.IS_RIVER) || b.is(BiomeTags.IS_BEACH) || b.is(Tags.Biomes.IS_WET_OVERWORLD)) return Theme.WET;
        if (b.is(Tags.Biomes.IS_DESERT) || b.is(BiomeTags.IS_BADLANDS) || b.is(BiomeTags.IS_SAVANNA) || b.is(Tags.Biomes.IS_HOT_OVERWORLD) && b.is(Tags.Biomes.IS_DRY_OVERWORLD)) return Theme.HOT;
        if (b.is(Tags.Biomes.IS_SNOWY) || b.is(BiomeTags.IS_MOUNTAIN) || b.is(Tags.Biomes.IS_PEAK) || b.is(Tags.Biomes.IS_SLOPE) || b.is(BiomeTags.IS_HILL)) return Theme.COLD;
        if (b.is(Tags.Biomes.IS_SPOOKY) || b.is(Tags.Biomes.IS_DEAD)) return Theme.DARK;
        if (b.is(BiomeTags.IS_FOREST) || b.is(BiomeTags.IS_TAIGA) || b.is(BiomeTags.IS_JUNGLE) || b.is(Tags.Biomes.IS_DENSE_OVERWORLD)) return Theme.FOREST;
        return Theme.PLAINS;
    }

    /** Аномальное поле в точке. Возвращает число поставленных аномалий. */
    public static int field(ServerLevel l, int cx, int cz, RandomSource r) {
        Theme t = theme(l, cx, cz);
        Anomaly a1, a2; Contam c = null; int cl = 1;
        switch (t) {
            case HOT -> { a1 = Anomaly.ZHARKA; a2 = Anomaly.TRAMPOLINE; c = Contam.THERMO; cl = 2; }
            case WET -> { a1 = r.nextBoolean() ? Anomaly.KISSEL : Anomaly.STEAM; a2 = a1 == Anomaly.KISSEL ? Anomaly.STEAM : Anomaly.KISSEL; c = a1 == Anomaly.KISSEL ? Contam.BIO : Contam.THERMO; cl = 2; }
            case COLD -> { a1 = Anomaly.ELECTRA; a2 = Anomaly.TRAMPOLINE; if (r.nextInt(3) == 0) { c = Contam.RAD; cl = 1; } }
            case DARK -> { a1 = Anomaly.MYASORUBKA; a2 = Anomaly.KARUSEL; c = Contam.PSY; cl = 2; }
            case FOREST -> { a1 = Anomaly.KARUSEL; a2 = Anomaly.MYASORUBKA; if (r.nextInt(3) == 0) { c = Contam.PSY; cl = 1; } }
            case PLAINS -> { a1 = r.nextBoolean() ? Anomaly.VORONKA : Anomaly.KARUSEL; a2 = r.nextInt(4) == 0 ? Anomaly.ELECTRA : (a1 == Anomaly.VORONKA ? Anomaly.KARUSEL : Anomaly.VORONKA); if (r.nextBoolean()) { c = Contam.RAD; cl = 1; } }
            default -> { return 0; }
        }
        int count = 3 + r.nextInt(4);
        List<int[]> placed = new ArrayList<>();
        int myaso = 0;
        for (int tries = 0; tries < count * 8 && placed.size() < count; tries++) {
            double ang = r.nextDouble() * Math.PI * 2, d = 2 + r.nextDouble() * 9;
            int x = cx + (int) Math.round(Math.cos(ang) * d), z = cz + (int) Math.round(Math.sin(ang) * d);
            boolean close = false;
            for (int[] p : placed) if ((p[0] - x) * (p[0] - x) + (p[1] - z) * (p[1] - z) < 10) { close = true; break; }
            if (close) continue;
            Anomaly a = r.nextInt(10) < 7 ? a1 : a2;
            if (a == Anomaly.MYASORUBKA && myaso++ >= 1) a = Anomaly.KARUSEL;   // «Мясорубка» — редкость, одна на поле
            if (B.onSurface(l, x, z, B.anomalyState(a))) {
                placed.add(new int[]{x, z});
                scorch(l, x, z, a, r);
            }
        }
        if (c != null && !placed.isEmpty()) {
            B.onSurface(l, cx, cz, B.contamState(c, cl));
            if (r.nextBoolean()) B.onSurface(l, cx + r.nextInt(7) - 3, cz + r.nextInt(7) - 3, B.contamState(c, 1));
        }
        return placed.size();
    }

    /** Следы вокруг аномалии: выжженная земля у «Жарки», голая земля у гравитационных, грязь у «Киселя». */
    static void scorch(ServerLevel l, int x, int z, Anomaly a, RandomSource r) {
        BlockState top;
        switch (a) {
            case ZHARKA -> top = r.nextBoolean() ? Blocks.COARSE_DIRT.defaultBlockState() : Blocks.BLACKSTONE.defaultBlockState();
            case KISSEL -> top = Blocks.MUD.defaultBlockState();
            case VORONKA, KARUSEL, MYASORUBKA -> top = Blocks.COARSE_DIRT.defaultBlockState();
            default -> { return; }
        }
        for (int i = 0; i < 6; i++) {
            int dx = x + r.nextInt(5) - 2, dz = z + r.nextInt(5) - 2;
            int y = B.surface(l, dx, dz) - 1;
            BlockPos p = new BlockPos(dx, y, dz);
            BlockState s = l.getBlockState(p);
            if (s.is(Blocks.GRASS_BLOCK) || s.is(Blocks.DIRT) || s.is(Blocks.PODZOL) || s.is(Blocks.SAND) && a == Anomaly.ZHARKA) {
                l.setBlock(p, top, 2);
                BlockState up = l.getBlockState(p.above());
                if (up.canBeReplaced() && up.getFluidState().isEmpty() && !(up.getBlock() instanceof ContamBlock) && !up.isAir())
                    l.setBlock(p.above(), a == Anomaly.ZHARKA && r.nextBoolean() ? Blocks.DEAD_BUSH.defaultBlockState() : Blocks.AIR.defaultBlockState(), 2);
            }
        }
    }

    /** Скрытое радиационное пятно: 1–3 невидимых очага. */
    public static void hotspot(ServerLevel l, int cx, int cz, RandomSource r) {
        if (theme(l, cx, cz) == Theme.NONE) return;
        int n = 1 + r.nextInt(3);
        for (int i = 0; i < n; i++) {
            int lvl = r.nextInt(20) == 0 ? 3 : r.nextInt(5) < 2 ? 2 : 1;
            B.onSurface(l, cx + r.nextInt(7) - 3, cz + r.nextInt(7) - 3, B.contamState(Contam.RAD, lvl));
        }
    }
}
