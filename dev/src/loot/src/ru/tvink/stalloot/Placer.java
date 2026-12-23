package ru.tvink.stalloot;

import java.util.*;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;

/** Раскладчик добычи: ПКМ — точка добычи там, куда смотришь (земля, стол, полка); Shift+колесо — категория; ЛКМ — убрать */
public class Placer extends Item {
    Placer() { super(new Properties().stacksTo(1)); }
    public static String cat(ItemStack s) { String c = s.hasTag() ? s.getTag().getString("cat") : ""; return Tables.CATS.containsKey(c) || c.length() > 0 && Tables.CATS.isEmpty() ? c : "home"; }
    public static int chance(ItemStack s) { return s.hasTag() && s.getTag().contains("chance") ? s.getTag().getInt("chance") : 60; }
    static void cycle(Player p, int d) { ItemStack s = p.getMainHandItem(); if (!s.is(LootMod.TOOL.get())) return; List<String> l = new ArrayList<>(Tables.CATS.keySet()); if (l.isEmpty()) return; String c = l.get(Math.floorMod(l.indexOf(cat(s)) + d, l.size())); s.getOrCreateTag().putString("cat", c); s.getTag().putString("name", Tables.NAMES.get(c)); }
    static void chance(Player p, int d) { ItemStack s = p.getMainHandItem(); if (s.is(LootMod.TOOL.get())) s.getOrCreateTag().putInt("chance", Math.max(10, Math.min(100, chance(s) + d))); }
    @Override public InteractionResult useOn(UseOnContext c) {
        Level w = c.getLevel(); Player p = c.getPlayer(); if (p == null || !p.isCreative()) return InteractionResult.PASS; if (w.isClientSide) return InteractionResult.SUCCESS; var h = c.getClickLocation(); var f = c.getClickedFace(); double y = h.y; if (f.getAxis().isHorizontal()) { h = h.add(f.getStepX() * .25, 0, f.getStepZ() * .25); }
        ItemStack s = c.getItemInHand(); if (w.getBlockEntity(c.getClickedPos()) instanceof LootBoxBE b) { b.cat(cat(s)); p.displayClientMessage(Component.literal("✔ В этом ящике теперь: " + Tables.NAMES.get(cat(s))), true); return InteractionResult.CONSUME; } LootEntity e = LootEntity.of((ServerLevel) w, h.x, y, h.z, ItemStack.EMPTY, p.getYRot() + 180); e.getEntityData().set(LootEntity.CAT, cat(s)); e.getEntityData().set(LootEntity.CHANCE, chance(s)); w.addFreshEntity(e); p.displayClientMessage(Component.literal("✔ Добыча: " + Tables.NAMES.get(cat(s)) + ", " + chance(s) + " %"), true); return InteractionResult.CONSUME;
    }
    @Override public boolean canAttackBlock(net.minecraft.world.level.block.state.BlockState s, Level l, net.minecraft.core.BlockPos b, Player p) { return false; }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) { for (String q : new String[]{"ПКМ — точка добычи: на землю, стол, полку", "ПКМ по ящику — сменить, чем он наполняется", "Shift + колесо — что лежит", "Ctrl + колесо — с какой вероятностью", "ЛКМ — убрать точку"}) t.add(Component.literal(q).withStyle(ChatFormatting.GRAY)); }
}
