package ru.tvink.stalarmor;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import ru.stalker.stalinv.Sized;

import java.util.List;

/** Маска или шлем: своя ячейка. Прочность маски — ресурс фильтра (секунды в заражении), шлема — целость. */
public final class GearItem extends Item implements Sized {
    /** kind — mask или helmet; v — у маски защита от заражения %, у шлема класс */
    public record Gear(String id, String geo, String kind, String name, int v, double kg, int hp) { public boolean mask() { return kind.equals("mask"); } }
    public final Gear g;
    public GearItem(Gear g) { super(g.hp > 0 ? new Properties().stacksTo(1).durability(g.hp) : new Properties().stacksTo(1)); this.g = g; }

    @Override public Component getName(ItemStack s) { return Component.literal(g.name); }
    @Override public int[] cells() { return new int[]{2, 2}; }
    @Override public float fit() { return 1.95f; }
    @Override public double kg() { return g.kg; }
    @Override public String slot() { return g.kind; }
    @Override public boolean isEnchantable(ItemStack s) { return false; }
    @Override public boolean isValidRepairItem(ItemStack a, ItemStack b) { return false; }
    static int left(ItemStack s) { return s.getMaxDamage() - s.getDamageValue(); }
    /** фильтр ещё работает */
    static boolean works(ItemStack s) { return s.getItem() instanceof GearItem i && i.g.mask() && (i.g.hp == 0 || left(s) > 0); }
    private static String time(int s) { return s >= 60 ? Math.round(s / 60f) + " мин" : s + " с"; }

    @Override public String[][] info(ItemStack s) {
        if (!g.mask()) { float w = VestItem.whole(s); return new String[][]{{"Класс защиты", "" + g.v}, {"Держит пулю в голову", Math.round(Armor.reduce(g.v, w) * 100) + "%"}, w < .4f ? new String[]{"Целость", Math.round(w * 100) + "%", "!"} : new String[]{"Целость", Math.round(w * 100) + "%"}}; }
        if (g.hp == 0) return new String[][]{{"От заражения", g.v + "%"}}; int l = left(s);
        return new String[][]{{"От заражения", (l > 0 ? g.v : 0) + "%"}, l < g.hp * .2f ? new String[]{"Фильтр", l > 0 ? time(l) : "забит", "!"} : new String[]{"Фильтр", time(l)}};
    }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
        for (String[] q : info(s)) t.add(Component.literal(q[0] + ": " + q[1]).withStyle(q.length > 2 ? ChatFormatting.GOLD : ChatFormatting.GRAY));
        t.add(Component.literal("Вес " + String.valueOf(g.kg).replace('.', ',') + " кг. Ячейка «" + (g.mask() ? "Маска" : "Шлем") + "»" + (g.mask() && g.hp > 0 ? ". Фильтр меняется: возьми новый в руку и нажми ПКМ" : "")).withStyle(ChatFormatting.DARK_GRAY));
    }
}
