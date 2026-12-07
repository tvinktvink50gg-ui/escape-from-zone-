package ru.tvink.stalzone;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

import java.util.List;

public class ContamItem extends BlockItem {
    public ContamItem(ContamBlock b, Properties p) { super(b, p); }

    public Contam type() { return ((ContamBlock) getBlock()).type; }

    @Override
    public void appendHoverText(ItemStack s, Level l, List<Component> tip, TooltipFlag f) {
        tip.add(Component.literal("Невидимый очаг: " + type().title + ".").withStyle(ChatFormatting.GRAY));
        tip.add(Component.literal("Не мешает ставить блоки, сквозь него можно ходить.").withStyle(ChatFormatting.GRAY));
        tip.add(Component.literal("Виден только с этим предметом в руке.").withStyle(ChatFormatting.GRAY));
        tip.add(Component.literal("ПКМ по очагу — уровень 1 → 2 → 3 (сила и радиус).").withStyle(ChatFormatting.YELLOW));
    }
}
