package ru.tvink.stalarmor;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import ru.stalker.stalinv.Packs;
import ru.stalker.stalinv.Sized;
import ru.stalker.stalinv.Weights;

import java.util.List;

/** Рюкзак: ячейка «Рюкзак», пока надет — даёт свои клетки; снятый хранит вещи внутри. */
public final class BagItem extends Item implements Sized {
    /** look — картинка и вид на спине, store — клетки внутри, cells — сколько места занимает снятый, carry — запас груза, кг */
    public record Bag(String id, String look, String geo, String name, String store, int[] cells, double kg, double carry) {}
    public final Bag b;
    public BagItem(Bag b) { super(new Properties().stacksTo(1)); this.b = b; }
    @Override public Component getName(ItemStack s) { return Component.literal(b.name); }
    @Override public int[] cells() { return b.cells; }
    @Override public float fit() { return Math.min(b.cells[0], b.cells[1]) * .99f; }
    @Override public double carry() { return b.carry; }
    @Override public double kg() { return b.kg; }
    @Override public String slot() { return "pack"; }
    @Override public String store() { return b.store; }
    private String room() { String[] q = Packs.store(new ItemStack(this)).split("x"); return q[0] + " × " + q[1]; }
    @Override public String[][] info(ItemStack s) { return new String[][]{{"Клеток внутри", room()}, {"Добавляет груза", "+" + Weights.fmt(b.carry) + " кг"}}; }
    @Override public boolean isEnchantable(ItemStack s) { return false; }
    @Override public boolean canFitInsideContainerItems() { return false; }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
        t.add(Component.literal("Внутри " + room() + " клеток, нести можно на " + Weights.fmt(b.carry) + " кг больше").withStyle(ChatFormatting.GRAY));
        if (Packs.filled(s)) { List<ItemStack> in = Packs.inside(s); t.add(Component.literal("Собран, вещей внутри: " + in.size()).withStyle(ChatFormatting.GOLD)); for (int i = 0; i < Math.min(6, in.size()); i++) t.add(Component.literal(" · " + in.get(i).getHoverName().getString() + (in.get(i).getCount() > 1 ? " ×" + in.get(i).getCount() : "")).withStyle(ChatFormatting.GRAY)); if (in.size() > 6) t.add(Component.literal(" · и ещё " + (in.size() - 6)).withStyle(ChatFormatting.DARK_GRAY)); }
        t.add(Component.literal("Снимешь рюкзак — вещи останутся внутри").withStyle(ChatFormatting.DARK_GRAY));
    }
}
