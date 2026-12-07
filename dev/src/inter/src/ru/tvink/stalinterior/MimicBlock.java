package ru.tvink.stalinterior;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

import java.util.List;

/**
 * thin=true — тонкая стена: панель толщиной THICK пикселей, прижатая к стороне FACING клетки.
 * thin=false — сдвинутый декор: исходный блок, смещённый на (ox,oy,oz) пикселей.
 */
public class MimicBlock extends Block implements EntityBlock {
    public static final DirectionProperty FACING = BlockStateProperties.FACING;
    public static final IntegerProperty THICK = IntegerProperty.create("thick", 1, 15);
    /** 0 панель, 1 угол (Г-образно: FACING + соседняя сторона), 2 столбик в углу */
    public static final IntegerProperty SHAPE = IntegerProperty.create("shape", 0, 2);
    /** вторая сторона угла: false — по часовой от FACING, true — против */
    public static final net.minecraft.world.level.block.state.properties.BooleanProperty CCW = net.minecraft.world.level.block.state.properties.BooleanProperty.create("ccw");
    public final boolean thin;

    public MimicBlock(Properties p, boolean thin) {
        super(p); this.thin = thin;
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(THICK, 4).setValue(SHAPE, 0).setValue(CCW, false));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, THICK, SHAPE, CCW); }
    @Override public BlockEntity newBlockEntity(BlockPos p, BlockState s) { return new MimicBE(p, s); }

    public static VoxelShape panel(Direction f, int t) {
        return switch (f) {
            case NORTH -> Block.box(0, 0, 0, 16, 16, t);
            case SOUTH -> Block.box(0, 0, 16 - t, 16, 16, 16);
            case WEST -> Block.box(0, 0, 0, t, 16, 16);
            case EAST -> Block.box(16 - t, 0, 0, 16, 16, 16);
            case DOWN -> Block.box(0, 0, 0, 16, t, 16);
            default -> Block.box(0, 16 - t, 0, 16, 16, 16);
        };
    }

    public static Direction side(BlockState s) {
        Direction f = s.getValue(FACING);
        if (!f.getAxis().isHorizontal()) return null;
        return s.getValue(CCW) ? f.getCounterClockWise() : f.getClockWise();
    }

    public static VoxelShape thinShape(BlockState s) {
        Direction f = s.getValue(FACING); int t = s.getValue(THICK); int sh = s.getValue(SHAPE);
        Direction d2 = side(s);
        if (sh == 0 || d2 == null) return panel(f, t);
        if (sh == 1) return Shapes.or(panel(f, t), panel(d2, t));
        return Shapes.join(panel(f, t), panel(d2, t), net.minecraft.world.phys.shapes.BooleanOp.AND);
    }

    @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
        if (thin) return thinShape(s);
        if (l.getBlockEntity(p) instanceof MimicBE be) {
            VoxelShape sh = be.mimic.getShape(l, p, c);
            if (sh.isEmpty()) sh = Block.box(4, 0, 4, 12, 8, 12);
            VoxelShape m = xform(sh, be);
            VoxelShape clip = Shapes.join(m, Shapes.block(), net.minecraft.world.phys.shapes.BooleanOp.AND);
            return clip.isEmpty() ? Block.box(6, 6, 6, 10, 10, 10) : clip;
        }
        return Shapes.block();
    }

    /** растянуть по высоте вокруг опоры и сдвинуть */
    static VoxelShape xform(VoxelShape sh, MimicBE be) {
        if (Math.abs(be.sy - 1f) < 1e-4) return sh.move(be.ox / 16.0, be.oy / 16.0, be.oz / 16.0);
        double piv = be.py == MimicBE.AUTO ? sh.min(Direction.Axis.Y) : be.py / 16.0;
        VoxelShape r = Shapes.empty();
        for (net.minecraft.world.phys.AABB a : sh.toAabbs())
            r = Shapes.or(r, Shapes.create(new net.minecraft.world.phys.AABB(a.minX + be.ox / 16.0, piv + (a.minY - piv) * be.sy + be.oy / 16.0, a.minZ + be.oz / 16.0,
                    a.maxX + be.ox / 16.0, piv + (a.maxY - piv) * be.sy + be.oy / 16.0, a.maxZ + be.oz / 16.0)));
        return r;
    }

    /** вторая половина двери/высокого блока, если она тоже обёрнута */
    public static BlockPos partner(net.minecraft.world.level.BlockGetter l, BlockPos p, BlockState m) {
        if (!m.hasProperty(BlockStateProperties.DOUBLE_BLOCK_HALF)) return null;
        BlockPos q = m.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF) == net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER ? p.above() : p.below();
        return mimicOf(l, q).getBlock() == m.getBlock() ? q : null;
    }

    /** клик по сдвинутому декору — передать исходному блоку (двери открываются, кнопки жмутся и т.д.) */
    @Override public net.minecraft.world.InteractionResult use(BlockState s, net.minecraft.world.level.Level lv, BlockPos p, net.minecraft.world.entity.player.Player pl,
                                                                net.minecraft.world.InteractionHand h, net.minecraft.world.phys.BlockHitResult hit) {
        if (thin) return net.minecraft.world.InteractionResult.PASS;
        net.minecraft.world.item.Item it = pl.getItemInHand(h).getItem();
        if (it instanceof Tools.Mover || it instanceof Tools.Stretcher || it instanceof Tools.WallCutter || it instanceof Finisher)
            return net.minecraft.world.InteractionResult.PASS;
        if (!(lv.getBlockEntity(p) instanceof MimicBE be0)) return net.minecraft.world.InteractionResult.PASS;
        if (lv.isClientSide) return net.minecraft.world.InteractionResult.SUCCESS;
        java.util.List<BlockPos> ps = new java.util.ArrayList<>(); ps.add(p);
        BlockPos q = partner(lv, p, be0.mimic); if (q != null && lv.getBlockState(q).getBlock() == this) ps.add(q);
        java.util.List<int[]> saved = new java.util.ArrayList<>();
        java.util.List<Float> sc = new java.util.ArrayList<>();
        for (BlockPos x : ps) {
            MimicBE b = (MimicBE) lv.getBlockEntity(x);
            saved.add(new int[]{b.ox, b.oy, b.oz, b.py}); sc.add(b.sy);
            lv.setBlock(x, b.mimic, 18);
        }
        net.minecraft.world.InteractionResult r;
        try { r = lv.getBlockState(p).use(lv, pl, h, hit); }
        finally {
            for (int i = 0; i < ps.size(); i++) {
                BlockPos x = ps.get(i); BlockState now = lv.getBlockState(x);
                if (now.isAir() || now.getBlock() instanceof MimicBlock || lv.getBlockEntity(x) != null) continue;
                int[] o = saved.get(i);
                lv.setBlock(x, defaultBlockState(), 18);
                if (lv.getBlockEntity(x) instanceof MimicBE b) b.set(now, o[0], o[1], o[2], sc.get(i), o[3]);
            }
        }
        return r;
    }

    /** сломал одну половину сдвинутой двери — убрать и вторую */
    @Override public void playerWillDestroy(net.minecraft.world.level.Level lv, BlockPos p, BlockState s, net.minecraft.world.entity.player.Player pl) {
        if (!thin && !lv.isClientSide && lv.getBlockEntity(p) instanceof MimicBE be) {
            BlockPos q = partner(lv, p, be.mimic);
            if (q != null && lv.getBlockState(q).getBlock() == this) lv.setBlock(q, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 35);
        }
        super.playerWillDestroy(lv, p, s, pl);
    }

    @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
        if (thin) return getShape(s, l, p, c);
        if (l.getBlockEntity(p) instanceof MimicBE be && be.mimic.getCollisionShape(l, p, c).isEmpty()) return Shapes.empty();
        return getShape(s, l, p, c);
    }

    @Override public boolean useShapeForLightOcclusion(BlockState s) { return true; }

    @Override public List<ItemStack> getDrops(BlockState s, LootParams.Builder b) {
        if (b.getOptionalParameter(LootContextParams.BLOCK_ENTITY) instanceof MimicBE be && !be.mimic.isAir())
            return List.of(new ItemStack(be.mimic.getBlock()));
        return List.of();
    }

    /** что сейчас изображает блок */
    public static BlockState mimicOf(BlockGetter l, BlockPos p) {
        return l.getBlockEntity(p) instanceof MimicBE be ? be.mimic : l.getBlockState(p);
    }
}
