package ru.tvink.stalloot;

import java.util.function.Supplier;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.*;
import net.minecraftforge.network.simple.SimpleChannel;

public final class Net {
    static final String V = "1"; static final SimpleChannel CH = NetworkRegistry.newSimpleChannel(new ResourceLocation(LootMod.ID, "main"), () -> V, NetworkRegistry.acceptMissingOr(V), NetworkRegistry.acceptMissingOr(V));
    public record Msg(String a, CompoundTag t) {
        static void enc(Msg m, FriendlyByteBuf b) { b.writeUtf(m.a, 32); b.writeNbt(m.t); } static Msg dec(FriendlyByteBuf b) { String a = b.readUtf(32); CompoundTag t = b.readNbt(); return new Msg(a, t == null ? new CompoundTag() : t); }
        static void run(Msg m, Supplier<NetworkEvent.Context> c) { var x = c.get(); x.enqueueWork(() -> { ServerPlayer p = x.getSender(); try { if (p != null) server(p, m.a, m.t); else DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalloot.client.ClientInit.on(m.a, m.t)); } catch (Throwable e) { LootMod.LOG.error("[добыча] пакет " + m.a, e); } }); x.setPacketHandled(true); }
    }
    static void init() { CH.registerMessage(0, Msg.class, Msg::enc, Msg::dec, Msg::run); }
    static void to(ServerPlayer p, String a, CompoundTag t) { CH.send(PacketDistributor.PLAYER.with(() -> p), new Msg(a, t)); }
    public static void send(String a, CompoundTag t) { CH.sendToServer(new Msg(a, t)); }
    static void server(ServerPlayer p, String a, CompoundTag t) {
        switch (a) { case "cat" -> { if (p.isCreative()) Placer.cycle(p, t.getInt("d")); } case "chance" -> { if (p.isCreative()) Placer.chance(p, t.getInt("d")); } case "lock" -> { if (p.isCreative() && p.hasPermissions(2)) LockTool.cycle(p, t.getInt("d")); } case "deal" -> Barter.deal(p, t.getInt("i"), t.getInt("rev")); case "add" -> Barter.add(p, t.getString("trader")); case "del" -> Barter.del(p, t.getInt("i"), t.getInt("rev")); default -> { if (a.matches("[rkc]_\\w+")) RoomEd.run(p, a, t); else if (a.startsWith("g_")) ru.tvink.stalloot.gate.Press.run(p, a, t); } }
    }
}
