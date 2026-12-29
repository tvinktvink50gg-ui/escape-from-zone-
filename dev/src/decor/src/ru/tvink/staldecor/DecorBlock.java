package ru.tvink.staldecor;

import net.minecraft.core.BlockPos;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.shapes.*;

import java.util.*;

/** Одна клетка вещи. Все клетки знают, чьи они; ломается любая — исчезает вся вещь. */
public final class DecorBlock extends BaseEntityBlock {
    public static final IntegerProperty LIGHT = IntegerProperty.create("light", 0, 15); private static boolean busy;
    DecorBlock(Properties p) { super(p); registerDefaultState(defaultBlockState().setValue(LIGHT, 0)); }
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(LIGHT); }
    @Override public BlockEntity newBlockEntity(BlockPos p, BlockState s) { return new DecorBE(p, s); }
    @Override public RenderShape getRenderShape(BlockState s) { return RenderShape.MODEL; }
    @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return l.getBlockEntity(p) instanceof DecorBE d ? d.shape() : Shapes.empty(); }
    @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return l.getBlockEntity(p) instanceof DecorBE d && !d.soft() ? d.shape() : Shapes.empty(); }
    @Override public VoxelShape getVisualShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return Shapes.empty(); }
    @Override public VoxelShape getOcclusionShape(BlockState s, BlockGetter l, BlockPos p) { return Shapes.empty(); }
    @Override public boolean propagatesSkylightDown(BlockState s, BlockGetter l, BlockPos p) { return true; }
    @Override public int getLightBlock(BlockState s, BlockGetter l, BlockPos p) { return 0; }
    @Override public float getShadeBrightness(BlockState s, BlockGetter l, BlockPos p) { return 1; }
    @Override public boolean isPathfindable(BlockState s, BlockGetter l, BlockPos p, PathComputationType t) { return l.getBlockEntity(p) instanceof DecorBE d && d.soft(); }
    @Override public net.minecraft.world.level.pathfinder.BlockPathTypes getBlockPathType(BlockState s, BlockGetter l, BlockPos p, net.minecraft.world.entity.Mob m) { return l.getBlockEntity(p) instanceof DecorBE d && !d.soft() ? Walk.type(l, p, d.shape()) : net.minecraft.world.level.pathfinder.BlockPathTypes.OPEN; }
    /** спрашивают на каждую грань при сборке чанка — не считать ради этого хитбокс */
    @Override public boolean isCollisionShapeFullBlock(BlockState s, BlockGetter l, BlockPos p) { return false; }
    @Override public PushReaction getPistonPushReaction(BlockState s) { return PushReaction.BLOCK; }
    @Override public ItemStack getCloneItemStack(BlockState s, HitResult h, BlockGetter l, BlockPos p, net.minecraft.world.entity.player.Player u) { return l.getBlockEntity(p) instanceof DecorBE d && StalDecor.ITEMS.containsKey(d.key.id()) ? new ItemStack(StalDecor.ITEMS.get(d.key.id()).get()) : ItemStack.EMPTY; }
    @Override public void onRemove(BlockState s, Level l, BlockPos p, BlockState n, boolean m) {
        if (!s.is(n.getBlock()) && !busy && !l.isClientSide && l.getBlockEntity(p) instanceof DecorBE d) { busy = true; try { BlockPos o = d.main(); for (long c : Geo.form(d.key).cells) { BlockPos q = o.offset(Geo.cx(c), Geo.cy(c), Geo.cz(c)); if (!q.equals(p) && l.getBlockEntity(q) instanceof DecorBE e && e.key.equals(d.key) && e.main().equals(o)) l.setBlock(q, Blocks.AIR.defaultBlockState(), 3); } if (!o.equals(p) && l.getBlockEntity(o) instanceof DecorBE e && e.key.equals(d.key)) l.setBlock(o, Blocks.AIR.defaultBlockState(), 3); } finally { busy = false; } } super.onRemove(s, l, p, n, m);
    }
    /** поставить вещь; занятые клетки пропускаются, их рисует главная */
    public static boolean place(LevelAccessor l, BlockPos at, Geo.Key k) {
        StalDecor.Thing t = StalDecor.ALL.get(k.id()); if (t == null || !l.getBlockState(at).canBeReplaced()) return false; BlockState st = StalDecor.BLOCK.get().defaultBlockState(); List<Long> miss = new ArrayList<>(); Geo.Form f = Geo.form(k); boolean lit = false;
        for (long c : f.cells) { BlockPos p = at.offset(Geo.cx(c), Geo.cy(c), Geo.cz(c)); if (p.equals(at)) continue; if (l.isOutsideBuildHeight(p) || !l.getBlockState(p).canBeReplaced()) { miss.add(c); continue; } boolean on = t.light() > 0 && Geo.cy(c) == (int) Math.floor((Geo.mesh(k.id()).y1 + k.oy() / 16f) - .05); lit |= on; l.setBlock(p, on ? st.setValue(LIGHT, t.light()) : st, 2 | 16); if (l.getBlockEntity(p) instanceof DecorBE d) d.set(k, Geo.cx(c), Geo.cy(c), Geo.cz(c), null); }
        l.setBlock(at, t.light() > 0 && !lit ? st.setValue(LIGHT, t.light()) : st, 2 | 16); if (l.getBlockEntity(at) instanceof DecorBE d) d.set(k, 0, 0, 0, miss.stream().mapToLong(Long::longValue).toArray()); return true;
    }
}
