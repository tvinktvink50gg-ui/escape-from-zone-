package ru.tvink.stalloot;

import java.util.*;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.level.Level;

/** Набор слесаря: ПКМ по двери или ящику — закрыть на ключ и настроить; ПКМ в воздух — все комнаты и ключи; ЛКМ — снять замок */
public class LockTool extends Item {
    LockTool() { super(new Properties().stacksTo(1)); }
    public static String key(ItemStack s) { return s.hasTag() ? s.getTag().getString("key") : ""; }
    static void cycle(ServerPlayer p, int d) { ItemStack s = p.getMainHandItem(); if (!s.is(LootMod.LOCKS.get()) || Keys.ALL.isEmpty()) return; List<String> l = new ArrayList<>(Keys.ALL.keySet()); String k = l.get(Math.floorMod(l.indexOf(key(s)) + d, l.size())); s.getOrCreateTag().putString("key", k); s.getTag().putString("name", Keys.ALL.get(k).name); }
    static void block(ServerPlayer p, BlockPos b) { block(p, b, true); }
    static void block(ServerPlayer p, BlockPos b, boolean open) {
        if (!p.hasPermissions(2)) return; if (p.level() != p.server.overworld()) { Rooms.say(p, "§cКомнаты настраиваются в основном мире"); return; } Rooms r = Rooms.get(p.server); var s = p.level().getBlockState(b); if (!r.all.containsKey(b)) {
            if (!(s.getBlock() instanceof LootBox) && !Rooms.big(s) && !s.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.OPEN) && p.level().getBlockEntity(b) == null) { Rooms.say(p, "§eЗдесь нечего запирать: нажми на дверь или ящик"); return; }
            Keys.Key k = Keys.ALL.get(key(p.getMainHandItem())); String place = RoomMaker.place(p.server, b); Rooms.Room m = new Rooms.Room(); m.p = b; m.name = (s.getBlock() instanceof LootBox x ? x.name : "Комната " + (r.all.size() + 1)); if (k == null) { k = Keys.create("Ключ · " + m.name, "brass"); k.hint = place; Keys.save(); } m.key = k.id; r.all.put(b, m); r.setDirty(); Rooms.push(p.server, p.serverLevel(), true); p.level().playSound(null, b, net.minecraft.sounds.SoundEvents.CHAIN_PLACE, net.minecraft.sounds.SoundSource.BLOCKS, 1, 1); }
        if (open) RoomEd.open(p, b);
    }
    @Override public InteractionResultHolder<ItemStack> use(Level l, Player p, InteractionHand h) { if (p instanceof ServerPlayer q && q.isCreative() && q.hasPermissions(2)) RoomEd.open(q, null); return InteractionResultHolder.sidedSuccess(p.getItemInHand(h), l.isClientSide); }
    @Override public boolean canAttackBlock(net.minecraft.world.level.block.state.BlockState s, Level l, BlockPos b, Player p) { if (p instanceof ServerPlayer q && q.isCreative() && q.hasPermissions(2)) { BlockPos c = Rooms.canon(l, b); if (Rooms.get(q.server).all.containsKey(c)) { RoomEd.remove(q.server, c, false); Rooms.say(q, "Замок снят"); } } return false; }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) { for (String q : new String[]{"ПКМ по двери или ящику — закрыть и настроить", "ПКМ в воздух — все комнаты, ключи и добыча", "Shift + колесо — каким ключом закрывать", "ЛКМ — снять замок"}) t.add(Component.literal(q).withStyle(ChatFormatting.GRAY)); }
}
