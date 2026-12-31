package ru.tvink.stalhouse;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

/** Дома Зоны: тонкие стены (3 px) со штукатуркой/обоями, окна, шифер и жесть 45°, конёк, потолок, половицы, мусор. */
@Mod("stalhouse")
public class StalHouse {
    static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, "stalhouse");
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalhouse");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalhouse");
    static final List<RegistryObject<Item>> ALL = new ArrayList<>();
    public static final BooleanProperty CORNER = BooleanProperty.create("corner");
    public static final BooleanProperty CEIL = BooleanProperty.create("ceil");
    public static final IntegerProperty END = IntegerProperty.create("end", 0, 2);   // торец крыши: 0 нет, 1 слева, 2 справа

    static BlockBehaviour.Properties wall() { return BlockBehaviour.Properties.of().strength(1.5F, 4F).sound(SoundType.STONE).noOcclusion(); }
    static BlockBehaviour.Properties wood() { return BlockBehaviour.Properties.of().strength(1.5F, 3F).sound(SoundType.WOOD).noOcclusion(); }

    static RegistryObject<Block> reg(String id, Supplier<Block> b) {
        RegistryObject<Block> r = BLOCKS.register(id, b);
        ALL.add(ITEMS.register(id, () -> new BlockItem(r.get(), new Item.Properties())));
        return r;
    }
    static {
        String[] IN = {"paper1", "paper2", "paper3", "white", "paint"};
        for (String o : new String[]{"white", "peel", "brick", "blue", "green", "yellow", "redbrick", "silicate"})
            for (String i : IN) reg("wall_" + o + "_" + i, () -> new Panel(wall()));
        for (String i : new String[]{"paper1", "paper2", "paper3", "white", "paint", "boards"}) reg("part_" + i, () -> new Part(wall()));
        for (String k : new String[]{"glass", "broken", "boarded", "empty"})
            for (String f : new String[]{"", "_blue", "_green"}) reg("window_" + k + f, () -> new Panel(wall()));
        reg("roof_slate", () -> new Roof(wall())); reg("roof_tin", () -> new Roof(BlockBehaviour.Properties.of().strength(2F, 4F).sound(SoundType.METAL).noOcclusion()));
        reg("roof_red", () -> new Roof(BlockBehaviour.Properties.of().strength(2F, 4F).sound(SoundType.METAL).noOcclusion()));
        reg("ridge_slate", () -> new Ridge(wall())); reg("ridge_tin", () -> new Ridge(wall())); reg("ridge_red", () -> new Ridge(wall()));
        for (String m : new String[]{"slate", "tin", "red"}) reg("roof_" + m + "_low", () -> new Slope(m.equals("slate") ? wall() : BlockBehaviour.Properties.of().strength(2F, 4F).sound(SoundType.METAL).noOcclusion()));
        reg("roof_bare_low", () -> new Slope(wood()));
        for (String f : new String[]{"", "_blue", "_green"}) { reg("veranda" + f + "_rail", () -> new Rail(wood())); reg("veranda" + f + "_post", () -> new Post(wood())); reg("veranda" + f + "_beam", () -> new Beam(wood())); }
        reg("deck", () -> new Block(BlockBehaviour.Properties.of().strength(1.5F, 3F).sound(SoundType.WOOD))); reg("ceiling_boards", () -> new Thin(wood(), Block.box(0, 14, 0, 16, 16, 16)));
        reg("ceiling_torn", () -> new Thin(wood(), Shapes.or(Block.box(2.2, 12.4, 0, 4.4, 16, 16), Block.box(10.4, 12.4, 0, 12.6, 16, 16))));
        reg("door_broken", () -> new DoorWreck(wood())); reg("door_fallen", () -> new Flat(wood().noCollission(), 2)); reg("hatch", () -> new Flat(wood().noCollission(), 1)); reg("hatch_torn", () -> new Flat(wood().noCollission(), 1));
        reg("chimney", () -> new Chimney(wall()));
        reg("ceiling", () -> new Thin(wood(), Block.box(0, 14, 0, 16, 16, 16)));
        reg("boards", () -> new Block(BlockBehaviour.Properties.of().strength(1.5F, 3F).sound(SoundType.WOOD)));
        reg("debris_plaster", () -> new Thin(BlockBehaviour.Properties.of().strength(0.2F).sound(SoundType.GRAVEL).noOcclusion().noCollission(), Block.box(0, 0, 0, 16, 1, 16)));
        reg("debris_paper", () -> new Thin(BlockBehaviour.Properties.of().strength(0.2F).sound(SoundType.WOOL).noOcclusion().noCollission(), Block.box(0, 0, 0, 16, 1, 16)));
    }

    static final RegistryObject<CreativeModeTab> TAB = TABS.register("blocks", () -> builder()
            .title(Component.translatable("itemGroup.stalhouse"))
            .icon(() -> new ItemStack(ALL.get(0).get()))
            .displayItems((pp, out) -> { for (RegistryObject<Item> r : ALL) out.accept(r.get()); })
            .build());
    static CreativeModeTab.Builder builder() {
        try { return (CreativeModeTab.Builder) CreativeModeTab.class.getMethod("builder").invoke(null); }
        catch (Exception e) { return CreativeModeTab.builder(CreativeModeTab.Row.TOP, 0); }
    }

    public StalHouse() {
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        BLOCKS.register(bus); ITEMS.register(bus); TABS.register(bus);
    }

    /** коробка в координатах «facing = north», повёрнутая к нужной стороне */
    static VoxelShape rot(Direction d, double x0, double y0, double z0, double x1, double y1, double z1) {
        return switch (d) {
            case NORTH -> Block.box(x0, y0, z0, x1, y1, z1);
            case SOUTH -> Block.box(16 - x1, y0, 16 - z1, 16 - x0, y1, 16 - z0);
            case WEST -> Block.box(z0, y0, 16 - x1, z1, y1, 16 - x0);
            default -> Block.box(16 - z1, y0, x0, 16 - z0, y1, x1);
        };
    }

    /** тонкая стена у стороны facing; corner — ещё одна у соседней стороны (против часовой); ceil — потолок в той же клетке */
    public static class Panel extends HorizontalDirectionalBlock {
        public Panel(Properties p) { super(p); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(CORNER, false).setValue(CEIL, false)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, CORNER, CEIL); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection()); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
            Direction d = s.getValue(FACING); VoxelShape v = rot(d, 0, 0, 0, 16, 16, 3);
            if (s.getValue(CORNER)) v = Shapes.or(v, rot(d, 0, 0, 0, 3, 16, 16));
            if (s.getValue(CEIL)) v = Shapes.or(v, Block.box(0, 14, 0, 16, 16, 16));
            return v;
        }
    }

    /** перегородка; ext — заходит в соседнюю клетку до наружной стены: 1 слева, 2 справа, 3 с обеих сторон */
    public static class Part extends Panel {
        static final IntegerProperty EXT = IntegerProperty.create("ext", 0, 3); private final java.util.Map<BlockState, VoxelShape> shapes = new java.util.concurrent.ConcurrentHashMap<>();
        public Part(Properties p) { super(p); registerDefaultState(defaultBlockState().setValue(EXT, 0)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { super.createBlockStateDefinition(b); b.add(EXT); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { int e = s.getValue(EXT); if (e == 0) return super.getShape(s, l, p, c); VoxelShape v = shapes.get(s); if (v == null) shapes.put(s, v = Shapes.or(super.getShape(s, l, p, c), rot(s.getValue(FACING), (e & 1) != 0 ? -13 : 0, 0, 0, (e & 2) != 0 ? 29 : 16, 16, 3))); return v; }
    }
    static final BooleanProperty POST = BooleanProperty.create("post"), FOOT = BooleanProperty.create("foot");
    /** части веранды стоят у стороны facing; столб — в её левом углу, там же, где сходятся стороны у corner */
    static abstract class Porch extends HorizontalDirectionalBlock {
        Porch(Properties p) { super(p); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection()); }
        static VoxelShape post(BlockState s) { return rot(s.getValue(FACING), .6, 0, .6, 3.4, 16, 3.4); }
    }
    public static class Rail extends Porch {
        public Rail(Properties p) { super(p); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(CORNER, false).setValue(POST, true)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, CORNER, POST); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { Direction d = s.getValue(FACING); VoxelShape v = rot(d, 0, 0, 1, 16, 14.7, 3); if (s.getValue(CORNER)) v = Shapes.or(v, rot(d, 1, 0, 0, 3, 14.7, 16)); return s.getValue(POST) ? Shapes.or(v, post(s)) : v; }
        @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { Direction d = s.getValue(FACING); VoxelShape v = rot(d, 0, 0, 1, 16, 20, 3); return s.getValue(CORNER) ? Shapes.or(v, rot(d, 1, 0, 0, 3, 20, 16)) : v; }
    }
    public static class Post extends Porch {
        public Post(Properties p) { super(p); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(FOOT, true)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, FOOT); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return super.getStateForPlacement(c).setValue(FOOT, !(c.getLevel().getBlockState(c.getClickedPos().below()).getBlock() instanceof Porch)); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return post(s); }
    }
    public static class Beam extends Porch {
        public Beam(Properties p) { super(p); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(CORNER, false).setValue(POST, true).setValue(CEIL, false)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, CORNER, POST, CEIL); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { Direction d = s.getValue(FACING); VoxelShape v = rot(d, 0, 8, .4, 16, 14, 3.6); if (s.getValue(CORNER)) v = Shapes.or(v, rot(d, .4, 8, 0, 3.6, 14, 16)); if (s.getValue(POST)) v = Shapes.or(v, post(s)); return s.getValue(CEIL) ? Shapes.or(v, Block.box(0, 14, 0, 16, 16, 16)) : v; }
    }
    /** выбитая дверь: коробка с обломками, пройти можно */
    public static class DoorWreck extends HorizontalDirectionalBlock {
        static final net.minecraft.world.level.block.state.properties.EnumProperty<net.minecraft.world.level.block.state.properties.DoubleBlockHalf> HALF = net.minecraft.world.level.block.state.properties.BlockStateProperties.DOUBLE_BLOCK_HALF;
        public DoorWreck(Properties p) { super(p); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(HALF, net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, HALF); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection()).setValue(HALF, c.getLevel().getBlockState(c.getClickedPos().below()).is(this) ? net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER : net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { Direction d = s.getValue(FACING); return Shapes.or(rot(d, 0, 0, 0, 1.6, 16, 3), rot(d, 14.4, 0, 0, 16, 16, 3)); }
    }
    /** лежит на полу, не мешает ходить */
    public static class Flat extends HorizontalDirectionalBlock {
        final int h;
        public Flat(Properties p, int h) { super(p); this.h = h; registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection()); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return Block.box(1, 0, 1, 15, h, 15); }
    }

    /** скат 45°: высокая сторона — facing; end — треугольник фронтона у левого/правого края */
    public static class Roof extends HorizontalDirectionalBlock {
        public Roof(Properties p) { super(p); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(END, 0)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, END); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection()); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
            Direction d = s.getValue(FACING); VoxelShape v = Shapes.empty();
            for (int k = 0; k < 4; k++) v = Shapes.or(v, rot(d, 0, 4 * k, 0, 16, 4 * k + 4, 16 - 4 * k));
            return v;
        }
    }

    /** конёк: накладка на стыке двух скатов у южного (для facing=north) нижнего края клетки */
    public static class Ridge extends HorizontalDirectionalBlock {
        public Ridge(Properties p) { super(p); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection()); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return rot(s.getValue(FACING), 0, 0, 13, 16, 2, 16); }
    }

    /** ряд пологой крыши: свес, нижняя и верхняя половина клетки, они же с коньком, козырёк над дверью */
    public enum Row implements net.minecraft.util.StringRepresentable { EAVE, LOW, HIGH, RIDGE_LOW, RIDGE_HIGH, CANOPY; final boolean up() { return this == HIGH || this == RIDGE_HIGH; } @Override public String getSerializedName() { return name().toLowerCase(java.util.Locale.ROOT); } }
    /** скат 27° (1:2): высокая сторона — facing; два блока ската на блок высоты; end — край крыши: 1 слева, 2 справа, 3 с обеих сторон; pipe — сквозь клетку идёт труба. Ряд и края подбираются сами по соседям */
    public static class Slope extends HorizontalDirectionalBlock {
        static final net.minecraft.world.level.block.state.properties.EnumProperty<Row> ROW = net.minecraft.world.level.block.state.properties.EnumProperty.create("row", Row.class); static final IntegerProperty EDGE = IntegerProperty.create("end", 0, 3); static final BooleanProperty PIPE = BooleanProperty.create("pipe");
        public Slope(Properties p) { super(p); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(ROW, Row.EAVE).setValue(EDGE, 0).setValue(PIPE, false)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, ROW, EDGE, PIPE); }
        private boolean is(BlockGetter l, BlockPos p, Direction d) { BlockState s = l.getBlockState(p); return s.getBlock() instanceof Slope && s.getValue(FACING) == d; }
        private BlockState fit(BlockState s, BlockGetter l, BlockPos p) {
            Direction d = s.getValue(FACING); BlockPos lo = p.relative(d.getOpposite()); boolean a = is(l, lo, d) && !l.getBlockState(lo).getValue(ROW).up(), b = is(l, lo.below(), d) && l.getBlockState(lo.below()).getValue(ROW).up(), top = is(l, p.relative(d), d.getOpposite()); BlockState back = l.getBlockState(p.relative(d));
            Row r = a ? top ? Row.RIDGE_HIGH : Row.HIGH : b ? top ? Row.RIDGE_LOW : Row.LOW : back.getBlock() instanceof Panel && l.getBlockState(p.below()).isAir() ? Row.CANOPY : Row.EAVE;
            int e = (is(l, p.relative(d.getCounterClockWise()), d) ? 0 : 1) + (is(l, p.relative(d.getClockWise()), d) ? 0 : 2); return s.setValue(ROW, r).setValue(EDGE, e);
        }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return fit(defaultBlockState().setValue(FACING, c.getHorizontalDirection()), c.getLevel(), c.getClickedPos()); }
        @Override public BlockState updateShape(BlockState s, Direction d, BlockState n, net.minecraft.world.level.LevelAccessor l, BlockPos p, BlockPos q) { return n.getBlock() instanceof Slope ? fit(s, l, p) : s; }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
            Direction d = s.getValue(FACING); VoxelShape v = Shapes.empty(); int y = s.getValue(ROW).up() ? 8 : s.getValue(ROW) == Row.CANOPY ? 5 : 0;
            for (int k = 0; k < 4; k++) v = Shapes.or(v, rot(d, 0, Math.max(0, y + 2 * k - 1), 12 - 4 * k, 16, y + 2 * k + 2, 16 - 4 * k)); return s.getValue(PIPE) ? Shapes.or(v, Chimney.BODY) : v;
        }
    }
    /** печная труба 40×40 см; верх и потолочная разделка */
    public static class Chimney extends Block {
        static final BooleanProperty TOP = BooleanProperty.create("top"); static final VoxelShape BODY = Block.box(4.4, 0, 4.4, 11.6, 16, 11.6);
        public Chimney(Properties p) { super(p); registerDefaultState(stateDefinition.any().setValue(TOP, true).setValue(CEIL, false)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(TOP, CEIL); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(TOP, !goes(c.getLevel().getBlockState(c.getClickedPos().above()))); }
        private static boolean goes(BlockState s) { return s.getBlock() instanceof Chimney || s.getBlock() instanceof Slope; }
        @Override public BlockState updateShape(BlockState s, Direction d, BlockState n, net.minecraft.world.level.LevelAccessor l, BlockPos p, BlockPos q) { return d == Direction.UP ? s.setValue(TOP, !goes(n) && n.isAir()) : s; }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return s.getValue(CEIL) ? Shapes.or(BODY, Block.box(0, 14, 0, 16, 16, 16)) : BODY; }
    }

    public static class Thin extends Block {
        final VoxelShape sh;
        public Thin(Properties p, VoxelShape s) { super(p); sh = s; }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return sh; }
    }
}
