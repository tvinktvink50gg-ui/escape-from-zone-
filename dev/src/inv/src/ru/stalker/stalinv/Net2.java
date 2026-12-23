package ru.stalker.stalinv;

import java.util.*;
import java.util.function.Supplier;
import net.minecraft.core.BlockPos;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.inventory.*;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.entity.BaseContainerBlockEntity;
import net.minecraftforge.event.entity.player.*;
import net.minecraftforge.network.*;

/** Пакеты сетки, открытие склада и сундуков, подбор предметов. */
public final class Net2 {
    record Act(int menu, int op, int g, int a, int b, int f) {
        void enc(FriendlyByteBuf o) { o.writeVarInt(menu); o.writeByte(op); o.writeByte(g); o.writeShort(a); o.writeShort(b); o.writeByte(f); }
        static Act dec(FriendlyByteBuf i) { return new Act(i.readVarInt(), i.readByte(), i.readByte(), i.readShort(), i.readShort(), i.readByte()); }
        void run(Supplier<NetworkEvent.Context> c) { var x = c.get(); x.enqueueWork(() -> { ServerPlayer p = x.getSender(); if (p != null && p.containerMenu instanceof EquipMenu m && m.containerId == menu) { p.resetLastActionTime(); m.act(p, op, g, a, b, f); } }); x.setPacketHandled(true); }
    }
    record Rules(String json) { void run(Supplier<NetworkEvent.Context> c) { var x = c.get(); x.enqueueWork(() -> { try { Sizes.apply(json); } catch (Exception ignored) { } }); x.setPacketHandled(true); } }
    static void init() {
        StalInv.NET.registerMessage(1, Act.class, Act::enc, Act::dec, Act::run, Optional.of(NetworkDirection.PLAY_TO_SERVER));
        StalInv.NET.registerMessage(3, Carry.Load.class, Carry.Load::enc, Carry.Load::new, Carry.Load::run, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
        StalInv.NET.registerMessage(2, Rules.class, (m, b) -> b.writeUtf(m.json, 60000), b -> new Rules(b.readUtf(60000)), Rules::run, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
    }
    static void login(PlayerEvent.PlayerLoggedInEvent e) { if (e.getEntity() instanceof ServerPlayer p) StalInv.NET.send(PacketDistributor.PLAYER.with(() -> p), new Rules(Sizes.json)); }

    static void rules() { StalInv.NET.send(PacketDistributor.ALL.noArg(), new Rules(Sizes.json)); }
    /** ящики из tarkovdayz открываем сразу своим окном */
    static void block(PlayerInteractEvent.RightClickBlock e) {
        if (!(e.getEntity() instanceof ServerPlayer p) || e.getHand() != InteractionHand.MAIN_HAND || p.isCreative() || p.isSpectator() || p.isSecondaryUseActive() || !StalInv.NET.isRemotePresent(p.connection.connection)) return;
        if (p.level().getBlockEntity(e.getPos()) instanceof BaseContainerBlockEntity b && net.minecraftforge.registries.ForgeRegistries.BLOCK_ENTITY_TYPES.getKey(b.getType()).getNamespace().equals("tarkovdayz")) { if (b instanceof net.minecraft.world.level.block.entity.RandomizableContainerBlockEntity r) r.unpackLootTable(p); e.setCanceled(true); e.setCancellationResult(net.minecraft.world.InteractionResult.SUCCESS); open(p, Box.chest(b, b.getBlockState().getBlock().getName().getString())); }
    }
    public static void open(ServerPlayer p, Box box) {
        String f = StalInv.factionOf(p); NetworkHooks.openScreen(p, new SimpleMenuProvider((id, inv, q) -> new EquipMenu(id, inv, Extra.get(q), ArtBelt.serverContainer(q), f, box), Component.literal("Снаряжение")), b -> { b.writeUtf(f); b.writeBoolean(box != null); if (box != null) { b.writeVarInt(box.c.getContainerSize()); b.writeVarInt(box.grid.rows); b.writeUtf(box.title); b.writeBoolean(box.stash); } });
    }
    static boolean stash(ServerPlayer p) { if (p.level().dimension().location().getNamespace().equals("stalraid")) { p.displayClientMessage(Component.literal("Склад работает только на базе"), true); return false; } open(p, Box.stash(p)); return true; }

    /** обычные сундуки и ящики открываем рядом со своим рюкзаком */
    static void container(PlayerContainerEvent.Open e) {
        if (!(e.getEntity() instanceof ServerPlayer p) || p.isCreative() || p.isSpectator() || !StalInv.NET.isRemotePresent(p.connection.connection)) return; AbstractContainerMenu m = e.getContainer(); Container c;
        if (m.getClass().getName().startsWith("de.maxhenkel.corpse.gui.Corpse")) { try { Box b = Box.corpse(m, p); if (b != null) p.server.execute(() -> { if (p.containerMenu == m && p.isAlive()) open(p, b); }); } catch (ReflectiveOperationException x) { com.mojang.logging.LogUtils.getLogger().error("[stalinv] тело", x); } return; }
        if (m.getClass() == ChestMenu.class) c = ((ChestMenu) m).getContainer(); else if (m.getClass() == ShulkerBoxMenu.class) c = m.slots.get(0).container; else return;
        if (!(c instanceof BaseContainerBlockEntity || c instanceof CompoundContainer || c instanceof net.minecraft.world.inventory.PlayerEnderChestContainer)) return; String t = c instanceof BaseContainerBlockEntity b ? b.getDisplayName().getString() : "Ящик";
        p.server.execute(() -> { if (p.containerMenu == m && p.isAlive()) open(p, Box.chest(c, t)); });
    }
    static void pickup(EntityItemPickupEvent e) {
        Player p = e.getEntity(); if (p.level().isClientSide || p.isCreative() || p.isSpectator() || e.isCanceled()) return; var it = e.getItem(); ItemStack t = it.getItem(); int n = t.getCount(); ItemStack r = Extra.give(p, t); int k = n - r.getCount(); e.setCanceled(true);
        if (k <= 0) { Extra.full(p); return; } p.take(it, k); p.awardStat(net.minecraft.stats.Stats.ITEM_PICKED_UP.get(t.getItem()), k); if (r.isEmpty()) it.discard(); else it.setItem(r);
    }
}
