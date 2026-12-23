package ru.tvink.stallean;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

import java.util.Optional;
import java.util.function.Supplier;

public final class Net {
    private Net() {}
    static final String V = "1";
    public static final SimpleChannel CH = NetworkRegistry.newSimpleChannel(new ResourceLocation("stallean", "main"), () -> V, NetworkRegistry.acceptMissingOr(V), NetworkRegistry.acceptMissingOr(V));

    static void init() {
        CH.registerMessage(0, Want.class, Want::write, Want::new, Want::handle, Optional.of(NetworkDirection.PLAY_TO_SERVER));
        CH.registerMessage(1, Sync.class, Sync::write, Sync::new, Sync::handle, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
    }

    /** игрок → сервер: куда выглядывает */
    public record Want(int side) {
        Want(FriendlyByteBuf b) { this(b.readByte()); }
        void write(FriendlyByteBuf b) { b.writeByte(side); }
        void handle(Supplier<NetworkEvent.Context> c) {
            c.get().enqueueWork(() -> {
                ServerPlayer p = c.get().getSender();
                if (p == null) return;
                int s = Integer.signum(side);
                if (((Leaner) p).stallean$want() == s) return;
                ((Leaner) p).stallean$want(s);
                CH.send(PacketDistributor.TRACKING_ENTITY.with(() -> p), new Sync(p.getId(), s));
            });
            c.get().setPacketHandled(true);
        }
    }
    /** сервер → остальным */
    public record Sync(int id, int side) {
        Sync(FriendlyByteBuf b) { this(b.readVarInt(), b.readByte()); }
        void write(FriendlyByteBuf b) { b.writeVarInt(id); b.writeByte(side); }
        void handle(Supplier<NetworkEvent.Context> c) {
            c.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stallean.client.Keys.sync(id, side)));
            c.get().setPacketHandled(true);
        }
    }

    @SubscribeEvent
    public static void track(PlayerEvent.StartTracking e) {
        if (e.getTarget() instanceof Player t && e.getEntity() instanceof ServerPlayer p && ((Leaner) t).stallean$want() != 0)
            CH.send(PacketDistributor.PLAYER.with(() -> p), new Sync(t.getId(), ((Leaner) t).stallean$want()));
    }
}
