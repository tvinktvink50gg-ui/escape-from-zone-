package ru.tvink.stalrefit;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.simple.SimpleChannel;

import java.util.Optional;
import java.util.function.Supplier;

/** игрок → сервер: фонарь и луч включены или нет. Без мода на сервере — переключается только у себя */
final class LampNet {
    static final String V = "1";
    static final SimpleChannel CH = NetworkRegistry.newSimpleChannel(new ResourceLocation("stalrefit", "lamp"), () -> V, NetworkRegistry.acceptMissingOr(V), NetworkRegistry.acceptMissingOr(V));
    static void init() { CH.registerMessage(0, Mode.class, Mode::write, Mode::new, Mode::handle, Optional.of(NetworkDirection.PLAY_TO_SERVER)); }
    record Mode(int m) {
        Mode(FriendlyByteBuf b) { this(b.readByte()); }
        void write(FriendlyByteBuf b) { b.writeByte(m); }
        void handle(Supplier<NetworkEvent.Context> c) {
            c.get().enqueueWork(() -> { ServerPlayer p = c.get().getSender(); if (p == null) return; ItemStack g = p.getMainHandItem(); if (Lamp.ours(g)) Lamp.set(g, m & 3); });
            c.get().setPacketHandled(true);
        }
    }
}
