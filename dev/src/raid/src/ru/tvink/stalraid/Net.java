package ru.tvink.stalraid;

import java.util.function.Supplier;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.*;
import net.minecraftforge.network.simple.SimpleChannel;

/** Один пакет в обе стороны: команда + NBT. */
public final class Net {
    static final String V = "1"; static final SimpleChannel CH = NetworkRegistry.newSimpleChannel(new ResourceLocation(StalRaid.ID, "main"), () -> V, NetworkRegistry.acceptMissingOr(V), NetworkRegistry.acceptMissingOr(V));
    public record Msg(String a, CompoundTag t) {
        static void enc(Msg m, FriendlyByteBuf b) { b.writeUtf(m.a, 32); b.writeNbt(m.t); }
        static Msg dec(FriendlyByteBuf b) { String a = b.readUtf(32); CompoundTag t = b.readNbt(); return new Msg(a, t == null ? new CompoundTag() : t); }
        static void run(Msg m, Supplier<NetworkEvent.Context> c) {
            var x = c.get(); x.enqueueWork(() -> { ServerPlayer p = x.getSender(); if (p != null) Actions.run(p, m.a, m.t); else DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalraid.client.ClientData.on(m.a, m.t)); }); x.setPacketHandled(true);
        }
    }
    static void init() { CH.registerMessage(0, Msg.class, Msg::enc, Msg::dec, Msg::run); }
    public static void to(ServerPlayer p, String a, CompoundTag t) { if (p.connection != null && !(p instanceof net.minecraftforge.common.util.FakePlayer)) CH.send(PacketDistributor.PLAYER.with(() -> p), new Msg(a, t)); }
    public static void send(String a, CompoundTag t) { CH.sendToServer(new Msg(a, t)); }
}
