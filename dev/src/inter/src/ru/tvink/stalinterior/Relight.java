package ru.tvink.stalinterior;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.IdentityHashMap;
import java.util.Map;

/** /zonerelight [радиус] — пересчитать свет под уже стоящими деревьями (тени от крон). */
@Mod.EventBusSubscriber(modid = "stalinterior")
public final class Relight {
    private Relight() {}

    @SubscribeEvent
    public static void reg(RegisterCommandsEvent e) {
        e.getDispatcher().register(Commands.literal("zonerelight").requires(s -> s.hasPermission(2))
                .executes(c -> run(c.getSource(), 96))
                .then(Commands.argument("radius", IntegerArgumentType.integer(8, 800)).executes(c -> run(c.getSource(), IntegerArgumentType.getInteger(c, "radius")))));
    }

    static int run(CommandSourceStack s, int r) {
        ServerLevel lv = s.getLevel();
        BlockPos c = BlockPos.containing(s.getPosition());
        Map<Block, Boolean> tree = new IdentityHashMap<>();
        int n = 0;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int x = c.getX() - r; x <= c.getX() + r; x++)
            for (int z = c.getZ() - r; z <= c.getZ() + r; z++) {
                if (!lv.hasChunk(x >> 4, z >> 4)) continue;
                int top = lv.getHeight(Heightmap.Types.WORLD_SURFACE, x, z);
                for (int y = Math.max(lv.getMinBuildHeight(), top - 40); y <= top; y++) {
                    p.set(x, y, z);
                    var st = lv.getBlockState(p); Block b = st.getBlock();
                    Boolean t = tree.computeIfAbsent(b, k -> {
                        var id = BuiltInRegistries.BLOCK.getKey(k);
                        return id.getNamespace().equals("stalflora") && id.getPath().startsWith("tree_");
                    });
                    if (t) { BlockPos q = p.immutable(); lv.setBlock(q, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 50); lv.setBlock(q, st, 50); n++; }
                }
            }
        final int cnt = n;
        s.sendSuccess(() -> Component.literal("Свет пересчитан у " + cnt + " блоков деревьев (радиус " + r + ")"), false);
        return 1;
    }
}
