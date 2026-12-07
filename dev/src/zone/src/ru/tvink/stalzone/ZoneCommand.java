package ru.tvink.stalzone;

import com.mojang.brigadier.context.CommandContext;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.RegisterCommandsEvent;

import java.util.List;

/** /zona near | build village|nii | field | hotspot */
final class ZoneCommand {
    private ZoneCommand() {}

    static void register(RegisterCommandsEvent e) {
        e.getDispatcher().register(Commands.literal("zona").requires(s -> s.hasPermission(2))
                .then(Commands.literal("near").executes(ZoneCommand::near))
                .then(Commands.literal("build")
                        .then(Commands.literal("village").executes(c -> build(c, ZoneGen.VILLAGE)))
                        .then(Commands.literal("nii").executes(c -> build(c, ZoneGen.NII))))
                .then(Commands.literal("field").executes(c -> {
                    ServerLevel l = c.getSource().getLevel(); Vec3 p = c.getSource().getPosition();
                    int n = Fields.field(l, (int) Math.floor(p.x) + 6, (int) Math.floor(p.z), RandomSource.create());
                    c.getSource().sendSuccess(() -> Component.literal("Аномальное поле (" + Fields.theme(l, (int) p.x, (int) p.z) + "): " + n + " аномалий"), true);
                    return n;
                }))
                .then(Commands.literal("hotspot").executes(c -> {
                    ServerLevel l = c.getSource().getLevel(); Vec3 p = c.getSource().getPosition();
                    Fields.hotspot(l, (int) Math.floor(p.x) + 5, (int) Math.floor(p.z), RandomSource.create());
                    c.getSource().sendSuccess(() -> Component.literal("Радиационное пятно поставлено в 5 блоках к востоку"), true);
                    return 1;
                })));
    }

    static int near(CommandContext<CommandSourceStack> c) {
        ServerLevel l = c.getSource().getServer().overworld();
        Vec3 p = c.getSource().getPosition();
        ZoneGen.Data d = ZoneGen.Data.get(l);
        for (int type = 0; type < 2; type++) {
            List<ZoneGen.Site> s = ZoneGen.near(l.getSeed(), type, (int) p.x, (int) p.z, 2);
            StringBuilder sb = new StringBuilder(type == 0 ? "Деревни:" : "НИИ:");
            for (int i = 0; i < Math.min(3, s.size()); i++) {
                ZoneGen.Site x = s.get(i);
                sb.append("\n  ").append(x.x()).append(" ").append(x.z()).append(" — ")
                        .append((int) Math.hypot(x.x() - p.x, x.z() - p.z)).append(" бл.")
                        .append(d.isPlaced(x) ? " (уже есть)" : "");
            }
            if (s.isEmpty()) sb.append(" рядом нет");
            c.getSource().sendSuccess(() -> Component.literal(sb.toString()), false);
        }
        c.getSource().sendSuccess(() -> Component.literal("Места появляются, когда рядом впервые генерируется новая местность."), false);
        return 1;
    }

    static int build(CommandContext<CommandSourceStack> c, int type) {
        ServerLevel l = c.getSource().getLevel();
        Vec3 p = c.getSource().getPosition();
        int dist = type == ZoneGen.VILLAGE ? 0 : 30;
        float yaw = c.getSource().getRotation().y;
        int x = (int) Math.floor(p.x - Math.sin(Math.toRadians(yaw)) * dist), z = (int) Math.floor(p.z + Math.cos(Math.toRadians(yaw)) * dist);
        ZoneGen.Site s = new ZoneGen.Site(type, x, z, x, z);
        boolean ok = ZoneGen.build(l, s, false);
        c.getSource().sendSuccess(() -> Component.literal(ok ? (type == 0 ? "Деревня построена" : "НИИ построен") + " в " + x + " " + z : "Здесь построить нельзя (вода)"), true);
        return ok ? 1 : 0;
    }
}
