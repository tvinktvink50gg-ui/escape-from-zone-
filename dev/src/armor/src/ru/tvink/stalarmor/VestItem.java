package ru.tvink.stalarmor;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import ru.stalker.stalinv.Sized;

import java.util.List;

/** Бронежилет: надевается в ячейку «Броник» поверх костюма. Прочность предмета — целость плит. */
public final class VestItem extends Item implements Sized {
    /** geo — модель, cls — класс защиты 2–6, kg — вес, hp — прочность плит */
    public record Vest(int n, String id, String geo, String name, int cls, double kg, int hp) {}
    public final Vest v;
    public VestItem(Vest v) { super(new Properties().stacksTo(1).durability(v.hp)); this.v = v; }

    @Override public Component getName(ItemStack s) { return Component.literal(v.name); }
    @Override public int[] cells() { return v.cls >= 5 && !v.geo.endsWith("_l") ? new int[]{3, 4} : new int[]{3, 3}; }
    @Override public float fit() { return 2.85f; }
    @Override public double kg() { return v.kg; }
    @Override public String slot() { return "vest"; }
    @Override public String[][] info(ItemStack s) { float w = whole(s); String hp = Math.round(w * v.hp) + " / " + v.hp; return new String[][]{{"Класс защиты", "" + v.cls}, {"Держит пулю", Math.round(Armor.reduce(v.cls, w) * 100) + "%"}, w < .4f ? new String[]{"Плиты", hp, "!"} : new String[]{"Плиты", hp}}; }
    @Override public boolean isEnchantable(ItemStack s) { return false; }
    @Override public boolean isValidRepairItem(ItemStack a, ItemStack b) { return false; }

    /** целость плит 0…1 */
    public static float whole(ItemStack s) { return s.getMaxDamage() <= 0 ? 1 : 1 - (float) s.getDamageValue() / s.getMaxDamage(); }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
        float w = whole(s);
        t.add(Component.literal("Класс защиты " + v.cls + " · держит " + Math.round(Armor.reduce(v.cls, w) * 100) + "% урона в корпус").withStyle(ChatFormatting.GRAY));
        t.add(Component.literal(w <= 0 ? "Плиты разбиты" : "Плиты: " + Math.round(w * v.hp) + " из " + v.hp).withStyle(w <= 0 ? ChatFormatting.RED : w < .4f ? ChatFormatting.GOLD : ChatFormatting.GRAY));
        t.add(Component.literal("Вес " + String.valueOf(v.kg).replace('.', ',') + " кг. Ячейка «Броник», поверх костюма").withStyle(ChatFormatting.DARK_GRAY));
    }
}
