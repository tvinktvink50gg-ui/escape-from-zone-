package ru.tvink.staldecor;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.*;

import java.util.List;

public final class DecorItem extends Item {
    public final StalDecor.Thing t;
    DecorItem(StalDecor.Thing t) { super(new Properties().stacksTo(64)); this.t = t; }
    @Override public Component getName(ItemStack s) { return Component.literal(t.ru()); }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> o, TooltipFlag f) { o.add(Component.literal("Shift+колесо — повернуть, Ctrl+колесо — выше или ниже").withStyle(net.minecraft.ChatFormatting.GRAY)); o.add(Component.literal("Shift+ПКМ — точно в место прицела").withStyle(net.minecraft.ChatFormatting.GRAY)); }
    /** где встанет вещь: клетка и поворот; turn: шаги по 5°, высота, точно */
    public static BlockPos at(Level l, BlockHitResult h) { BlockPos p = h.getBlockPos(); return l.getBlockState(p).canBeReplaced() ? p : p.relative(h.getDirection()); }
    public static Geo.Key key(String id, float yRot, BlockPos p, Vec3 hit, int[] turn) { int y = Math.floorMod(Math.round((180 - yRot) / 15) * 3 + turn[0], 72); boolean f = turn[2] > 0; return new Geo.Key(id, y, f ? cl((hit.x - p.getX() - .5) * 16) : 0, turn[1], f ? cl((hit.z - p.getZ() - .5) * 16) : 0); }
    private static int cl(double a) { return (int) Math.max(-8, Math.min(8, Math.round(a))); }
    @Override public InteractionResult useOn(UseOnContext c) {
        Player pl = c.getPlayer(); if (pl == null || !pl.getAbilities().instabuild) return InteractionResult.PASS; Level l = c.getLevel(); if (l.isClientSide) return InteractionResult.SUCCESS;
        BlockHitResult h = new BlockHitResult(c.getClickLocation(), c.getClickedFace(), c.getClickedPos(), c.isInside()); BlockPos p = at(l, h); return DecorBlock.place(l, p, key(t.id(), pl.getYRot(), p, c.getClickLocation(), StalDecor.TURN.getOrDefault(pl.getUUID(), new int[3]))) ? InteractionResult.CONSUME : InteractionResult.FAIL;
    }
}
