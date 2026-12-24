package ru.tvink.staldecor;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.core.BlockPos;

import java.util.List;

/** «Перестановщик декора»: взять поставленную вещь и поставить заново */
public final class Mover extends Item {
    Mover() { super(new Properties().stacksTo(1)); }
    public static Fine.Took held(ItemStack s) { return s.getItem() instanceof Mover && s.getTag() != null && s.getTag().contains("hold") ? Fine.Took.of(s.getTag().getCompound("hold")) : null; }
    @Override public Component getName(ItemStack s) { Fine.Took t = held(s); return Component.literal(t == null ? "Перестановщик декора" : "Перестановщик: " + t.stack().getHoverName().getString()); }
    @Override public boolean isFoil(ItemStack s) { return held(s) != null; }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> o, TooltipFlag f) { for (String q : new String[]{"ПКМ по вещи — взять, ещё ПКМ — поставить", "ЛКМ — убрать вещь; если она в руке — вернуть на место", "Работает с декорациями и 3D-мелочами"}) o.add(Component.literal(q).withStyle(ChatFormatting.GRAY)); hint(o); }
    @Override public InteractionResult useOn(UseOnContext c) { return InteractionResult.PASS; }
    @Override public boolean canAttackBlock(BlockState s, Level l, BlockPos p, Player u) { return false; }
    /** подсказка по управлению точной установкой */
    public static void hint(List<Component> o) { for (String q : new String[]{"V — точно или по сетке, B — закрепить призрак на месте", "Shift+колесо — поворот (с Alt мельче), Ctrl+колесо — высота", "Стрелки — сдвиг на 1/16 блока (с Shift — на 1/4), Home — сбросить", "Alt+колесо — другой вид, если он есть"}) o.add(Component.literal(q).withStyle(ChatFormatting.DARK_GRAY)); }
}
