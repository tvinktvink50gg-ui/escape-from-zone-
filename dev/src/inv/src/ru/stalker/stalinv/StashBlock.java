package ru.stalker.stalinv;

import net.minecraft.core.*;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.*;

/** Личный склад: у каждого игрока свой, открывается с любого такого ящика */
public class StashBlock extends HorizontalDirectionalBlock {
    static final VoxelShape S = Block.box(0, 0, 1, 16, 14, 15), T = Block.box(1, 0, 0, 15, 14, 16);
    public StashBlock() { super(Properties.copy(Blocks.IRON_BLOCK).noOcclusion().strength(3).sound(SoundType.METAL)); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH)); }
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING); }
    @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection().getOpposite()); }
    @Override public VoxelShape getShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return s.getValue(FACING).getAxis() == Direction.Axis.Z ? S : T; }
    @Override public InteractionResult use(BlockState s, Level l, BlockPos b, Player p, InteractionHand h, BlockHitResult r) { if (p instanceof ServerPlayer q && Net2.stash(q)) l.playSound(null, b, SoundEvents.IRON_TRAPDOOR_OPEN, SoundSource.BLOCKS, .5f, .7f); return InteractionResult.sidedSuccess(l.isClientSide); }
}
