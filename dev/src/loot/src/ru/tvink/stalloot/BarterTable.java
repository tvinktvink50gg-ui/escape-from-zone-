package ru.tvink.stalloot;

import net.minecraft.core.*;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.*;

/** Стол обмена: ПКМ — бартер со всеми торговцами */
public class BarterTable extends HorizontalDirectionalBlock {
    static final VoxelShape S = Block.box(0, 0, 0, 16, 14, 16);
    BarterTable() { super(Properties.copy(Blocks.OAK_PLANKS).noOcclusion()); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.SOUTH)); }
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING); }
    @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection().getOpposite()); }
    @Override public VoxelShape getShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return S; }
    @Override public InteractionResult use(BlockState s, Level l, BlockPos b, Player p, InteractionHand h, BlockHitResult r) { if (p instanceof ServerPlayer q) Barter.open(q, ""); return InteractionResult.sidedSuccess(l.isClientSide); }
}
