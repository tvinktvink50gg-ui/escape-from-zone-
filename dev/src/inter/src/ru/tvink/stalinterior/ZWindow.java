package ru.tvink.stalinterior;

import net.minecraft.core.BlockPos;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/** Старое деревянное окно (двойная рама), с решёткой или без. */
public class ZWindow extends HorizontalDirectionalBlock {
    final boolean bars;
    public ZWindow(Properties p, boolean bars) { super(p); this.bars = bars; }
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING); }
    @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection()); }
    VoxelShape sh(BlockState s) {
        VoxelShape r = box(0, 0, 4, 16, 16, 12);
        if (bars) r = Shapes.or(r, box(0, 0, 1.4, 16, 16, 4));
        return ZDoor.rot(r, s.getValue(FACING));
    }
    @Override public VoxelShape getShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return sh(s); }
    @Override public boolean propagatesSkylightDown(BlockState s, BlockGetter g, BlockPos p) { return true; }
    @Override public float getShadeBrightness(BlockState s, BlockGetter g, BlockPos p) { return 1f; }
}
