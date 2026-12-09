package ru.tvink.stalpda;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import java.util.function.Supplier;

/** КПК в руках. Сервер только пересылает «достал/убрал» тем, кто видит игрока; рисует всё клиент (PdaClient). */
@Mod("stalpda")
public class StalPda {
    static final SimpleChannel CH = NetworkRegistry.newSimpleChannel(new ResourceLocation("stalpda", "main"), () -> "1", v -> true, v -> true);
    static final Set<UUID> OPEN = new HashSet<>();

    public record Open(boolean open) {}
    public record State(int id, boolean open) {}

    public StalPda() {
        CH.registerMessage(0, Open.class, (m, b) -> b.writeBoolean(m.open()), b -> new Open(b.readBoolean()), StalPda::onOpen);
        CH.registerMessage(1, State.class, (m, b) -> { b.writeVarInt(m.id()); b.writeBoolean(m.open()); }, b -> new State(b.readVarInt(), b.readBoolean()), StalPda::onState);
        MinecraftForge.EVENT_BUS.addListener(StalPda::track);
        MinecraftForge.EVENT_BUS.addListener((PlayerEvent.PlayerLoggedOutEvent e) -> OPEN.remove(e.getEntity().getUUID()));
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> PdaClient::init);
    }

    static void onOpen(Open m, Supplier<NetworkEvent.Context> c) {
        ServerPlayer p = c.get().getSender();
        c.get().enqueueWork(() -> {
            if (p == null) return;
            if (m.open()) OPEN.add(p.getUUID()); else OPEN.remove(p.getUUID());
            CH.send(PacketDistributor.TRACKING_ENTITY.with(() -> p), new State(p.getId(), m.open()));
        });
        c.get().setPacketHandled(true);
    }

    static void onState(State m, Supplier<NetworkEvent.Context> c) {
        c.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> PdaClient.remote(m.id(), m.open())));
        c.get().setPacketHandled(true);
    }

    /** Кто начал видеть игрока с открытым КПК — сразу узнаёт об этом. */
    static void track(PlayerEvent.StartTracking e) {
        if (e.getTarget() instanceof ServerPlayer t && OPEN.contains(t.getUUID()) && e.getEntity() instanceof ServerPlayer w)
            CH.send(PacketDistributor.PLAYER.with(() -> w), new State(t.getId(), true));
    }
}
