package ru.tvink.stalarmor;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import ru.stalker.stalinv.Sized;

import java.util.List;

/** Часть брони: shell — чехол своего броника, plates — плиты своего класса, straps — ремни, подходят ко всем */
public final class PartItem extends Item implements Sized {
    public final String kind;
    public PartItem(String kind) { super(new Properties().stacksTo(1)); this.kind = kind; }

    public ItemStack of(String key) { ItemStack s = new ItemStack(this); if (!key.isEmpty()) s.getOrCreateTag().putString("vest", key); return s; }
    static String key(ItemStack s) { return s.hasTag() ? s.getTag().getString("vest") : ""; }
    /** номер картинки: у чехла — броник, у плит — класс */
    public int index(ItemStack s) { String k = key(s); if (kind.equals("plates")) return k.length() > 1 ? k.charAt(1) - '0' : 4; VestItem i = StalArmor.byId(k); return i == null ? 0 : i.v.n(); }
    @Override public int[] cells() { return kind.equals("shell") ? new int[]{2, 3} : kind.equals("plates") ? new int[]{2, 2} : new int[]{2, 1}; }
    @Override public float fit() { return kind.equals("shell") ? 2.1f : kind.equals("plates") ? 1.95f : 1.5f; }
    @Override public double kg() { return kind.equals("shell") ? 1.4 : kind.equals("plates") ? 4 : .5; }
    @Override public Component getName(ItemStack s) {
        if (kind.equals("straps")) return Component.literal("Ремни и пряжки для брони");
        if (kind.equals("plates")) return Component.literal("Бронеплиты " + index(s) + " класса");
        VestItem i = StalArmor.byId(key(s)); return Component.literal("Чехол: " + (i == null ? "бронежилет" : i.v.name().replaceFirst("^(Бронежилет|Броня) ", "")));
    }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
        t.add(Component.literal("Часть брони").withStyle(ChatFormatting.GRAY));
        if (kind.equals("shell")) { VestItem i = StalArmor.byId(key(s)); if (i != null) t.add(Component.literal("Нужны плиты " + i.v.cls() + " класса и ремни").withStyle(ChatFormatting.GRAY)); }
        else if (kind.equals("plates")) t.add(Component.literal("Чинят любой броник своего класса").withStyle(ChatFormatting.GRAY));
        t.add(Component.literal("Собирает механик").withStyle(ChatFormatting.DARK_GRAY));
    }
}
