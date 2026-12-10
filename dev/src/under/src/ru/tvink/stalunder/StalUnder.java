package ru.tvink.stalunder;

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
import net.minecraft.world.level.block.SoundType;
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

/** Блоки подземелий: бетон, тюбинги, кирпич, скругления свода, трубы, кабели, лампы. */
@Mod("stalunder")
public class StalUnder {
    static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, "stalunder");
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalunder");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalunder");
    static final List<RegistryObject<Item>> ALL = new ArrayList<>();

    static BlockBehaviour.Properties stone() { return BlockBehaviour.Properties.of().strength(2.5F, 8F).sound(SoundType.STONE); }
    static BlockBehaviour.Properties metal() { return BlockBehaviour.Properties.of().strength(3F, 8F).sound(SoundType.METAL); }

    static RegistryObject<Block> reg(String id, Supplier<Block> b) {
        RegistryObject<Block> r = BLOCKS.register(id, b);
        ALL.add(ITEMS.register(id, () -> new BlockItem(r.get(), new Item.Properties())));
        return r;
    }
    static void family(String id, Supplier<BlockBehaviour.Properties> p, boolean arc) {
        RegistryObject<Block> base = reg(id, () -> new Block(p.get()));
        reg(id + "_stairs", () -> new Stairs(base.get().defaultBlockState(), p.get()));
        reg(id + "_slab", () -> new SlabBlock(p.get()));
        if (arc) reg(id + "_arc", () -> new Arc(p.get().noOcclusion()));
    }
    static {
        family("concrete", StalUnder::stone, true);
        family("concrete_2", StalUnder::stone, false);
        reg("concrete_damp", () -> new Block(stone()));
        family("floor", StalUnder::stone, false);
        family("rib", StalUnder::metal, true);
        family("brick", StalUnder::stone, true);
        reg("pipe", () -> new Pipe(metal().noOcclusion(), 4));
        reg("cable", () -> new Pipe(metal().noOcclusion(), 1));
        reg("lamp", () -> new Lamp(metal().noOcclusion().lightLevel(s -> 12)));
    }

    static final RegistryObject<CreativeModeTab> TAB = TABS.register("blocks", () -> builder()
            .title(Component.translatable("itemGroup.stalunder"))
            .icon(() -> new ItemStack(ALL.get(0).get()))
            .displayItems((pp, out) -> { for (RegistryObject<Item> r : ALL) out.accept(r.get()); })
            .build());
    static CreativeModeTab.Builder builder() {
        try { return (CreativeModeTab.Builder) CreativeModeTab.class.getMethod("builder").invoke(null); }
        catch (Exception e) { return CreativeModeTab.builder(CreativeModeTab.Row.TOP, 0); }
    }

    public StalUnder() {
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        BLOCKS.register(bus); ITEMS.register(bus); TABS.register(bus);
    }

    public static class Stairs extends StairBlock { public Stairs(BlockState b, Properties p) { super(b, p); } }

    // ---- скругление свода: заполнена часть блока вне четверти круга (центр — внутренний нижний край) ----
    public static class Arc extends HorizontalDirectionalBlock {
        static final VoxelShape[] SH = new VoxelShape[4];
        static {
            for (Direction d : Direction.Plane.HORIZONTAL) {
                VoxelShape s = Shapes.empty();
                for (int k = 0; k < 4; k++) {                 // 4 полосы по 4 px от наружной стены
                    double dist = 16 - (k * 4 + 2), h = Math.sqrt(Math.max(0, 256 - dist * dist));
                    double a = k * 4, b = k * 4 + 4;          // для facing=north наружная стена — z=0
                    VoxelShape box = switch (d) {
                        case NORTH -> Block.box(0, h, a, 16, 16, b);
                        case SOUTH -> Block.box(0, h, 16 - b, 16, 16, 16 - a);
                        case WEST -> Block.box(a, h, 0, b, 16, 16);
                        default -> Block.box(16 - b, h, 0, 16 - a, 16, 16);
                    };
                    s = Shapes.or(s, box);
                }
                SH[d.get2DDataValue()] = s;
            }
        }
        public Arc(Properties p) { super(p); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection()); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return SH[s.getValue(FACING).get2DDataValue()]; }
    }

    // ---- труба/кабель вдоль оси ----
    public static class Pipe extends RotatedPillarBlock {
        final VoxelShape x, y, z;
        public Pipe(Properties p, int r) {
            super(p);
            double a = 8 - r, b = 8 + r;
            if (r <= 1) { a = 2; b = 14; }
            x = Block.box(0, a, a, 16, b, b); y = Block.box(a, 0, a, b, 16, b); z = Block.box(a, a, 0, b, b, 16);
        }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
            return switch (s.getValue(AXIS)) { case X -> x; case Y -> y; default -> z; };
        }
    }

    // ---- потолочная лампа в сетке ----
    public static class Lamp extends Block {
        static final VoxelShape S = Block.box(3, 12, 5, 13, 16, 11);
        public Lamp(Properties p) { super(p); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return S; }
    }
}
