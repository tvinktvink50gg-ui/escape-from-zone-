package ru.tvink.stalzone;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.RandomizableContainerBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraftforge.registries.ForgeRegistries;
import ru.tvink.stalarts.StalArts;
import ru.tvink.stalarts.anomaly.Anomaly;

import java.util.HashMap;
import java.util.Map;

/** Постройка в локальных координатах с поворотом (север локально = −z). */
final class B {
    final ServerLevel l;
    final int ox, oy, oz, rot;
    final Rotation rotation;
    final RandomSource r;

    B(ServerLevel l, int ox, int oy, int oz, int rot, RandomSource r) {
        this.l = l; this.ox = ox; this.oy = oy; this.oz = oz; this.rot = rot & 3; this.r = r;
        this.rotation = new Rotation[]{Rotation.NONE, Rotation.CLOCKWISE_90, Rotation.CLOCKWISE_180, Rotation.COUNTERCLOCKWISE_90}[this.rot];
    }

    static int[] rotXZ(int x, int z, int rot) {
        return switch (rot & 3) { case 1 -> new int[]{-z, x}; case 2 -> new int[]{-x, -z}; case 3 -> new int[]{z, -x}; default -> new int[]{x, z}; };
    }

    BlockPos pos(int x, int y, int z) { int[] w = rotXZ(x, z, rot); return new BlockPos(ox + w[0], oy + y, oz + w[1]); }

    void set(int x, int y, int z, BlockState s) { l.setBlock(pos(x, y, z), s.rotate(rotation), 2); }

    void set(int x, int y, int z, Block b) { set(x, y, z, b.defaultBlockState()); }

    BlockState get(int x, int y, int z) { return l.getBlockState(pos(x, y, z)); }

    void fill(int x1, int y1, int z1, int x2, int y2, int z2, BlockState s) {
        for (int x = Math.min(x1, x2); x <= Math.max(x1, x2); x++)
            for (int y = Math.min(y1, y2); y <= Math.max(y1, y2); y++)
                for (int z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) set(x, y, z, s);
    }

    void air(int x1, int y1, int z1, int x2, int y2, int z2) { fill(x1, y1, z1, x2, y2, z2, Blocks.AIR.defaultBlockState()); }

    /** Опора от y вниз до твёрдой земли. */
    void foundation(int x, int y, int z, BlockState s) {
        for (int d = 0; d < 40; d++) {
            BlockPos p = pos(x, y - d, z);
            if (p.getY() <= l.getMinBuildHeight()) return;
            if (ground(l.getBlockState(p))) return;
            l.setBlock(p, s, 2);
        }
    }

    void chest(int x, int y, int z, Direction localFacing, String loot) {
        set(x, y, z, Blocks.CHEST.defaultBlockState().setValue(ChestBlock.FACING, localFacing));
        BlockPos p = pos(x, y, z);
        RandomizableContainerBlockEntity.setLootTable(l, r, p, new ResourceLocation(StalZone.MODID, "chests/" + loot));
    }

    void barrel(int x, int y, int z, String loot) {
        set(x, y, z, Blocks.BARREL.defaultBlockState().setValue(BarrelBlock.FACING, Direction.UP));
        if (loot != null) RandomizableContainerBlockEntity.setLootTable(l, r, pos(x, y, z), new ResourceLocation(StalZone.MODID, "chests/" + loot));
    }

    void contam(int x, int y, int z, Contam c, int level) { set(x, y, z, contamState(c, level)); }

    void anomaly(int x, int y, int z, Anomaly a) { set(x, y, z, anomalyState(a)); }

    boolean chance(double p) { return r.nextDouble() < p; }

    // ---------------------------------------------------------------- общие утилиты
    static BlockState contamState(Contam c, int level) {
        return StalZone.CONTAM.get(c).get().defaultBlockState().setValue(ContamBlock.LEVEL, Math.max(1, Math.min(3, level)));
    }

    static BlockState anomalyState(Anomaly a) { return StalArts.ANOMALIES.get(a).get().defaultBlockState(); }

    private static final Map<String, BlockState> MOD = new HashMap<>();

    /** Блок из другого мода (декор «Сталкер», Zcraft); если мода нет — запасной. */
    static BlockState mod(String id, BlockState fallback) {
        BlockState s = MOD.computeIfAbsent(id, k -> {
            Block b = ForgeRegistries.BLOCKS.getValue(new ResourceLocation(k));
            return b == null || b == Blocks.AIR ? null : b.defaultBlockState();
        });
        return s != null ? s : fallback;
    }

    static boolean ground(BlockState s) {
        if (s.isAir() || s.canBeReplaced() || !s.getFluidState().isEmpty()) return false;
        if (s.is(BlockTags.LEAVES) || s.is(BlockTags.LOGS) || s.getBlock() instanceof ContamBlock) return false;
        return s.isSolid();
    }

    static int surface(ServerLevel l, int x, int z) { return l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z); }

    /** Ставит блок на поверхность (на твёрдую землю, не в воду). */
    static boolean onSurface(ServerLevel l, int x, int z, BlockState s) {
        int y = surface(l, x, z);
        BlockPos p = new BlockPos(x, y, z);
        BlockState below = l.getBlockState(p.below()), at = l.getBlockState(p);
        if (!ground(below) || !below.getFluidState().isEmpty()) return false;
        if (!(at.isAir() || at.canBeReplaced()) || !at.getFluidState().isEmpty()) return false;
        l.setBlock(p, s, 3);
        return true;
    }

    static BlockState stairs(Block b, Direction f, boolean top) {
        return b.defaultBlockState().setValue(StairBlock.FACING, f)
                .setValue(StairBlock.HALF, top ? net.minecraft.world.level.block.state.properties.Half.TOP : net.minecraft.world.level.block.state.properties.Half.BOTTOM);
    }

    static BlockState slab(Block b, boolean top) {
        return b.defaultBlockState().setValue(SlabBlock.TYPE, top ? net.minecraft.world.level.block.state.properties.SlabType.TOP : net.minecraft.world.level.block.state.properties.SlabType.BOTTOM);
    }

    static BlockState facing(Block b, Direction d) {
        BlockState s = b.defaultBlockState();
        if (s.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) return s.setValue(BlockStateProperties.HORIZONTAL_FACING, d);
        if (s.hasProperty(BlockStateProperties.FACING)) return s.setValue(BlockStateProperties.FACING, d);
        return s;
    }

    static BlockState facing(BlockState s, Direction d) {
        if (s.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) return s.setValue(BlockStateProperties.HORIZONTAL_FACING, d);
        if (s.hasProperty(BlockStateProperties.FACING) && d.getAxis().isHorizontal()) return s.setValue(BlockStateProperties.FACING, d);
        return s;
    }
}
