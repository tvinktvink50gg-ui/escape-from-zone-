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
        for (String i : new String[]{"paper1", "paper2", "paper3", "white", "paint", "boards"}) reg("part_" + i, () -> new Panel(wall()));
        for (String k : new String[]{"glass", "broken", "boarded", "empty"})
            for (String f : new String[]{"", "_blue", "_green"}) reg("window_" + k + f, () -> new Panel(wall()));
        reg("roof_slate", () -> new Roof(wall())); reg("roof_tin", () -> new Roof(BlockBehaviour.Properties.of().strength(2F, 4F).sound(SoundType.METAL).noOcclusion()));
        reg("roof_red", () -> new Roof(BlockBehaviour.Properties.of().strength(2F, 4F).sound(SoundType.METAL).noOcclusion()));
        reg("ridge_slate", () -> new Ridge(wall())); reg("ridge_tin", () -> new Ridge(wall())); reg("ridge_red", () -> new Ridge(wall()));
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

    public static class Thin extends Block {
        final VoxelShape sh;
        public Thin(Properties p, VoxelShape s) { super(p); sh = s; }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return sh; }
    }
}
