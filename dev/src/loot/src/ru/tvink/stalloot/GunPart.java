package ru.tvink.stalloot;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import ru.stalker.stalinv.Sized;

import java.util.List;

/** Часть оружия: от какой пушки — в NBT «gun». Собрать пушку из всех её частей может механик */
public class GunPart extends Item implements Sized {
    public final String kind, title; final int w, h; final double kg;
    GunPart(String kind, String title, int w, int h, double kg) { super(new Properties().stacksTo(1)); this.kind = kind; this.title = title; this.w = w; this.h = h; this.kg = kg; }
    public static String gun(ItemStack s) { return s.hasTag() ? s.getTag().getString("gun") : ""; }
    ItemStack of(String gun) { ItemStack s = new ItemStack(this); s.getOrCreateTag().putString("gun", gun); return s; }
    @Override public int[] cells() { return new int[]{w, h}; }
    @Override public float fit() { return Math.max(w, h); }
    @Override public double kg() { return kg; }
    @Override public Component getName(ItemStack s) { Parts.Gun g = Parts.GUNS.get(gun(s)); String n = gun(s).equals("nagant") && kind.equals("slide") ? "Барабан" : title; return Component.literal(g == null ? n : g.name() + ": " + n.toLowerCase(java.util.Locale.ROOT)); }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
        Parts.Gun g = Parts.GUNS.get(gun(s)); t.add(Component.literal("Часть оружия").withStyle(ChatFormatting.GRAY)); if (g == null) return;
        StringBuilder b = new StringBuilder(); for (String k : g.parts()) b.append(b.isEmpty() ? "" : ", ").append(Parts.ITEMS.get(k).get().title.toLowerCase(java.util.Locale.ROOT)); t.add(Component.literal("Нужны все: " + b).withStyle(ChatFormatting.DARK_GRAY)); t.add(Component.literal("Собирает механик").withStyle(ChatFormatting.DARK_GRAY));
    }
}
