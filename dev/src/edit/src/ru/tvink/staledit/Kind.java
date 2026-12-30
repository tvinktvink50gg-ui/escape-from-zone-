package ru.tvink.staledit;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.common.Tags;

/** Что за блок: земля, трава и воздух, ствол, забор или постройка. По этому отличаем дом от того, на чём он стоит */
public final class Kind {
    static final byte BUILT = 0, GROUND = 1, SOFT = 2, LOG = 3, LINK = 4;
    private static final Map<Block, Byte> K = new ConcurrentHashMap<>();
    static byte of(BlockState s) { return K.computeIfAbsent(s.getBlock(), b -> make(b, b.defaultBlockState())); }
    private static byte make(Block b, BlockState s) {
        ResourceLocation id = BuiltInRegistries.BLOCK.getKey(b); String n = id.getNamespace(), p = id.getPath();
        if (s.isAir() || b instanceof LiquidBlock || n.equals("stalflora") || s.is(BlockTags.LEAVES) || b instanceof BushBlock || b instanceof VineBlock || b instanceof SnowLayerBlock || s.is(BlockTags.REPLACEABLE)) return SOFT;
        if (n.equals("staldecor")) { if (p.endsWith("_layer") && road(p)) return SOFT; if (road(p) || p.startsWith("clay_") || p.equals("sand_brown") || p.equals("lignite") || p.equals("limestone")) return GROUND; }
        if (s.is(BlockTags.DIRT) || s.is(BlockTags.SAND) || s.is(BlockTags.BASE_STONE_OVERWORLD) || s.is(BlockTags.TERRACOTTA) && !p.contains("glazed") && !n.startsWith("stal") || s.is(Tags.Blocks.ORES) || s.is(Tags.Blocks.GRAVEL) || b instanceof FarmBlock || b instanceof DirtPathBlock || b == Blocks.CLAY || b == Blocks.SNOW_BLOCK || b == Blocks.BEDROCK || b == Blocks.BLACKSTONE || s.is(BlockTags.ICE)) return GROUND;
        if (s.is(BlockTags.LOGS)) return LOG;
        if (b instanceof FenceBlock || b instanceof FenceGateBlock || b instanceof WallBlock || b instanceof BaseRailBlock || b instanceof IronBarsBlock && !s.is(Tags.Blocks.GLASS_PANES) || p.matches(".*(fence|zabor|wire|cable|curb|bordur|railing|barbed|rails).*")) return LINK;
        return BUILT;
    }
    private static boolean road(String p) { return p.startsWith("asphalt") || p.startsWith("dirt_road") || p.startsWith("crushed"); }
    public static boolean ground(BlockState s) { return of(s) == GROUND; }
    public static boolean soft(BlockState s) { return of(s) == SOFT; }
    /** ствол, над которым листва, — дерево, а не сруб */
    static boolean tree(LevelReader w, BlockPos p, BlockState s) {
        if (of(s) != LOG) return false; BlockPos.MutableBlockPos q = p.mutable(), t = new BlockPos.MutableBlockPos(); int n = 0; while (n++ < 24 && w.getBlockState(q.move(0, 1, 0)).is(BlockTags.LOGS)); for (int x = -1; x < 2; x++) for (int y = -1; y < 2; y++) for (int z = -1; z < 2; z++) if (w.getBlockState(t.setWithOffset(q, x, y, z)).is(BlockTags.LEAVES)) return true; return false;
    }
    /** часть постройки */
    static boolean built(LevelReader w, BlockPos p, BlockState s) { byte k = of(s); return k == BUILT || k == LINK || k == LOG && !tree(w, p, s); }
}
