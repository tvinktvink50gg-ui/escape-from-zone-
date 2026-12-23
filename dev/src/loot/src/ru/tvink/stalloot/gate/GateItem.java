package ru.tvink.stalloot.gate;

import java.util.*;
import net.minecraft.core.*;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;

/** Ставит шлюз целиком. ПКМ — если место свободно, Shift+ПКМ — заменить мешающие блоки */
public class GateItem extends Item {
    public final Gates.Kind kind; static boolean busy; GateItem(Gates.Kind k) { super(new Properties().stacksTo(1)); kind = k; }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) { for (String q : new String[]{"Проём " + kind.w + "×" + kind.h + ", с рамой " + (kind.w + 2) + "×" + (kind.h + 1) + ", толщина 1", "ПКМ по стене — встроить в стену, по полу — лицом к себе", "Shift+ПКМ — заменить мешающие блоки", "Рядом поставь «Пульт шлюза» — привяжется сам"}) t.add(Component.literal(q).withStyle(net.minecraft.ChatFormatting.GRAY)); }
    /** нажали на стену — встаёт в стену вровень с полом, на пол — на пол */
    public static BlockPos base(Level l, BlockPos hit, Direction f) { if (l.getBlockState(hit).canBeReplaced()) return hit; if (!f.getAxis().isHorizontal()) return hit.relative(f); BlockPos p = hit.relative(f); for (int i = 0; i < 8 && l.getBlockState(p.below()).canBeReplaced(); i++) p = p.below(); return p.relative(f.getOpposite()); }
    public static Direction face(Player p, Direction hit) { return hit.getAxis().isHorizontal() ? hit : p.getDirection().getOpposite(); }
    public static List<BlockPos> blocked(Level l, BlockPos c, Direction f, Gates.Kind k) { List<BlockPos> o = new ArrayList<>(); for (int x = -k.w / 2 - 1; x <= k.w / 2 + 1; x++) for (int y = 0; y <= k.h; y++) { BlockPos p = Gates.at(c, f, x, y); if (!l.getBlockState(p).canBeReplaced()) o.add(p); } return o; }
    @Override public InteractionResult useOn(UseOnContext x) {
        Player p = x.getPlayer(); Level l = x.getLevel(); if (p == null) return InteractionResult.FAIL; if (!p.isCreative()) { if (!l.isClientSide) p.displayClientMessage(Component.literal("Ставится в творческом режиме"), true); return InteractionResult.FAIL; } Direction f = face(p, x.getClickedFace()); BlockPos c = base(l, x.getClickedPos(), x.getClickedFace()); List<BlockPos> bad = blocked(l, c, f, kind); if (l.isClientSide) return InteractionResult.SUCCESS;
        if (!bad.isEmpty() && !p.isShiftKeyDown()) { p.displayClientMessage(Component.literal("§eМешают блоки: " + bad.size() + ". Shift+ПКМ — заменить их"), true); return InteractionResult.FAIL; }
        busy = true; try { for (int dx = -kind.w / 2 - 1; dx <= kind.w / 2 + 1; dx++) for (int dy = 0; dy <= kind.h; dy++) { BlockPos q = Gates.at(c, f, dx, dy); l.setBlock(q, Gates.GATE.get().defaultBlockState().setValue(HorizontalDirectionalBlock.FACING, f), 2 | 16); if (l.getBlockEntity(q) instanceof GateBE e) { e.dx = dx; e.dy = dy; e.kind = kind; e.sync(); } } } finally { busy = false; }
        l.playSound(null, c, Gates.snd("gate_stop"), net.minecraft.sounds.SoundSource.BLOCKS, .6f, 1.2f); p.displayClientMessage(Component.literal("Шлюз стоит. Поставь рядом «Пульт шлюза»; ПКМ по шлюзу — настройки"), true); return InteractionResult.CONSUME;
    }
    static void wipe(Level l, BlockPos c, Direction f, Gates.Kind k) { busy = true; try { for (int x = -k.w / 2 - 1; x <= k.w / 2 + 1; x++) for (int y = 0; y <= k.h; y++) { BlockPos p = Gates.at(c, f, x, y); BlockState s = l.getBlockState(p); if (s.getBlock() instanceof GateBlock) l.setBlock(p, Blocks.AIR.defaultBlockState(), 2 | 16); } } finally { busy = false; } }
}
