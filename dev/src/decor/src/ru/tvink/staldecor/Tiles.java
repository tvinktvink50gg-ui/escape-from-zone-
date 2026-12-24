package ru.tvink.staldecor;

import net.minecraft.core.*;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.shapes.*;

/** Простые блоки: стены, полы, пласты карьера, решётка, перила, рельсы. */
final class Tiles {
    private Tiles() {}
    static Block make(String kind, String snd) {
        SoundType s = switch (snd) { case "metal" -> SoundType.METAL; case "gravel" -> SoundType.GRAVEL; case "sand" -> SoundType.SAND; case "wood" -> SoundType.WOOD; default -> SoundType.STONE; }; BlockBehaviour.Properties p = BlockBehaviour.Properties.of().strength(2.5f, 1200).sound(s).noLootTable();
        return switch (kind) { case "grate" -> new Grate(p.noOcclusion()); case "rail" -> new IronBarsBlock(p.noOcclusion()) {}; case "track" -> new Track(p.noOcclusion()); default -> new Block(p); };
    }
    static final class Grate extends Block {
        private static final VoxelShape S = Block.box(0, 14, 0, 16, 16, 16); Grate(Properties p) { super(p); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return S; } @Override public boolean propagatesSkylightDown(BlockState s, BlockGetter l, BlockPos p) { return true; }
        @Override public boolean skipRendering(BlockState a, BlockState b, Direction d) { return b.is(this) && d.getAxis().isHorizontal() || super.skipRendering(a, b, d); }
    }
    static final class Track extends Block {
        static final EnumProperty<Direction.Axis> AXIS = BlockStateProperties.HORIZONTAL_AXIS; static final BooleanProperty RAIL = BooleanProperty.create("rail"); private static final VoxelShape S = Block.box(0, 0, 0, 16, 4, 16);
        Track(Properties p) { super(p); registerDefaultState(defaultBlockState().setValue(AXIS, Direction.Axis.Z).setValue(RAIL, false)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(AXIS, RAIL); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(AXIS, c.getHorizontalDirection().getAxis()).setValue(RAIL, !c.isSecondaryUseActive()); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return S; }
    }
}
