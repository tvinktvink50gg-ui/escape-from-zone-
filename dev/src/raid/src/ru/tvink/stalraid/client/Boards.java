package ru.tvink.stalraid.client;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.*;
import ru.tvink.stalraid.*;

/** Доска объявлений больше своего блока: смотрим, наведён ли игрок на любую её часть */
final class Boards {
    private static final List<AABB> NEAR = new ArrayList<>(); private static int t; static boolean aim;
    static void tick(Minecraft mc) {
        if (mc.level == null) { NEAR.clear(); aim = false; return; }
        if (t++ % 8 == 0) { NEAR.clear(); BlockPos o = mc.player.blockPosition(); for (BlockPos p : BlockPos.betweenClosed(o.offset(-6, -3, -6), o.offset(6, 5, 6))) { BlockState s = mc.level.getBlockState(p); if (s.getBlock() instanceof StalRaid.Board) NEAR.add(box(p, s.getValue(HorizontalDirectionalBlock.FACING))); } }
        aim = false; if (NEAR.isEmpty() || mc.screen != null) return; Vec3 e = mc.player.getEyePosition(), z = e.add(mc.player.getViewVector(1).scale(4.5)); double hit = mc.hitResult == null || mc.hitResult.getType() == HitResult.Type.MISS ? 1e9 : mc.hitResult.getLocation().distanceTo(e) + (mc.hitResult instanceof EntityHitResult ? 0 : .2); for (AABB b : NEAR) { Optional<Vec3> v = b.clip(e, z); if (v.isPresent() && v.get().distanceTo(e) < hit) aim = true; }
    }
    private static AABB box(BlockPos p, Direction f) { double w = 1.21, y0 = p.getY() - .37, y1 = p.getY() + 1.4, d = .14, x = p.getX(), z = p.getZ(); return switch (f) { case NORTH -> new AABB(x + .5 - w, y0, z + 1 - d, x + .5 + w, y1, z + 1); case SOUTH -> new AABB(x + .5 - w, y0, z, x + .5 + w, y1, z + d); case WEST -> new AABB(x + 1 - d, y0, z + .5 - w, x + 1, y1, z + .5 + w); default -> new AABB(x, y0, z + .5 - w, x + d, y1, z + .5 + w); }; }
    static void open(Minecraft mc) { if (ClientData.raid == null) Net.send("poll", new CompoundTag()); mc.setScreen(new MapScreen()); }
    static boolean use(InteractionHand h) { Minecraft mc = Minecraft.getInstance(); if (!aim || mc.player.isShiftKeyDown() || Tool.held()) return false; if (h == InteractionHand.MAIN_HAND) open(mc); return true; }
    static void hud(GuiGraphics g, int W, int H) { if (!aim || Minecraft.getInstance().screen != null || ClientData.raid != null || Tool.held()) return; String s = "ПКМ — выбрать локацию"; int w = Gui.w(s, Gui.UI) + 14; g.fill(W / 2 - w / 2, H / 2 + 14, W / 2 + w / 2, H / 2 + 28, 0xB0101415); Gui.mid(g, s, W / 2, H / 2 + 17, Gui.TEXT, Gui.UI); }
}
