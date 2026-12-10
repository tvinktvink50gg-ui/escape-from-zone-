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
        reg("cable", () -> new Wall(metal().noOcclusion(), 0));
        reg("lamp", () -> new Wall(metal().noOcclusion().lightLevel(s -> 13), 1));
        reg("germodoor", () -> new Germo(BlockBehaviour.Properties.of().strength(50F, 1200F).sound(SoundType.METAL).noOcclusion()));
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

    // ---- настенные: кабели (kind 0) и лампа в сетке (kind 1); facing — от стены ----
    public static class Wall extends HorizontalDirectionalBlock {
        final VoxelShape[] sh = new VoxelShape[4];
        public Wall(Properties p, int kind) {
            super(p); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
            for (Direction d : Direction.Plane.HORIZONTAL) {
                double y0 = kind == 0 ? 2 : 4, y1 = kind == 0 ? 10 : 12, w0 = kind == 0 ? 0 : 4, w1 = kind == 0 ? 16 : 12, dp = kind == 0 ? 4 : 6;
                sh[d.get2DDataValue()] = switch (d) {        // стена — с противоположной facing стороны
                    case NORTH -> Block.box(w0, y0, 16 - dp, w1, y1, 16);
                    case SOUTH -> Block.box(w0, y0, 0, w1, y1, dp);
                    case WEST -> Block.box(16 - dp, y0, w0, 16, y1, w1);
                    default -> Block.box(0, y0, w0, dp, y1, w1);
                };
            }
        }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getHorizontalDirection().getOpposite()); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return sh[s.getValue(FACING).get2DDataValue()]; }
    }

    // ---- гермодверь 3×3: 9 частей (part = dx + 3*dy), ПКМ открывает/закрывает всю дверь ----
    public static class Germo extends Block {
        public static final net.minecraft.world.level.block.state.properties.IntegerProperty PART =
                net.minecraft.world.level.block.state.properties.IntegerProperty.create("part", 0, 8);
        public static final net.minecraft.world.level.block.state.properties.BooleanProperty OPEN =
                net.minecraft.world.level.block.state.properties.BlockStateProperties.OPEN;
        public static final net.minecraft.world.level.block.state.properties.EnumProperty<Direction.Axis> AXIS =
                net.minecraft.world.level.block.state.properties.BlockStateProperties.HORIZONTAL_AXIS;
        public Germo(Properties p) {
            super(p); registerDefaultState(stateDefinition.any().setValue(PART, 0).setValue(OPEN, false).setValue(AXIS, Direction.Axis.X));
        }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(PART, OPEN, AXIS); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) {
            Direction.Axis ax = c.getHorizontalDirection().getAxis() == Direction.Axis.X ? Direction.Axis.Z : Direction.Axis.X;
            BlockPos o = c.getClickedPos();
            for (int i = 1; i < 9; i++) if (!c.getLevel().getBlockState(at(o, ax, i)).canBeReplaced()) return null;
            return defaultBlockState().setValue(AXIS, ax);
        }
        static BlockPos at(BlockPos origin, Direction.Axis ax, int i) {
            int dx = i % 3, dy = i / 3; return ax == Direction.Axis.X ? origin.offset(dx, dy, 0) : origin.offset(0, dy, dx);
        }
        static BlockPos origin(BlockPos p, BlockState s) {
            int i = s.getValue(PART), dx = i % 3, dy = i / 3;
            return s.getValue(AXIS) == Direction.Axis.X ? p.offset(-dx, -dy, 0) : p.offset(0, -dy, -dx);
        }
        @Override public void setPlacedBy(net.minecraft.world.level.Level l, BlockPos p, BlockState s, net.minecraft.world.entity.LivingEntity e, ItemStack st) {
            for (int i = 1; i < 9; i++) l.setBlock(at(p, s.getValue(AXIS), i), s.setValue(PART, i), 3);
        }
        @Override public void onRemove(BlockState s, net.minecraft.world.level.Level l, BlockPos p, BlockState ns, boolean moved) {
            if (!ns.is(this)) {
                BlockPos o = origin(p, s);
                for (int i = 0; i < 9; i++) { BlockPos q = at(o, s.getValue(AXIS), i); if (!q.equals(p) && l.getBlockState(q).is(this)) l.removeBlock(q, false); }
            }
            super.onRemove(s, l, p, ns, moved);
        }
        @Override public net.minecraft.world.InteractionResult use(BlockState s, net.minecraft.world.level.Level l, BlockPos p,
                net.minecraft.world.entity.player.Player pl, net.minecraft.world.InteractionHand h, net.minecraft.world.phys.BlockHitResult hit) {
            if (!l.isClientSide) {
                boolean open = !s.getValue(OPEN); BlockPos o = origin(p, s);
                for (int i = 0; i < 9; i++) {
                    BlockPos q = at(o, s.getValue(AXIS), i); BlockState qs = l.getBlockState(q);
                    if (qs.is(this)) l.setBlock(q, qs.setValue(OPEN, open), 2);
                }
                l.playSound(null, p, open ? net.minecraft.sounds.SoundEvents.IRON_DOOR_OPEN : net.minecraft.sounds.SoundEvents.IRON_DOOR_CLOSE,
                        net.minecraft.sounds.SoundSource.BLOCKS, 1.2F, 0.5F);
            }
            return net.minecraft.world.InteractionResult.sidedSuccess(l.isClientSide);
        }
        static final VoxelShape OPEN_X = Shapes.or(Block.box(0, 0, 0, 2, 16, 16), Block.box(14, 0, 0, 16, 16, 16));
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
            if (!s.getValue(OPEN)) return Shapes.block();
            return Block.box(0, 0, 0, 16, 1, 16);                   // открыта: только порожек
        }
        @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
            return s.getValue(OPEN) ? Shapes.empty() : Shapes.block();
        }
    }
}
