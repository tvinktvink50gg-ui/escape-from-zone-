package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.LevelChunkSection;
import net.minecraftforge.event.level.BlockEvent;
import net.minecraftforge.event.level.ChunkEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.ForgeRegistries;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Где стоят аномалии (блоки stalarts:anomaly_*) — чтобы НПС обходили их (SafeNav).
 * Карта по чанкам: при загрузке чанка его секции проверяются быстро (palette.maybeHas), блоки перебираются
 * только в секциях, где аномалия точно может быть; выгрузка чанка — забыть; поставили/сломали — поправить.
 */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class Anomalies {
    private Anomalies() {}
    private static final Map<Block, Boolean> KIND = new ConcurrentHashMap<>();
    private static final Map<String, Map<Long, List<BlockPos>>> BY_DIM = new ConcurrentHashMap<>();

    static boolean is(BlockState s) {
        return KIND.computeIfAbsent(s.getBlock(), b -> {
            ResourceLocation k = ForgeRegistries.BLOCKS.getKey(b);
            return k != null && k.getNamespace().equals("stalarts") && k.getPath().startsWith("anomaly_");
        });
    }

    private static Map<Long, List<BlockPos>> dim(LevelAccessor lv) {
        return lv instanceof Level l ? BY_DIM.computeIfAbsent(l.dimension().location().toString(), k -> new ConcurrentHashMap<>()) : null;
    }

    @SubscribeEvent
    public static void load(ChunkEvent.Load e) {
        if (e.getLevel().isClientSide() || !(e.getChunk() instanceof LevelChunk ch)) return;
        Map<Long, List<BlockPos>> m = dim(e.getLevel());
        if (m == null) return;
        List<BlockPos> found = new ArrayList<>();
        LevelChunkSection[] secs = ch.getSections();
        int baseX = ch.getPos().getMinBlockX(), baseZ = ch.getPos().getMinBlockZ();
        for (int si = 0; si < secs.length; si++) {
            LevelChunkSection s = secs[si];
            if (s == null || s.hasOnlyAir() || !s.getStates().maybeHas(Anomalies::is)) continue;
            int baseY = ch.getSectionYFromSectionIndex(si) << 4;
            for (int y = 0; y < 16; y++) for (int z = 0; z < 16; z++) for (int x = 0; x < 16; x++)
                if (is(s.getBlockState(x, y, z))) found.add(new BlockPos(baseX + x, baseY + y, baseZ + z));
        }
        if (found.isEmpty()) m.remove(ch.getPos().toLong()); else m.put(ch.getPos().toLong(), found);
    }

    @SubscribeEvent
    public static void unload(ChunkEvent.Unload e) {
        if (e.getLevel().isClientSide()) return;
        Map<Long, List<BlockPos>> m = dim(e.getLevel());
        if (m != null) m.remove(e.getChunk().getPos().toLong());
    }

    @SubscribeEvent
    public static void place(BlockEvent.EntityPlaceEvent e) {
        if (e.getLevel().isClientSide() || !is(e.getPlacedBlock())) return;
        Map<Long, List<BlockPos>> m = dim(e.getLevel());
        if (m != null) m.computeIfAbsent(new ChunkPos(e.getPos()).toLong(), k -> new ArrayList<>()).add(e.getPos().immutable());
    }

    @SubscribeEvent
    public static void broken(BlockEvent.BreakEvent e) {
        if (e.getLevel().isClientSide() || !is(e.getState())) return;
        Map<Long, List<BlockPos>> m = dim(e.getLevel());
        List<BlockPos> l = m == null ? null : m.get(new ChunkPos(e.getPos()).toLong());
        if (l != null) l.remove(e.getPos());
    }

    /** есть ли аномалия ближе r (по горизонтали, ±3 по высоте) */
    public static boolean near(Level lv, int x, int y, int z, double r) {
        Map<Long, List<BlockPos>> m = BY_DIM.get(lv.dimension().location().toString());
        if (m == null || m.isEmpty()) return false;
        int c0x = (int) Math.floor((x - r) / 16), c1x = (int) Math.floor((x + r) / 16);
        int c0z = (int) Math.floor((z - r) / 16), c1z = (int) Math.floor((z + r) / 16);
        double r2 = r * r;
        for (int cx = c0x; cx <= c1x; cx++) for (int cz = c0z; cz <= c1z; cz++) {
            List<BlockPos> l = m.get(ChunkPos.asLong(cx, cz));
            if (l == null) continue;
            for (BlockPos p : l) {
                if (Math.abs(p.getY() - y) > 3) continue;
                double dx = p.getX() + 0.5 - (x + 0.5), dz = p.getZ() + 0.5 - (z + 0.5);
                if (dx * dx + dz * dz <= r2) return true;
            }
        }
        return false;
    }
}
