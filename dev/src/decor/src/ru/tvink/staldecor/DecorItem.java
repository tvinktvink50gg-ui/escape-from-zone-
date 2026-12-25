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

public final class DecorItem extends Item implements Fine {
    private static final java.util.Set<String> HANG = java.util.Set.of("carpet_wall"); private float[] box;
    public final StalDecor.Thing t;
    DecorItem(StalDecor.Thing t) { super(new Properties().stacksTo(64)); this.t = t; }
    @Override public Component getName(ItemStack s) { return Component.literal(t.ru()); }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> o, TooltipFlag f) { Mover.hint(o); }
    @Override public float[] box(ItemStack s) { if (box == null) { Geo.Mesh m = Geo.mesh(t.id()); box = new float[]{m.x0 * 16, m.y0 * 16, m.z0 * 16, m.x1 * 16, m.y1 * 16, m.z1 * 16}; } return box; }
    @Override public boolean hangs() { return HANG.contains(t.id()); }
    @Override public boolean put(net.minecraft.server.level.ServerLevel l, net.minecraft.server.level.ServerPlayer p, ItemStack s, int x, int y, int z, int yaw, int kind) {
        BlockPos o = BlockPos.containing(x / 16., y / 16., z / 16.); Geo.Key k = new Geo.Key(t.id(), Math.floorMod(Math.round(yaw / 2f), 72), x - o.getX() * 16 - 8, y - o.getY() * 16, z - o.getZ() * 16 - 8, bend(s));
        BlockPos at = l.getBlockState(o).canBeReplaced() ? o : null; double best = 1e9; if (at == null) for (long c : Geo.form(k).cells) { BlockPos q = o.offset(Geo.cx(c), Geo.cy(c), Geo.cz(c)); double d = q.distSqr(o); if (d < best && d < 36 && l.getBlockState(q).canBeReplaced()) { best = d; at = q; } }
        if (at == null) at = Fine.free(x, y, z, q -> l.getBlockState(q).canBeReplaced()); if (at == null) return false; BlockPos d = at.subtract(o); return DecorBlock.place(l, at, new Geo.Key(k.id(), k.yaw(), k.ox() - d.getX() * 16, k.oy() - d.getY() * 16, k.oz() - d.getZ() * 16, k.b()));
    }
    /** изгиб секции забора, снятой со склона */
    public static int bend(ItemStack s) { return s.getTag() == null ? 0 : s.getTag().getInt("bend"); }
    /** снять стоящую вещь */
    static Took take(net.minecraft.server.level.ServerLevel l, BlockPos p, Vec3 hit) { if (!(l.getBlockEntity(p) instanceof DecorBE d) || !StalDecor.ITEMS.containsKey(d.key.id())) return null; Geo.Key k = d.key; BlockPos o = d.main(); l.removeBlock(o.equals(p) || !(l.getBlockEntity(o) instanceof DecorBE) ? p : o, false); ItemStack s = new ItemStack(StalDecor.ITEMS.get(k.id()).get()); if (k.b() != 0) s.getOrCreateTag().putInt("bend", k.b()); return new Took(s, o.getX() * 16 + 8 + k.ox(), o.getY() * 16 + k.oy(), o.getZ() * 16 + 8 + k.oz(), k.yaw() * 2, 0); }
    /** где встанет вещь: клетка и поворот; turn: шаги по 5°, высота, точно */
    public static BlockPos at(Level l, BlockHitResult h) { BlockPos p = h.getBlockPos(); return l.getBlockState(p).canBeReplaced() ? p : p.relative(h.getDirection()); }
    public static Geo.Key key(String id, float yRot, BlockPos p, Vec3 hit, int[] turn) { int y = Math.floorMod(Math.round((180 - yRot) / 15) * 3 + turn[0], 72); boolean f = turn[2] > 0; return new Geo.Key(id, y, f ? cl((hit.x - p.getX() - .5) * 16) : 0, turn[1], f ? cl((hit.z - p.getZ() - .5) * 16) : 0); }
    private static int cl(double a) { return (int) Math.max(-8, Math.min(8, Math.round(a))); }
    @Override public InteractionResult useOn(UseOnContext c) {
        Player pl = c.getPlayer(); if (pl == null || !pl.getAbilities().instabuild) return InteractionResult.PASS; Level l = c.getLevel(); if (l.isClientSide) return InteractionResult.SUCCESS;
        BlockHitResult h = new BlockHitResult(c.getClickLocation(), c.getClickedFace(), c.getClickedPos(), c.isInside()); BlockPos p = at(l, h); return DecorBlock.place(l, p, key(t.id(), pl.getYRot(), p, c.getClickLocation(), StalDecor.TURN.getOrDefault(pl.getUUID(), new int[3]))) ? InteractionResult.CONSUME : InteractionResult.FAIL;
    }
}
