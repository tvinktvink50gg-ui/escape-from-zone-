package ru.tvink.stalpoly;

import com.mojang.logging.LogUtils;
import net.minecraft.commands.Commands;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.event.entity.living.LivingDamageEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;
import org.slf4j.Logger;

import java.util.function.Supplier;

/** Полигон: отдельный мир с тиром, домом для штурма, дверями, аномалиями и меню, где всё берётся одним щелчком. Только операторам. */
@Mod(StalPoly.ID)
public class StalPoly {
    public static final String ID = "stalpoly"; public static final Logger LOG = LogUtils.getLogger();
    public static final ResourceKey<Level> RANGE = ResourceKey.create(Registries.DIMENSION, new ResourceLocation(ID, "range"));
    static final SimpleChannel CH = NetworkRegistry.newSimpleChannel(new ResourceLocation(ID, "main"), () -> "1", NetworkRegistry.acceptMissingOr("1"), NetworkRegistry.acceptMissingOr("1"));
    /** a — что сделать, t — подробности; с сервера приходит только «open» */
    public record Msg(String a, CompoundTag t) {
        static void enc(Msg m, FriendlyByteBuf b) { b.writeUtf(m.a, 64); b.writeNbt(m.t); } static Msg dec(FriendlyByteBuf b) { String a = b.readUtf(64); CompoundTag t = b.readNbt(); return new Msg(a, t == null ? new CompoundTag() : t); }
        static void run(Msg m, Supplier<NetworkEvent.Context> c) { var x = c.get(); x.enqueueWork(() -> { ServerPlayer p = x.getSender(); if (p != null) { if (p.hasPermissions(2)) Act.run(p, m.a, m.t); } else DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> ru.tvink.stalpoly.client.PolyClient::open); }); x.setPacketHandled(true); }
    }
    public static void send(String a, CompoundTag t) { CH.sendToServer(new Msg(a, t)); }

    public StalPoly() { CH.registerMessage(0, Msg.class, Msg::enc, Msg::dec, Msg::run); MinecraftForge.EVENT_BUS.register(this); DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> ru.tvink.stalpoly.client.PolyClient::init); }
    @SubscribeEvent public void commands(RegisterCommandsEvent e) {
        e.getDispatcher().register(Commands.literal("poly").requires(s -> s.hasPermission(2)).executes(c -> { ServerPlayer p = c.getSource().getPlayerOrException(); CH.send(PacketDistributor.PLAYER.with(() -> p), new Msg("open", new CompoundTag())); return 1; })
                .then(Commands.literal("go").executes(c -> { Act.run(c.getSource().getPlayerOrException(), "go:hub", new CompoundTag()); return 1; }).then(Commands.argument("куда", com.mojang.brigadier.arguments.StringArgumentType.word()).suggests((c, b) -> { for (String k : Build.PLACES.keySet()) b.suggest(k); return b.buildFuture(); }).executes(c -> { Act.run(c.getSource().getPlayerOrException(), "go:" + com.mojang.brigadier.arguments.StringArgumentType.getString(c, "куда"), new CompoundTag()); return 1; })))
                .then(Commands.literal("do").then(Commands.argument("что", com.mojang.brigadier.arguments.StringArgumentType.greedyString()).executes(c -> { Act.run(c.getSource().getPlayerOrException(), com.mojang.brigadier.arguments.StringArgumentType.getString(c, "что"), new CompoundTag()); return 1; })))
                .then(Commands.literal("build").executes(c -> { Build.make(c.getSource().getServer(), true); c.getSource().sendSuccess(() -> Component.literal("Полигон построен заново"), true); return 1; })));
    }

    // ------------------------------------------------------------------ манекены: показывают урон и не умирают
    static final String DUMMY = "poly_dummy"; private static final java.util.Map<java.util.UUID, double[]> SUM = new java.util.HashMap<>();
    @SubscribeEvent(priority = EventPriority.LOWEST) public void damage(LivingDamageEvent e) {
        LivingEntity m = e.getEntity(); if (m.level().isClientSide || !m.getTags().contains(DUMMY)) return; if (!(e.getSource().getEntity() instanceof ServerPlayer p)) return; long now = m.level().getGameTime(); double[] s = SUM.computeIfAbsent(p.getUUID(), k -> new double[3]);
        if (now - s[1] > 40) { s[0] = 0; s[2] = now; } s[0] += e.getAmount(); s[1] = now; var at = e.getSource().getSourcePosition(); String part = "";
        var hit = e.getSource().getDirectEntity(); if (hit != null && hit != p) { double h = (hit.getY() - m.getY()) / m.getBbHeight(); part = h > .8 ? "голова, " : h > .45 ? "грудь, " : h > 0 ? "ноги, " : ""; } double sec = Math.max(1, (now - s[2]) / 20.0);
        p.displayClientMessage(Component.literal(String.format("§c−%.1f§f  %s%.0f м   §7за очередь %.0f, в секунду %.0f", e.getAmount(), part, p.distanceTo(m), s[0], s[0] / sec)), true);
    }
    @SubscribeEvent(priority = EventPriority.HIGHEST) public void death(LivingDeathEvent e) { LivingEntity m = e.getEntity(); if (m.getTags().contains(DUMMY) && !e.getSource().is(net.minecraft.tags.DamageTypeTags.BYPASSES_INVULNERABILITY)) { e.setCanceled(true); m.setHealth(m.getMaxHealth()); } if (m instanceof ServerPlayer p && Act.GOD.contains(p.getUUID())) { e.setCanceled(true); p.setHealth(p.getMaxHealth()); } }
    @SubscribeEvent public void heal(net.minecraftforge.event.entity.living.LivingEvent.LivingTickEvent e) { LivingEntity m = e.getEntity(); if (!m.level().isClientSide && m.tickCount % 10 == 0 && m.getTags().contains(DUMMY) && m.getHealth() < m.getMaxHealth()) m.setHealth(m.getMaxHealth()); }
    @SubscribeEvent(priority = EventPriority.HIGHEST) public void god(net.minecraftforge.event.entity.living.LivingAttackEvent e) { if (e.getEntity() instanceof ServerPlayer p && Act.GOD.contains(p.getUUID())) e.setCanceled(true); }
    @SubscribeEvent public void boom(net.minecraftforge.event.level.ExplosionEvent.Detonate e) { if (e.getLevel().dimension() == RANGE) e.getAffectedBlocks().clear(); }
    @SubscribeEvent public void natural(net.minecraftforge.event.entity.living.MobSpawnEvent.FinalizeSpawn e) { if (e.getLevel().getLevel().dimension() == RANGE && e.getSpawnType() == net.minecraft.world.entity.MobSpawnType.NATURAL) e.setSpawnCancelled(true); }
}
