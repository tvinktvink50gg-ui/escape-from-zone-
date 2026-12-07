package ru.tvink.stalinterior;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

import java.util.List;

/**
 * Межкомнатная дверь высотой 2.5 блока. Коробка — обычная модель, полотно рисуется отдельно и поворачивается анимацией.
 * Открытие не меняет блок, поэтому мир вокруг не перестраивается — нет лагов.
 */
public class ZDoor extends HorizontalDirectionalBlock implements EntityBlock {
    public static final IntegerProperty PART = IntegerProperty.create("part", 0, 2);
    public static final BooleanProperty RIGHT = BooleanProperty.create("right");
    /** боковой столбец широкой (1.5 блока) двери */
    public static final BooleanProperty SIDE = BooleanProperty.create("side");
    public static boolean wide(String v) { return v.equals("podezd_metal") || v.equals("podezd_wood"); }
    /** ширина полотна в пикселях (без неподвижной створки) */
    public static float width(String v) { return v.equals("podezd_metal") ? 16 : wide(v) ? 24 : 16; }
    public static Direction sideDir(BlockState s) { Direction cw = s.getValue(FACING).getClockWise(); return s.getValue(RIGHT) ? cw.getOpposite() : cw; }
    public final String variant;
    public static boolean metal(String v) { return v.equals("steel") || v.equals("basement") || v.equals("podezd_metal"); }
    /** толщина полотна в пикселях */
    public static float thick(String v) { return switch (v) { case "steel", "basement" -> 2.5f; case "dermatin", "podezd", "podezd_metal" -> 2f; case "podezd_wood" -> 1.75f; default -> 1.5f; }; }

    public ZDoor(Properties p, String variant) {
        super(p);
        this.variant = variant;
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(PART, 0).setValue(RIGHT, false).setValue(SIDE, false));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, PART, RIGHT, SIDE); }

    @Override public BlockState getStateForPlacement(BlockPlaceContext c) {
        BlockPos p = c.getClickedPos(); Level lv = c.getLevel();
        if (p.getY() + 2 >= lv.getMaxBuildHeight()) return null;
        if (!lv.getBlockState(p.above()).canBeReplaced(c)) return null;
        Direction f = c.getHorizontalDirection();
        Vec3 h = c.getClickLocation();
        Direction cw = f.getClockWise();
        double side = (h.x - p.getX() - 0.5) * cw.getStepX() + (h.z - p.getZ() - 0.5) * cw.getStepZ();
        BlockState st = defaultBlockState().setValue(FACING, f).setValue(RIGHT, side > 0);
        if (wide(variant)) {
            Direction sd = sideDir(st);
            if (!lv.getBlockState(p.relative(sd)).canBeReplaced(c) || !lv.getBlockState(p.relative(sd).above()).canBeReplaced(c)) return null;
        }
        return st;
    }

    @Override public void setPlacedBy(Level lv, BlockPos p, BlockState s, LivingEntity e, ItemStack st) {
        lv.setBlock(p.above(), s.setValue(PART, 1), 3);
        if (wide(variant)) {
            BlockPos q = p.relative(sideDir(s));
            lv.setBlock(q, s.setValue(SIDE, true), 3); lv.setBlock(q.above(), s.setValue(SIDE, true).setValue(PART, 1), 3);
        }
    }

    static BlockPos base(BlockPos p, BlockState s) {
        BlockPos b = p.below(s.getValue(PART));
        return s.getValue(SIDE) ? b.relative(sideDir(s).getOpposite()) : b;
    }

    @Override public BlockState updateShape(BlockState s, Direction d, BlockState n, LevelAccessor lv, BlockPos p, BlockPos np) {
        int part = s.getValue(PART);
        if (s.getValue(SIDE) && d == sideDir(s).getOpposite() && n.getBlock() != this) return Blocks.AIR.defaultBlockState();
        if (d == Direction.UP && part == 0 && n.getBlock() != this) return Blocks.AIR.defaultBlockState();
        if (d == Direction.DOWN && part > 0 && n.getBlock() != this) return Blocks.AIR.defaultBlockState();
        return s;
    }

    @Override public void playerWillDestroy(Level lv, BlockPos p, BlockState s, Player pl) {
        if (!lv.isClientSide) {
            BlockPos b = base(p, s); BlockPos sb = b.relative(sideDir(s));
            for (int i = 0; i < 3; i++) for (BlockPos q : new BlockPos[]{b.above(i), sb.above(i)}) {
                BlockState o = lv.getBlockState(q);
                if (!q.equals(p) && o.getBlock() == this && base(q, o).equals(b)) lv.setBlock(q, Blocks.AIR.defaultBlockState(), 35);
            }
        }
        super.playerWillDestroy(lv, p, s, pl);
    }

    @Override public List<ItemStack> getDrops(BlockState s, net.minecraft.world.level.storage.loot.LootParams.Builder b) { return List.of(new ItemStack(this)); }

    @Override public InteractionResult use(BlockState s, Level lv, BlockPos p, Player pl, InteractionHand h, BlockHitResult hit) {
        if (lv.getBlockEntity(base(p, s)) instanceof ZDoorBE be) {
            // ПКМ блоком в руке — вставка над дверью из этого блока (тем же блоком ещё раз — убрать)
            net.minecraft.world.item.ItemStack held = pl.getItemInHand(h);
            if (held.getItem() instanceof net.minecraft.world.item.BlockItem bi && !(bi.getBlock() instanceof ZDoor)) {
                if (!lv.isClientSide) {
                    BlockState st = bi.getBlock().defaultBlockState();
                    boolean clear = be.top != null && be.top.getBlock() == st.getBlock();
                    be.setTop(clear ? null : st);
                    pl.displayClientMessage(net.minecraft.network.chat.Component.literal(clear ? "Вставка над дверью убрана" : "Вставка над дверью: " + st.getBlock().getName().getString()), true);
                }
                return InteractionResult.sidedSuccess(lv.isClientSide);
            }
            if (!lv.isClientSide) be.toggle();
            return InteractionResult.sidedSuccess(lv.isClientSide);
        }
        return InteractionResult.PASS;
    }

    static boolean open(BlockGetter g, BlockPos p, BlockState s) {
        return g.getBlockEntity(base(p, s)) instanceof ZDoorBE be && be.open;
    }

    /** формы в системе «смотрит на север», затем поворот */
    static VoxelShape shape(BlockState s, boolean open, boolean withFrame) {
        int part = s.getValue(PART);
        if (part == 2) return Shapes.empty();   // верх рисуется из части 1, блок над дверью свободен
        double h = 16;
        boolean right = s.getValue(RIGHT);
        String v = ((ZDoor) s.getBlock()).variant;
        double t = thick(v), z0 = 8 - t / 2;
        VoxelShape r;
        if (s.getValue(SIDE)) {
            // продолжение полотна (или неподвижная створка) на 8 px в соседнем блоке
            if (open && !v.equals("podezd_metal")) return Shapes.empty();
            r = right ? box(8, 0, z0, 16, h, z0 + t) : box(0, 0, z0, 8, h, z0 + t);
        } else if (!open) r = box(0, 0, z0, 16, h, z0 + t);
        else r = right ? box(16 - t, 0, 0, 16, h, z0) : box(0, 0, 0, t, h, z0);
        return rot(r, s.getValue(FACING));
    }

    static VoxelShape rot(VoxelShape sh, Direction f) {
        if (f == Direction.NORTH) return sh;
        VoxelShape[] out = {Shapes.empty()};
        sh.forAllBoxes((x0, y0, z0, x1, y1, z1) -> {
            double ax, az, bx, bz;
            switch (f) {
                case EAST -> { ax = 1 - z0; bx = 1 - z1; az = x0; bz = x1; }
                case SOUTH -> { ax = 1 - x0; bx = 1 - x1; az = 1 - z0; bz = 1 - z1; }
                default -> { ax = z0; bx = z1; az = 1 - x0; bz = 1 - x1; }
            }
            out[0] = Shapes.or(out[0], Shapes.box(Math.min(ax, bx), y0, Math.min(az, bz), Math.max(ax, bx), y1, Math.max(az, bz)));
        });
        return out[0];
    }

    @Override public VoxelShape getShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return withFiller(s, g, p, shape(s, open(g, p, s), true)); }
    @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return withFiller(s, g, p, shape(s, open(g, p, s), true)); }

    /** Широкая дверь: свободная половина бокового блока закрывается «вставкой» из соседнего блока стены. */
    public static boolean filler(BlockState f) { return !f.isAir() && f.getRenderShape() == net.minecraft.world.level.block.RenderShape.MODEL && !(f.getBlock() instanceof ZDoor); }
    static VoxelShape withFiller(BlockState s, BlockGetter g, BlockPos p, VoxelShape r) {
        if (!s.hasProperty(SIDE) || !s.getValue(SIDE) || !filler(g.getBlockState(p.relative(sideDir(s))))) return r;
        return Shapes.or(r, rot(s.getValue(RIGHT) ? box(0, 0, 0, 8, 16, 16) : box(8, 0, 0, 16, 16, 16), s.getValue(FACING)));
    }
    @Override public VoxelShape getVisualShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return Shapes.empty(); }
    @Override public boolean canBeReplaced(BlockState s, BlockPlaceContext c) { return s.getValue(PART) == 2; }
    @Override public boolean propagatesSkylightDown(BlockState s, BlockGetter g, BlockPos p) { return true; }

    @Override public BlockEntity newBlockEntity(BlockPos p, BlockState s) { return s.getValue(PART) == 0 && !s.getValue(SIDE) ? new ZDoorBE(p, s) : null; }

    @SuppressWarnings("unchecked")
    @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level lv, BlockState s, BlockEntityType<T> t) {
        if (!lv.isClientSide || s.getValue(PART) != 0 || s.getValue(SIDE)) return null;
        return (l, p, st, be) -> { if (be instanceof ZDoorBE d) d.clientTick(); };
    }
}
