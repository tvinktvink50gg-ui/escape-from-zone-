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
    static final SimpleChannel CH = NetworkRegistry.newSimpleChannel(new ResourceLocation("stalpda", "main"), () -> "2", v -> true, v -> true);
    static final Set<UUID> OPEN = new HashSet<>();

    public record Open(byte kind) {}            // 0 — убрал, 1 — достал, 2 — нажал кнопку питания
    public record State(int id, byte kind) {}

    public StalPda() {
        CH.registerMessage(0, Open.class, (m, b) -> b.writeByte(m.kind()), b -> new Open(b.readByte()), StalPda::onOpen);
        CH.registerMessage(1, State.class, (m, b) -> { b.writeVarInt(m.id()); b.writeByte(m.kind()); }, b -> new State(b.readVarInt(), b.readByte()), StalPda::onState);
        MinecraftForge.EVENT_BUS.addListener(StalPda::track);
        MinecraftForge.EVENT_BUS.addListener((PlayerEvent.PlayerLoggedOutEvent e) -> OPEN.remove(e.getEntity().getUUID()));
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> PdaClient::init);
    }

    static void onOpen(Open m, Supplier<NetworkEvent.Context> c) {
        ServerPlayer p = c.get().getSender();
        c.get().enqueueWork(() -> {
            if (p == null) return;
            if (m.kind() == 1) OPEN.add(p.getUUID()); else if (m.kind() == 0) OPEN.remove(p.getUUID());
            CH.send(PacketDistributor.TRACKING_ENTITY.with(() -> p), new State(p.getId(), m.kind()));
        });
        c.get().setPacketHandled(true);
    }

    static void onState(State m, Supplier<NetworkEvent.Context> c) {
        c.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> PdaClient.remote(m.id(), (int) m.kind())));
        c.get().setPacketHandled(true);
    }

    /** Кто начал видеть игрока с открытым КПК — сразу узнаёт об этом. */
    static void track(PlayerEvent.StartTracking e) {
        if (e.getTarget() instanceof ServerPlayer t && OPEN.contains(t.getUUID()) && e.getEntity() instanceof ServerPlayer w)
            CH.send(PacketDistributor.PLAYER.with(() -> w), new State(t.getId(), (byte) 1));
    }
}
