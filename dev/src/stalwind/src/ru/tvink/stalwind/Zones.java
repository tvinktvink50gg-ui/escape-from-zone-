package ru.tvink.stalwind;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.event.server.ServerStartedEvent;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.PacketDistributor;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

/**
 * Зоны погоды: прямоугольники по X/Z с типом осадков. Вне зон — тип по умолчанию (обычно «как в биоме»).
 * Хранятся в мире, рассылаются игрокам; читаются миксином биома на обеих сторонах.
 */
public final class Zones {
    private Zones() {}
    public static final int VANILLA = 0, RAIN = 1, SNOW = 2, NONE = 3;
    static final String[] NAMES = {"vanilla", "rain", "snow", "none"};
    static final String[] RU = {"как в биоме", "дождь", "снег", "без осадков"};

    public record Z(String name, int type, int x0, int z0, int x1, int z1) {}
    private static volatile Z[] LIST = new Z[0];
    private static volatile int DEF = VANILLA;

    public static int at(BlockPos p) {
        int x = p.getX(), z = p.getZ();
        Z[] l = LIST;
        for (int i = l.length - 1; i >= 0; i--) { Z q = l[i]; if (x >= q.x0 && x <= q.x1 && z >= q.z0 && z <= q.z1) return q.type; }
        return DEF;
    }

    // ---- хранение
    static final class Data extends SavedData {
        final List<Z> zones = new ArrayList<>(); int def = VANILLA;
        static Data load(CompoundTag t) {
            Data d = new Data(); d.def = t.getInt("def");
            ListTag l = t.getList("z", Tag.TAG_COMPOUND);
            for (int i = 0; i < l.size(); i++) { CompoundTag c = l.getCompound(i);
                d.zones.add(new Z(c.getString("n"), c.getInt("t"), c.getInt("x0"), c.getInt("z0"), c.getInt("x1"), c.getInt("z1"))); }
            return d;
        }
        @Override public CompoundTag save(CompoundTag t) {
            t.putInt("def", def); ListTag l = new ListTag();
            for (Z z : zones) { CompoundTag c = new CompoundTag(); c.putString("n", z.name); c.putInt("t", z.type);
                c.putInt("x0", z.x0); c.putInt("z0", z.z0); c.putInt("x1", z.x1); c.putInt("z1", z.z1); l.add(c); }
            t.put("z", l); return t;
        }
    }
    static Data data(MinecraftServer s) { return s.overworld().getDataStorage().computeIfAbsent(Data::load, Data::new, "stalwind_zones"); }

    static void apply(Data d) { LIST = d.zones.toArray(new Z[0]); DEF = d.def; }

    static void started(ServerStartedEvent e) { apply(data(e.getServer())); }
    static void login(PlayerEvent.PlayerLoggedInEvent e) { if (e.getEntity() instanceof ServerPlayer p) Weather.NET.send(PacketDistributor.PLAYER.with(() -> p), msg(data(p.server))); }
    static void changed(MinecraftServer s) { Data d = data(s); d.setDirty(); apply(d); Weather.NET.send(PacketDistributor.ALL.noArg(), msg(d)); }

    static void putMarker(MinecraftServer s, String name, int t, int x0, int z0, int x1, int z1) {
        Data d = data(s); d.zones.removeIf(z -> z.name.equals(name)); d.zones.add(new Z(name, t, x0, z0, x1, z1)); changed(s);
    }
    static void removeMarker(MinecraftServer s, String name) { Data d = data(s); if (d.zones.removeIf(z -> z.name.equals(name))) changed(s); }
    public static Z[] all() { return LIST; }

    static ZMsg msg(Data d) { return new ZMsg(d.def, new ArrayList<>(d.zones)); }

    public record ZMsg(int def, List<Z> zones) {
        static void enc(ZMsg m, FriendlyByteBuf b) {
            b.writeVarInt(m.def); b.writeVarInt(m.zones.size());
            for (Z z : m.zones) { b.writeUtf(z.name); b.writeVarInt(z.type); b.writeInt(z.x0); b.writeInt(z.z0); b.writeInt(z.x1); b.writeInt(z.z1); }
        }
        static ZMsg dec(FriendlyByteBuf b) {
            int def = b.readVarInt(), n = b.readVarInt(); List<Z> l = new ArrayList<>();
            for (int i = 0; i < n; i++) l.add(new Z(b.readUtf(), b.readVarInt(), b.readInt(), b.readInt(), b.readInt(), b.readInt()));
            return new ZMsg(def, l);
        }
        static void handle(ZMsg m, Supplier<NetworkEvent.Context> c) {
            c.get().enqueueWork(() -> { LIST = m.zones.toArray(new Z[0]); DEF = m.def; });
            c.get().setPacketHandled(true);
        }
    }

    // ---- команды
    static int type(String s) { for (int i = 0; i < NAMES.length; i++) if (NAMES[i].equals(s)) return i; return -1; }

    static void commands(RegisterCommandsEvent e) {
        var types = Commands.argument("type", StringArgumentType.word()).suggests((c, b) -> { for (String n : NAMES) b.suggest(n); return b.buildFuture(); });
        e.getDispatcher().register(Commands.literal("weatherzone").requires(s -> s.hasPermission(2))
                .then(Commands.literal("list").executes(Zones::list))
                .then(Commands.literal("remove").then(Commands.argument("name", StringArgumentType.word()).executes(Zones::remove)))
                .then(Commands.literal("default").then(Commands.argument("type", StringArgumentType.word())
                        .suggests((c, b) -> { for (String n : NAMES) b.suggest(n); return b.buildFuture(); }).executes(Zones::def)))
                .then(Commands.literal("here").then(Commands.argument("name", StringArgumentType.word())
                        .then(Commands.argument("type", StringArgumentType.word()).suggests((c, b) -> { for (String n : NAMES) b.suggest(n); return b.buildFuture(); })
                                .then(Commands.argument("radius", IntegerArgumentType.integer(1, 5000)).executes(Zones::here)))))
                .then(Commands.literal("add").then(Commands.argument("name", StringArgumentType.word()).then(types
                        .then(Commands.argument("from", BlockPosArgument.blockPos()).then(Commands.argument("to", BlockPosArgument.blockPos()).executes(Zones::add)))))));
    }

    static int put(CommandSourceStack s, String name, int t, int x0, int z0, int x1, int z1) {
        if (t < 0) { s.sendFailure(Component.literal("Тип: rain, snow, none или vanilla")); return 0; }
        Data d = data(s.getServer()); d.zones.removeIf(z -> z.name.equals(name));
        d.zones.add(new Z(name, t, Math.min(x0, x1), Math.min(z0, z1), Math.max(x0, x1), Math.max(z0, z1)));
        changed(s.getServer());
        s.sendSuccess(() -> Component.literal("Зона «" + name + "»: " + RU[t] + ", X " + Math.min(x0, x1) + ".." + Math.max(x0, x1) + ", Z " + Math.min(z0, z1) + ".." + Math.max(z0, z1)), true);
        return 1;
    }
    static int add(CommandContext<CommandSourceStack> c) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        BlockPos a = BlockPosArgument.getBlockPos(c, "from"), b = BlockPosArgument.getBlockPos(c, "to");
        return put(c.getSource(), StringArgumentType.getString(c, "name"), type(StringArgumentType.getString(c, "type")), a.getX(), a.getZ(), b.getX(), b.getZ());
    }
    static int here(CommandContext<CommandSourceStack> c) {
        BlockPos p = BlockPos.containing(c.getSource().getPosition()); int r = IntegerArgumentType.getInteger(c, "radius");
        return put(c.getSource(), StringArgumentType.getString(c, "name"), type(StringArgumentType.getString(c, "type")), p.getX() - r, p.getZ() - r, p.getX() + r, p.getZ() + r);
    }
    static int remove(CommandContext<CommandSourceStack> c) {
        String n = StringArgumentType.getString(c, "name"); Data d = data(c.getSource().getServer());
        boolean ok = d.zones.removeIf(z -> z.name.equals(n)); changed(c.getSource().getServer());
        c.getSource().sendSuccess(() -> Component.literal(ok ? "Зона «" + n + "» удалена" : "Нет зоны «" + n + "»"), true);
        return ok ? 1 : 0;
    }
    static int def(CommandContext<CommandSourceStack> c) {
        int t = type(StringArgumentType.getString(c, "type"));
        if (t < 0) { c.getSource().sendFailure(Component.literal("Тип: rain, snow, none или vanilla")); return 0; }
        data(c.getSource().getServer()).def = t; changed(c.getSource().getServer());
        c.getSource().sendSuccess(() -> Component.literal("Вне зон: " + RU[t]), true);
        return 1;
    }
    static int list(CommandContext<CommandSourceStack> c) {
        Data d = data(c.getSource().getServer());
        BlockPos here = BlockPos.containing(c.getSource().getPosition());
        StringBuilder sb = new StringBuilder("Здесь сейчас: " + c.getSource().getLevel().getBiome(here).value().getPrecipitationAt(here) + "\nВне зон: " + RU[d.def]);
        for (Z z : d.zones) sb.append("\n").append(z.name).append(" — ").append(RU[z.type]).append(", X ").append(z.x0).append("..").append(z.x1).append(", Z ").append(z.z0).append("..").append(z.z1);
        c.getSource().sendSuccess(() -> Component.literal(sb.toString()), false);
        return d.zones.size();
    }
}
