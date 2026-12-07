package ru.tvink.stalinterior;

import com.mojang.brigadier.arguments.FloatArgumentType;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLPaths;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

/** /ltmodel — импорт .obj-моделей из папки ltmodels в мир мини-блоками LittleTiles. */
@Mod.EventBusSubscriber(modid = "stalinterior")
public final class ImportCmd {
    private ImportCmd() {}
    static final Map<UUID, List<BlockPos>> UNDO = new HashMap<>();
    static Path dir() { return FMLPaths.GAMEDIR.get().resolve("ltmodels"); }

    @SubscribeEvent
    public static void reg(RegisterCommandsEvent e) {
        if (!LtCompat.loaded()) return;
        e.getDispatcher().register(Commands.literal("ltopt").requires(s -> s.hasPermission(2))
                .executes(c -> opt(c, 32))
                .then(Commands.argument("radius", IntegerArgumentType.integer(1, 256)).executes(c -> opt(c, IntegerArgumentType.getInteger(c, "radius")))));
        e.getDispatcher().register(Commands.literal("ltmodel").requires(s -> s.hasPermission(2))
                .then(Commands.literal("list").executes(ImportCmd::list))
                .then(Commands.literal("undo").executes(ImportCmd::undo))
                .then(Commands.argument("name", StringArgumentType.string())
                        .suggests((c, b) -> { for (String n : names()) b.suggest(n.contains(" ") ? "\"" + n + "\"" : n); return b.buildFuture(); })
                        .then(Commands.argument("height", FloatArgumentType.floatArg(0.1f, 32f))
                                .executes(c -> place(c, 16))
                                .then(Commands.argument("grid", IntegerArgumentType.integer(4, 32)).executes(c -> place(c, IntegerArgumentType.getInteger(c, "grid")))))));
    }

    /** Склеить мини-блоки LittleTiles вокруг: меньше коробок и граней, мельчайшая сетка, целые блоки — в обычные. */
    static int opt(CommandContext<CommandSourceStack> c, int r) {
        var src = c.getSource();
        int[] res = LtCompat.optimize(src.getLevel(), BlockPos.containing(src.getPosition()), r);
        src.sendSuccess(() -> Component.literal("LittleTiles: блоков " + res[0] + ", упрощено " + res[1] + ", стало обычными " + res[2]), false);
        return res[1];
    }

    static List<String> names() {
        List<String> l = new ArrayList<>();
        try {
            Files.createDirectories(dir());
            try (var s = Files.walk(dir(), 3)) {
                s.filter(p -> p.toString().toLowerCase().endsWith(".obj")).forEach(p -> {
                    String n = dir().relativize(p).toString().replace('\\', '/');
                    l.add(n.substring(0, n.length() - 4));
                });
            }
        } catch (Exception ignored) {}
        Collections.sort(l);
        return l;
    }

    static void say(CommandSourceStack s, String m) { s.sendSuccess(() -> Component.literal(m), false); }

    static int list(CommandContext<CommandSourceStack> c) {
        List<String> n = names();
        say(c.getSource(), n.isEmpty() ? "Папка " + dir() + " пуста. Положи туда .obj (+ .mtl и текстуры)." : "Модели: " + String.join(", ", n));
        return 1;
    }

    static int undo(CommandContext<CommandSourceStack> c) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayer pl = c.getSource().getPlayerOrException();
        List<BlockPos> l = UNDO.remove(pl.getUUID());
        if (l == null) { say(c.getSource(), "Нечего отменять"); return 0; }
        for (BlockPos p : l) pl.level().setBlock(p, Blocks.AIR.defaultBlockState(), 3);
        say(c.getSource(), "Последняя модель убрана");
        return 1;
    }

    static int place(CommandContext<CommandSourceStack> c, int grid) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayer pl = c.getSource().getPlayerOrException();
        String name = StringArgumentType.getString(c, "name");
        float h = FloatArgumentType.getFloat(c, "height");
        Path f = dir().resolve(name.endsWith(".obj") ? name : name + ".obj").normalize();
        if (!f.startsWith(dir()) || !Files.exists(f)) { say(c.getSource(), "Нет файла " + f); return 0; }
        HitResult hr = pl.pick(8, 1, false);
        if (!(hr instanceof BlockHitResult bh) || hr.getType() != HitResult.Type.BLOCK) { say(c.getSource(), "Посмотри на блок, куда ставить модель"); return 0; }
        BlockPos origin = bh.getBlockPos().relative(bh.getDirection());
        try {
            int hv = Math.max(1, Math.round(h * grid));
            ObjVox.Result r = ObjVox.load(f, hv);
            if (r.vox.size() > 400_000) { say(c.getSource(), "Слишком детально: уменьши высоту или сетку"); return 0; }
            // поворот по взгляду игрока; модель центрируется по клетке
            int rot = switch (pl.getDirection()) { case SOUTH -> 2; case WEST -> 1; case EAST -> 3; default -> 0; };
            int w = (rot & 1) == 0 ? r.sx : r.sz, d = (rot & 1) == 0 ? r.sz : r.sx;
            int ox = grid / 2 - w / 2, oz = grid / 2 - d / 2;
            List<BlockPos> placed = LtCompat.place(pl.level(), origin, r, grid, rot, ox, oz);
            UNDO.put(pl.getUUID(), placed);
            say(c.getSource(), "Модель «" + name + "»: " + r.vox.size() + " вокселей, " + placed.size() + " блоков. Отменить: /ltmodel undo");
            return 1;
        } catch (Throwable t) {
            say(c.getSource(), "Не удалось загрузить модель: " + t.getMessage());
            return 0;
        }
    }
}
