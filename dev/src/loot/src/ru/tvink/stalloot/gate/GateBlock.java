package ru.tvink.stalloot.gate;

import java.util.*;
import net.minecraft.core.*;
import net.minecraft.server.level.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.pathfinder.*;
import net.minecraft.world.phys.*;
import net.minecraft.world.phys.shapes.*;

/** Один блок на весь шлюз: рама и проём. Столкновения следуют за створкой, рисует всё GateRenderer от главного блока (низ проёма по центру) */
public class GateBlock extends HorizontalDirectionalBlock implements EntityBlock {
    public static final BooleanProperty OPEN = BlockStateProperties.OPEN; static final Map<Integer, VoxelShape> CACHE = new HashMap<>();
    GateBlock() { super(Properties.of().strength(-1, 3600000).noLootTable().noOcclusion().dynamicShape().sound(SoundType.NETHERITE_BLOCK).pushReaction(PushReaction.BLOCK).isRedstoneConductor((a, b, c) -> false).isSuffocating((a, b, c) -> false).isViewBlocking((a, b, c) -> false).isValidSpawn((a, b, c, d) -> false)); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.SOUTH).setValue(OPEN, false)); }
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, OPEN); }
    @Override public RenderShape getRenderShape(BlockState s) { return RenderShape.ENTITYBLOCK_ANIMATED; }
    @Override public BlockEntity newBlockEntity(BlockPos p, BlockState s) { return new GateBE(p, s); }
    @SuppressWarnings("unchecked") @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level l, BlockState s, BlockEntityType<T> t) { return t != Gates.GATE_BE.get() ? null : (a, b, c, e) -> ((GateBE) e).tick(); }
    @Override public int getLightBlock(BlockState s, BlockGetter g, BlockPos p) { return s.getValue(OPEN) ? 0 : 15; } @Override public boolean propagatesSkylightDown(BlockState s, BlockGetter g, BlockPos p) { return s.getValue(OPEN); }
    @Override public float getShadeBrightness(BlockState s, BlockGetter g, BlockPos p) { return 1; }

    static VoxelShape turn(double x0, double y0, double z0, double x1, double y1, double z1, Direction f) { x0 = Math.max(-.5, x0); x1 = Math.min(.5, x1); z0 = Math.max(-.5, z0); z1 = Math.min(.5, z1); if (x1 - x0 < .01) return Shapes.empty(); return switch (f) { case NORTH -> Shapes.box(.5 - x1, y0, .5 - z1, .5 - x0, y1, .5 - z0); case EAST -> Shapes.box(.5 + z0, y0, .5 - x1, .5 + z1, y1, .5 - x0); case WEST -> Shapes.box(.5 - z1, y0, .5 + x0, .5 - z0, y1, .5 + x1); default -> Shapes.box(.5 + x0, y0, .5 + z0, .5 + x1, y1, .5 + z1); }; }
    @Override public VoxelShape getShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) {
        if (!(g.getBlockEntity(p) instanceof GateBE e)) return Shapes.block(); GateBE m = e.core(); if (m == null || m.kind.solid(e.dx, e.dy)) return Shapes.block(); Direction f = s.getValue(FACING); if (m.kind == Gates.Kind.VAULT) return m.kind.pass(m.t) ? Shapes.empty() : CACHE.computeIfAbsent(f.get2DDataValue() + 100000, k -> turn(-.5, 0, -.26, .5, 1, .5, f));
        int q = Math.round(Math.min(m.kind.leaf(m.t), m.kind.w / 2f) * 32); if (q >= m.kind.w * 16 - 4) return Shapes.empty(); return CACHE.computeIfAbsent((e.dx + 8) * 4096 + q * 4 + f.get2DDataValue(), k -> { double o = q / 32.0 - e.dx, l = -q / 32.0 - e.dx; return Shapes.or(turn(o, 0, -.27, .5, 1, .27, f), turn(-.5, 0, -.27, l, 1, .27, f)); });
    }
    @Override public VoxelShape getVisualShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return Shapes.empty(); } @Override public VoxelShape getOcclusionShape(BlockState s, BlockGetter g, BlockPos p) { return Shapes.empty(); }
    @Override public boolean isPathfindable(BlockState s, BlockGetter g, BlockPos p, PathComputationType t) { return s.getValue(OPEN); } @Override public BlockPathTypes getBlockPathType(BlockState s, BlockGetter g, BlockPos p, net.minecraft.world.entity.Mob m) { return s.getValue(OPEN) ? BlockPathTypes.OPEN : BlockPathTypes.BLOCKED; }
    @Override public ItemStack getCloneItemStack(BlockState s, HitResult h, BlockGetter g, BlockPos p, Player q) { return g.getBlockEntity(p) instanceof GateBE e && e.core() != null ? new ItemStack(Gates.ITEM.get(e.core().kind).get()) : ItemStack.EMPTY; }

    @Override public InteractionResult use(BlockState s, Level l, BlockPos b, Player p, InteractionHand h, BlockHitResult r) { if (!p.isCreative() || !p.hasPermissions(2)) return InteractionResult.PASS; if (!l.isClientSide && l.getBlockEntity(b) instanceof GateBE e && e.core() != null) Press.edit((ServerPlayer) p, e.core(), null); return InteractionResult.sidedSuccess(l.isClientSide); }
    @Override public void onRemove(BlockState s, Level l, BlockPos b, BlockState n, boolean m) { if (!s.is(n.getBlock()) && !l.isClientSide && l.getBlockEntity(b) instanceof GateBE e) { BlockPos c = e.corePos(); GateBE k = e.core(); if (!GateItem.busy && k != null) GateItem.wipe(l, c, s.getValue(FACING), k.kind); } super.onRemove(s, l, b, n, m); }
    @Override public void neighborChanged(BlockState s, Level l, BlockPos p, Block b, BlockPos q, boolean m) { if (!l.isClientSide && l.getBlockEntity(p) instanceof GateBE e && e.core() != null && !(b instanceof GateBlock)) e.core().power(l.hasNeighborSignal(p), p); }
}
