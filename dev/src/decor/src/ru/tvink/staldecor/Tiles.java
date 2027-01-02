package ru.tvink.staldecor;

import net.minecraft.core.*;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.shapes.*;

/** Простые блоки: стены, полы, пласты карьера, решётка, перила, рельсы. */
public final class Tiles {
    private Tiles() {}
    static Block make(String kind, String snd) {
        SoundType s = switch (snd) { case "metal" -> SoundType.METAL; case "gravel" -> SoundType.GRAVEL; case "sand" -> SoundType.SAND; case "wood" -> SoundType.WOOD; default -> SoundType.STONE; }; BlockBehaviour.Properties p = BlockBehaviour.Properties.of().strength(2.5f, 1200).sound(s).noLootTable();
        return switch (kind) { case "grate" -> new Grate(p.noOcclusion()); case "rail" -> new IronBarsBlock(p.noOcclusion()) {}; case "track" -> new Track(p.noOcclusion()); case "layer" -> new Layer(p.noOcclusion().dynamicShape()); case "road" -> new Road(p); default -> new Block(p); };
    }
    /** полотно дороги: рисунок на 4×4 блока и рваные края рисует RoadModel. Разметка: 1/2 — осевая вдоль Z/X, 3/4 — полоса «зебры», 5/6 — стоп-линия; белый краситель в творческом режиме перебирает её */
    public static final class Road extends Block {
        public static final IntegerProperty MARK = IntegerProperty.create("mark", 0, 6); Road(Properties p) { super(p); registerDefaultState(defaultBlockState().setValue(MARK, 0)); } @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(MARK); }
        @Override public net.minecraft.world.InteractionResult use(BlockState s, net.minecraft.world.level.Level l, BlockPos p, net.minecraft.world.entity.player.Player w, net.minecraft.world.InteractionHand h, net.minecraft.world.phys.BlockHitResult r) { if (!w.getAbilities().instabuild || !w.getItemInHand(h).is(net.minecraft.world.item.Items.WHITE_DYE)) return net.minecraft.world.InteractionResult.PASS; if (!l.isClientSide) l.setBlock(p, s.cycle(MARK), 3); return net.minecraft.world.InteractionResult.sidedSuccess(l.isClientSide); }
        @Override public BlockState rotate(BlockState s, Rotation r) { int m = s.getValue(MARK); return m == 0 || r == Rotation.NONE || r == Rotation.CLOCKWISE_180 ? s : s.setValue(MARK, (m - 1 ^ 1) + 1); }
    }
    static final class Grate extends Block {
        private static final VoxelShape S = Block.box(0, 14, 0, 16, 16, 16); Grate(Properties p) { super(p); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return S; } @Override public boolean propagatesSkylightDown(BlockState s, BlockGetter l, BlockPos p) { return true; }
        @Override public boolean skipRendering(BlockState a, BlockState b, Direction d) { return b.is(this) && d.getAxis().isHorizontal() || super.skipRendering(a, b, d); }
    }
    /** слой дороги 1…8 (по 1/8 блока): уклон без ступенек. Рукой — как снег: повторная установка поднимает на слой */
    public static final class Layer extends Block {
        public static final IntegerProperty N = BlockStateProperties.LAYERS; private static final VoxelShape[] S = new VoxelShape[9]; static { for (int i = 1; i < 9; i++) S[i] = Block.box(0, 0, 0, 16, i * 2, 16); }
        Layer(Properties p) { super(p); registerDefaultState(defaultBlockState().setValue(N, 1)); } @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(N); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return S[s.getValue(N)]; } @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return Soft.solid(l, p, s, S[s.getValue(N)]); } @Override public boolean useShapeForLightOcclusion(BlockState s) { return true; }
        @Override public boolean canBeReplaced(BlockState s, BlockPlaceContext c) { return c.getItemInHand().is(asItem()) && s.getValue(N) < 8 && (!c.replacingClickedOnBlock() || c.getClickedFace() == Direction.UP); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { BlockState s = c.getLevel().getBlockState(c.getClickedPos()); return s.is(this) ? s.setValue(N, Math.min(8, s.getValue(N) + 1)) : defaultBlockState(); }
        @Override public boolean skipRendering(BlockState a, BlockState b, Direction d) { return b.getBlock() instanceof Layer && (d.getAxis().isHorizontal() ? b.getValue(N) >= a.getValue(N) : d == Direction.DOWN && b.getValue(N) == 8) || super.skipRendering(a, b, d); }
    }
    static final class Track extends Block {
        static final EnumProperty<Direction.Axis> AXIS = BlockStateProperties.HORIZONTAL_AXIS; static final BooleanProperty RAIL = BooleanProperty.create("rail"); private static final VoxelShape S = Block.box(0, 0, 0, 16, 4, 16);
        Track(Properties p) { super(p); registerDefaultState(defaultBlockState().setValue(AXIS, Direction.Axis.Z).setValue(RAIL, false)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(AXIS, RAIL); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(AXIS, c.getHorizontalDirection().getAxis()).setValue(RAIL, !c.isSecondaryUseActive()); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return S; }
    }
}
