package ru.tvink.stalinterior;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Накладка на стену: плинтус, карниз, пятна, розетки, трубы.
 * Стоит в воздушной клетке у стены; facing — в сторону комнаты (стена с противоположной стороны).
 */
public class Overlay extends HorizontalDirectionalBlock {
    public static final IntegerProperty V = IntegerProperty.create("v", 0, 7);
    private final VoxelShape[] shapes = new VoxelShape[4];
    private final boolean solid;
    final int variants;

    /** box — в координатах для facing=south (стена с севера, z=0); можно несколько коробок подряд по 6 чисел */
    public Overlay(Properties p, double[] box, boolean solid, int variants) {
        super(p);
        this.solid = solid; this.variants = variants;
        for (Direction d : Direction.Plane.HORIZONTAL) {
            VoxelShape sh = Shapes.empty();
            for (int i = 0; i + 5 < box.length; i += 6)
                sh = Shapes.or(sh, rot(new double[]{box[i], box[i + 1], box[i + 2], box[i + 3], box[i + 4], box[i + 5]}, d));
            shapes[d.get2DDataValue()] = sh;
        }
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.SOUTH).setValue(V, 0));
    }

    static VoxelShape rot(double[] b, Direction d) {
        double x0 = b[0], y0 = b[1], z0 = b[2], x1 = b[3], y1 = b[4], z1 = b[5];
        return switch (d) {
            case SOUTH -> Block.box(x0, y0, z0, x1, y1, z1);
            case NORTH -> Block.box(16 - x1, y0, 16 - z1, 16 - x0, y1, 16 - z0);
            case WEST -> Block.box(16 - z1, y0, x0, 16 - z0, y1, x1);
            default -> Block.box(z0, y0, 16 - x1, z1, y1, 16 - x0); // EAST
        };
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, V); }

    @Override public BlockState getStateForPlacement(BlockPlaceContext c) {
        Direction face = c.getClickedFace();
        Direction f = face.getAxis().isHorizontal() ? face : c.getHorizontalDirection().getOpposite();
        int v = variants > 1 ? c.getLevel().random.nextInt(variants) : 0;
        return defaultBlockState().setValue(FACING, f).setValue(V, v);
    }

    @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
        return shapes[s.getValue(FACING).get2DDataValue()];
    }

    @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
        return solid ? getShape(s, l, p, c) : Shapes.empty();
    }
}
