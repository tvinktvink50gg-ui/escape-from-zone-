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
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.simple.SimpleChannel;

/** Блоки подземелий: бетон, тюбинги, кирпич, скругления свода, трубы, кабели, лампы. */
@Mod("stalunder")
public class StalUnder {
    static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, "stalunder");
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalunder");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalunder");
    static final List<RegistryObject<Item>> ALL = new ArrayList<>();
    static final DeferredRegister<SoundEvent> SOUNDS = DeferredRegister.create(ForgeRegistries.SOUND_EVENTS, "stalunder");
    static final DeferredRegister<BlockEntityType<?>> BES = DeferredRegister.create(ForgeRegistries.BLOCK_ENTITY_TYPES, "stalunder");
    // ---- звуки подземки: id, название, петля, пресет {мин. пауза, макс. пауза (с), радиус, громкость}
    public static final String[] SND = {"drip", "plop", "flow", "rats", "scurry", "creak", "knock", "steam", "hum", "wind", "rumble", "pebbles", "steps", "spark", "howl", "crow", "dog", "shots"};
    public static final String[] SND_RU = {"Капли", "Капли в лужу", "Журчание воды", "Писк крыс", "Крысы бегают", "Скрип металла", "Стук в трубах",
            "Шипение пара", "Гул трансформатора", "Сквозняк", "Далёкий обвал", "Осыпаются камешки", "Шаги вдали", "Искрит проводка", "Вой вдали",
            "Вороны", "Собаки вдали", "Выстрелы вдали"};
    public static final boolean[] LOOP = {false, false, true, false, false, false, false, false, true, true, false, false, false, false, false, false, false, false};
    public static final float[][] PRESET = {{1, 5, 12, .7f}, {2, 8, 12, .7f}, {0, 0, 10, .6f}, {8, 30, 16, .7f}, {10, 40, 14, .6f}, {10, 40, 24, .6f},
            {15, 60, 32, .7f}, {10, 40, 14, .6f}, {0, 0, 8, .5f}, {0, 0, 16, .5f}, {40, 180, 48, .8f}, {15, 60, 14, .6f}, {60, 240, 32, .5f}, {5, 25, 10, .6f}, {90, 300, 64, .6f}, {15, 60, 32, .6f}, {40, 150, 64, .5f}, {60, 240, 96, .6f}};
    public static final List<RegistryObject<SoundEvent>> SEV = new ArrayList<>();
    static { for (String id : SND) SEV.add(SOUNDS.register("amb." + id, () -> SoundEvent.createVariableRangeEvent(new ResourceLocation("stalunder", "amb." + id)))); }
    public static RegistryObject<Block> EMITTER;
    public static final SimpleChannel NET = NetworkRegistry.newSimpleChannel(new ResourceLocation("stalunder", "net"), () -> "1", v -> true, v -> true);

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
        reg("lamp_flicker", () -> new Lamp(metal().noOcclusion().randomTicks().lightLevel(s -> s.getValue(Lamp.LEVEL)), 0));
        reg("lamp_faulty", () -> new Lamp(metal().noOcclusion().randomTicks().lightLevel(s -> s.getValue(Lamp.LEVEL)), 1));
        reg("lamp_alarm", () -> new Lamp(metal().noOcclusion().randomTicks().lightLevel(s -> s.getValue(Lamp.LEVEL)), 2));
        reg("lamp_red", () -> new Wall(metal().noOcclusion().lightLevel(s -> 8), 1));
        reg("lamp_broken", () -> new Wall(metal().noOcclusion(), 1));
        EMITTER = reg("sound", () -> new Emitter(BlockBehaviour.Properties.of().strength(0.5F).noOcclusion().noCollission().sound(SoundType.WOOL)));
        reg("germodoor", () -> new Germo(BlockBehaviour.Properties.of().strength(50F, 1200F).sound(SoundType.METAL).noOcclusion()));
    }

    public static final RegistryObject<BlockEntityType<EmitterBE>> EMITTER_BE = BES.register("sound",
            () -> BlockEntityType.Builder.of(EmitterBE::new, EMITTER.get()).build(null));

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
        BLOCKS.register(bus); ITEMS.register(bus); TABS.register(bus); SOUNDS.register(bus); BES.register(bus);
        NET.registerMessage(0, SetMsg.class, SetMsg::enc, SetMsg::new, SetMsg::handle);
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> ru.tvink.stalunder.client.UnderClient::initClient);
    }

    /** лампа со сбоями: 0 — мигает (в основном горит), 1 — неисправна (в основном тёмная, вспышки), 2 — аварийная (мерно пульсирует) */
    public static class Lamp extends Wall {
        public static final net.minecraft.world.level.block.state.properties.IntegerProperty LEVEL =
                net.minecraft.world.level.block.state.properties.IntegerProperty.create("level", 0, 15);
        public static final net.minecraft.world.level.block.state.properties.IntegerProperty PHASE =
                net.minecraft.world.level.block.state.properties.IntegerProperty.create("phase", 0, 7);
        final int mode;
        public Lamp(Properties p, int mode) {
            super(p, 1); this.mode = mode;
            registerDefaultState(defaultBlockState().setValue(LEVEL, mode == 1 ? 0 : mode == 2 ? 10 : 13).setValue(PHASE, 0));
        }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING, LEVEL, PHASE); }
        @Override public void onPlace(BlockState s, Level l, BlockPos p, BlockState old, boolean moved) {
            if (!l.isClientSide && !old.is(this)) l.scheduleTick(p, this, 10);
        }
        @Override public void randomTick(BlockState s, net.minecraft.server.level.ServerLevel l, BlockPos p, net.minecraft.util.RandomSource r) {
            if (!l.getBlockTicks().hasScheduledTick(p, this)) l.scheduleTick(p, this, 5);      // запуск для ламп из генератора
        }
        @Override public void tick(BlockState s, net.minecraft.server.level.ServerLevel l, BlockPos p, net.minecraft.util.RandomSource r) {
            int lv = s.getValue(LEVEL), ph = s.getValue(PHASE), next;
            int on = mode == 1 ? 0 : 13;                                       // «обычное» состояние
            if (mode == 2) { lv = lv >= 8 ? 2 : 10; next = 12; }           // аварийная: мерная пульсация
            else if (ph > 0) {                                              // идёт серия сбоев
                if (mode == 0) lv = lv >= 10 ? r.nextInt(6) : 8 + r.nextInt(6);
                else lv = lv == 0 ? 6 + r.nextInt(8) : 0;
                ph--; next = 1 + r.nextInt(4);
                if (ph == 0) { lv = on; next = mode == 0 ? 40 + r.nextInt(200) : 60 + r.nextInt(340); }
            } else {                                                        // начало новой серии
                ph = 2 + r.nextInt(6); lv = mode == 0 ? r.nextInt(5) : 6 + r.nextInt(8); next = 1 + r.nextInt(3);
                l.playSound(null, p, SEV.get(13).get(), net.minecraft.sounds.SoundSource.BLOCKS, .18f, 1.6f + r.nextFloat() * .3f);
            }
            l.setBlock(p, s.setValue(LEVEL, lv).setValue(PHASE, ph), 2);
            l.scheduleTick(p, this, next);
        }
    }

    // ================= невидимый источник звука =================
    /** невидим и проходим; виден и кликабелен только с ним же в руке (тогда видно и радиус слышимости) */
    public static class Emitter extends BaseEntityBlock {
        public Emitter(Properties p) { super(p); }
        @Override public RenderShape getRenderShape(BlockState s) { return RenderShape.INVISIBLE; }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
            return c.isHoldingItem(EMITTER.get().asItem()) ? Block.box(3, 3, 3, 13, 13, 13) : Shapes.empty();
        }
        @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return Shapes.empty(); }
        @Override public boolean propagatesSkylightDown(BlockState s, BlockGetter l, BlockPos p) { return true; }
        @Override public BlockEntity newBlockEntity(BlockPos p, BlockState s) { return new EmitterBE(p, s); }
        @SuppressWarnings("unchecked")
        @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level l, BlockState s, BlockEntityType<T> t) {
            if (!l.isClientSide || t != EMITTER_BE.get()) return null;
            return (lv, pos, st, be) -> ru.tvink.stalunder.client.UnderClient.tick((EmitterBE) be);
        }
        @Override public InteractionResult use(BlockState s, Level l, BlockPos p, Player pl, InteractionHand h, BlockHitResult hit) {
            if (l.isClientSide) DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalunder.client.UnderClient.open(p));
            return InteractionResult.sidedSuccess(l.isClientSide);
        }
    }

    public static class EmitterBE extends BlockEntity {
        public int snd = 0; public float radius = 12, volume = .7f, minD = 1, maxD = 5, pitch = 1, pvar = .1f; public boolean on = true;
        public EmitterBE(BlockPos p, BlockState s) { super(EMITTER_BE.get(), p, s); }
        public CompoundTag cfg() {
            CompoundTag t = new CompoundTag(); t.putInt("snd", snd); t.putFloat("r", radius); t.putFloat("v", volume); t.putFloat("min", minD);
            t.putFloat("max", maxD); t.putFloat("p", pitch); t.putFloat("pv", pvar); t.putBoolean("on", on); return t;
        }
        public void readCfg(CompoundTag t) {
            snd = Mth.clamp(t.getInt("snd"), 0, SND.length - 1); radius = Mth.clamp(t.getFloat("r"), 1, 128); volume = Mth.clamp(t.getFloat("v"), 0, 1);
            minD = Mth.clamp(t.getFloat("min"), 0, 600); maxD = Math.max(minD, Mth.clamp(t.getFloat("max"), 0, 600));
            pitch = Mth.clamp(t.getFloat("p"), .3f, 2.5f); pvar = Mth.clamp(t.getFloat("pv"), 0, .6f); on = !t.contains("on") || t.getBoolean("on");
        }
        @Override protected void saveAdditional(CompoundTag t) { super.saveAdditional(t); t.put("cfg", cfg()); }
        @Override public void load(CompoundTag t) { super.load(t); if (t.contains("cfg")) readCfg(t.getCompound("cfg")); }
        @Override public CompoundTag getUpdateTag() { return saveWithoutMetadata(); }
        @Override public Packet<ClientGamePacketListener> getUpdatePacket() { return ClientboundBlockEntityDataPacket.create(this); }
    }

    /** клиент → сервер: новые настройки источника (только творческий режим или оператор) */
    public static class SetMsg {
        final BlockPos pos; final CompoundTag tag;
        public SetMsg(BlockPos p, CompoundTag t) { pos = p; tag = t; }
        public SetMsg(FriendlyByteBuf b) { pos = b.readBlockPos(); tag = b.readNbt(); }
        public void enc(FriendlyByteBuf b) { b.writeBlockPos(pos); b.writeNbt(tag); }
        public void handle(Supplier<NetworkEvent.Context> c) {
            c.get().enqueueWork(() -> {
                ServerPlayer p = c.get().getSender();
                if (p == null || tag == null || !(p.isCreative() || p.hasPermissions(2))) return;
                if (p.distanceToSqr(Vec3.atCenterOf(pos)) > 64 * 64) return;
                if (p.level().getBlockEntity(pos) instanceof EmitterBE be) {
                    be.readCfg(tag); be.setChanged(); p.level().sendBlockUpdated(pos, be.getBlockState(), be.getBlockState(), 3);
                }
            });
            c.get().setPacketHandled(true);
        }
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
