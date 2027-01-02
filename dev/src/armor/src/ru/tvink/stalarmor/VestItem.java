package ru.tvink.stalarmor;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import ru.stalker.stalinv.Sized;

import java.util.List;

/** Бронежилет (ячейка «Броник», прочность — целость плит) или разгрузка (класс 0, ячейка «Разгрузка», добавляет запас груза). */
public final class VestItem extends Item implements Sized {
    /** geo — модель, cls — класс защиты 2–6, kg — вес, hp — прочность плит; у разгрузки — сколько кг добавляет */
    public record Vest(int n, String id, String geo, String name, int cls, double kg, int hp) {}
    public final Vest v;
    public VestItem(Vest v) { super(v.cls > 0 ? new Properties().stacksTo(1).durability(v.hp) : new Properties().stacksTo(1)); this.v = v; }
    public boolean rig() { return v.cls == 0; }

    @Override public Component getName(ItemStack s) { return Component.literal(v.name); }
    @Override public int[] cells() { return rig() ? new int[]{3, 2} : v.cls >= 5 ? new int[]{3, 4} : new int[]{3, 3}; }
    @Override public float fit() { return rig() ? 1.95f : 2.85f; }
    /** подсумки: «Ремень» — 4, «Лифчик» — 5, «Рейд» — 6 */
    @Override public String store() { return !rig() ? "" : v.hp >= 12 ? "4*1x2 2*2x2" : v.hp >= 8 ? "4*1x2 2x2" : "4*1x2"; }
    @Override public double carry() { return rig() ? v.hp : 0; }
    @Override public double kg() { return v.kg; }
    @Override public String slot() { return rig() ? "rig" : "vest"; }
    @Override public String[][] info(ItemStack s) { if (rig()) return new String[][]{{"Клеток в подсумках", "" + (v.hp >= 12 ? 16 : v.hp >= 8 ? 12 : 8)}, {"Добавляет груза", "+" + v.hp + " кг"}}; float w = whole(s); String hp = Math.round(w * v.hp) + " / " + v.hp; return new String[][]{{"Класс защиты", "" + v.cls}, {"Держит пулю", Math.round(Armor.reduce(v.cls, w) * 100) + "%"}, w < .4f ? new String[]{"Плиты", hp, "!"} : new String[]{"Плиты", hp}}; }
    @Override public boolean isEnchantable(ItemStack s) { return false; }
    @Override public boolean isValidRepairItem(ItemStack a, ItemStack b) { return false; }

    /** целость плит 0…1 */
    public static float whole(ItemStack s) { return s.getMaxDamage() <= 0 ? 1 : 1 - (float) s.getDamageValue() / s.getMaxDamage(); }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
        String kg = "Вес " + String.valueOf(v.kg).replace('.', ',') + " кг. "; if (rig()) { t.add(Component.literal("Можно нести на " + v.hp + " кг больше").withStyle(ChatFormatting.GRAY)); t.add(Component.literal(kg + "Ячейка «Разгрузка», поверх броника или без него").withStyle(ChatFormatting.DARK_GRAY)); return; }
        float w = whole(s);
        t.add(Component.literal("Класс защиты " + v.cls + " · держит " + Math.round(Armor.reduce(v.cls, w) * 100) + "% урона в корпус").withStyle(ChatFormatting.GRAY));
        t.add(Component.literal(w <= 0 ? "Плиты разбиты" : "Плиты: " + Math.round(w * v.hp) + " из " + v.hp).withStyle(w <= 0 ? ChatFormatting.RED : w < .4f ? ChatFormatting.GOLD : ChatFormatting.GRAY));
        t.add(Component.literal(kg + "Ячейка «Броник», поверх костюма").withStyle(ChatFormatting.DARK_GRAY));
    }
}
