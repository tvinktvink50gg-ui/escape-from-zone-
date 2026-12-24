package ru.tvink.stalprops;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.level.material.*;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.*;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
/** Зона: 3D-мелочи — мешки с песком, обломки, бочки, покрышки, мусор. Гладкие модели, 16 поворотов. Нужен и серверу. */
@Mod("stalprops")
public class StalProps {
    static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, "stalprops");
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalprops");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalprops");
    static final List<RegistryObject<Item>> ALL = new ArrayList<>();
    static final IntegerProperty ROT = IntegerProperty.create("rot", 0, 15);
    static final BooleanProperty WATER = BlockStateProperties.WATERLOGGED;
    static {
        try (BufferedReader b = new BufferedReader(new InputStreamReader(StalProps.class.getResourceAsStream("/props.txt"), StandardCharsets.UTF_8))) {
            String l; while ((l = b.readLine()) != null) { String[] a = l.split("\\|"); if (a.length < 7) continue; String id = a[0]; var r = BLOCKS.<Block>register(id, () -> a.length > 7 && a[7].equals("1") ? new WallProp(a) : new Prop(a)); ALL.add(ITEMS.register(id, () -> new PropItem((Prop) r.get()))); }
        } catch (IOException e) { throw new RuntimeException("stalprops: props.txt", e); }
    }
    static final Map<String, Prop> PROPS = new HashMap<>();
    static final DeferredRegister<net.minecraft.world.level.block.entity.BlockEntityType<?>> BES = DeferredRegister.create(ForgeRegistries.BLOCK_ENTITY_TYPES, "stalprops");
    static final RegistryObject<Block> FREE = BLOCKS.register("free", () -> new Free(BlockBehaviour.Properties.of().strength(.8F, 4F).noOcclusion().dynamicShape().sound(SoundType.WOOD).isValidSpawn((a, b, c, d) -> false).isRedstoneConductor((a, b, c) -> false).isSuffocating((a, b, c) -> false).isViewBlocking((a, b, c) -> false)));
    @SuppressWarnings("ConstantConditions") static final RegistryObject<net.minecraft.world.level.block.entity.BlockEntityType<Free.BE>> FREE_BE = BES.register("free", () -> net.minecraft.world.level.block.entity.BlockEntityType.Builder.of(Free.BE::new, FREE.get()).build(null));
    /** мелочь в руке: по сетке — обычный блок, точно — в клетку Free */
    public static final class PropItem extends BlockItem implements ru.tvink.staldecor.Fine {
        final Prop prop; private static final String[] GRID = {"sandbag_", "barrier", "jersey", "curb", "rug_runner", "barbed_coil", "coupler", "fbs_block", "dragon_tooth"}; private static final Set<String> SITS = Set.of("remains_sitting", "tools_lean", "ladder_lean", "broom", "boards_door", "barricade", "radiator");
        PropItem(Prop p) { super(p, new Item.Properties()); prop = p; }
        @Override public float[] box(ItemStack s) { float[] b = {99, 99, 99, -99, -99, -99}; for (double[] q : prop.boxes) for (int i = 0; i < 3; i++) { int o = i == 1 ? 0 : 8; b[i] = (float) Math.min(b[i], q[i] - o); b[i + 3] = (float) Math.max(b[i + 3], q[i + 3] - o); } if (prop instanceof WallProp) b[2] = -8; return b; }
        @Override public boolean hangs() { return prop instanceof WallProp && !SITS.contains(prop.id); }
        @Override public boolean grid() { for (String g : GRID) if (prop.id.startsWith(g)) return true; return false; }
        @Override public int kinds() { return prop.kinds; }
        @Override public boolean put(net.minecraft.server.level.ServerLevel l, net.minecraft.server.level.ServerPlayer p, ItemStack s, int x, int y, int z, int yaw, int kind) { return Free.put(l, prop.id, x, y, z, yaw, kind); }
        @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) { ru.tvink.staldecor.Mover.hint(t); }
    }
    static final RegistryObject<Item> BRUSH = ITEMS.register("scatter_brush", () -> new Brush(new Item.Properties().stacksTo(1)));
    static final RegistryObject<CreativeModeTab> TAB = TABS.register("props", () -> CreativeModeTab.builder().title(Component.translatable("itemGroup.stalprops")).icon(() -> new ItemStack(ALL.get(0).get())).displayItems((p, o) -> { o.accept(BRUSH.get()); for (RegistryObject<Item> i : ALL) o.accept(i.get()); }).build());
    /** вкладка «Зона: отборный декор» — лучшее из SBM, Zcraft, TarkovDayZ и Doomsday в одном месте */
    static final RegistryObject<CreativeModeTab> BEST = TABS.register("best", () -> CreativeModeTab.builder().title(Component.translatable("itemGroup.stalprops.best")).icon(() -> new ItemStack(ALL.get(Math.min(40, ALL.size() - 1)).get())).displayItems((p, o) -> {
        try (BufferedReader b = new BufferedReader(new InputStreamReader(StalProps.class.getResourceAsStream("/best.txt"), StandardCharsets.UTF_8))) { String l; while ((l = b.readLine()) != null) { if (l.isBlank() || l.charAt(0) == '#') continue; Item i = ForgeRegistries.ITEMS.getValue(new net.minecraft.resources.ResourceLocation(l.trim())); if (i != null && i != Items.AIR) o.accept(i); } } catch (IOException e) { }
    }).build());
    public StalProps() { var bus = FMLJavaModLoadingContext.get().getModEventBus(); BLOCKS.register(bus); BES.register(bus); ru.tvink.staldecor.Fine.GRABS.add(Free::take); net.minecraftforge.fml.DistExecutor.unsafeRunWhenOn(net.minecraftforge.api.distmarker.Dist.CLIENT, () -> FreeModel::init); net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(StalProps::hit); ITEMS.register(bus); TABS.register(bus); }
    /** в творческом ЛКМ убирает из клетки только ту мелочь, в которую целишься */
    private static void hit(net.minecraftforge.event.entity.player.PlayerInteractEvent.LeftClickBlock e) {
        if (!e.getEntity().getAbilities().instabuild || e.getAction() != net.minecraftforge.event.entity.player.PlayerInteractEvent.LeftClickBlock.Action.START || !(e.getLevel().getBlockEntity(e.getPos()) instanceof Free.BE b) || b.list.size() < 2) return; e.setCanceled(true); if (!(e.getLevel() instanceof net.minecraft.server.level.ServerLevel l)) return; var p = e.getEntity(); Vec3 a = p.getEyePosition(), z = a.add(p.getLookAngle().scale(7)); var h = b.all().clip(a, z, e.getPos()); Free.One o = h == null ? null : b.near(h.getLocation()); if (o != null) Free.remove(l, e.getPos(), o);
    }
    static SoundType snd(String s) { return switch (s) { case "sand" -> SoundType.SAND; case "wood" -> SoundType.WOOD; case "metal" -> SoundType.METAL; case "wool" -> SoundType.WOOL; case "glass" -> SoundType.GLASS; case "gravel" -> SoundType.GRAVEL; case "grass" -> SoundType.GRASS; default -> SoundType.STONE; }; }
    /** Кисть мусора: ПКМ по земле — раскидать вещи в круге, Shift+ПКМ — сменить набор */
    public static class Brush extends Item {
        static final String[] NAME = {"мусор", "обломки", "листья", "свалка железа", "доски и поддоны", "убрать всё в круге"};
        static final String[][] SET = {{"papers", "papers", "cans", "bottles", "trash_bags", "cardboard", "trash_pile", "decal_mud", "leaves_pile"}, {"rubble_small", "rubble_small", "rubble_small", "bricks_scatter", "bricks_scatter", "rubble_pile", "bricks_pile", "slab_broken", "planks_mess"}, {"leaves_pile"}, {"tyre", "tyre_mess", "barrel_rust", "barrel_lying", "bucket_lying", "tin_sheet", "cans", "decal_oil", "gas_cylinder_lying", "rebar_bunch"}, {"planks_mess", "planks_mess", "pallet", "pallet_broken", "crate_broken", "planks_stack"}};
        static final int[] COUNT = {7, 7, 9, 5, 5};
        Brush(Properties p) { super(p); }
        static int mode(ItemStack s) { return s.getTag() == null ? 0 : Math.floorMod(s.getTag().getInt("mode"), NAME.length); }
        @Override public Component getName(ItemStack s) { return Component.literal("Кисть мусора: " + NAME[mode(s)]); }
        @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) { t.add(Component.literal("ПКМ по земле — раскидать в круге 4 блока").withStyle(net.minecraft.ChatFormatting.GRAY)); t.add(Component.literal("Shift + ПКМ — сменить набор").withStyle(net.minecraft.ChatFormatting.GRAY)); }
        @Override public net.minecraft.world.InteractionResultHolder<ItemStack> use(Level l, net.minecraft.world.entity.player.Player p, net.minecraft.world.InteractionHand h) { ItemStack s = p.getItemInHand(h); if (p.isSecondaryUseActive()) { next(l, p, s); return net.minecraft.world.InteractionResultHolder.sidedSuccess(s, l.isClientSide); } return net.minecraft.world.InteractionResultHolder.pass(s); }
        static void next(Level l, net.minecraft.world.entity.player.Player p, ItemStack s) { if (l.isClientSide) return; int m = (mode(s) + 1) % NAME.length; s.getOrCreateTag().putInt("mode", m); p.displayClientMessage(Component.literal("Кисть: " + NAME[m]), true); }
        @Override public net.minecraft.world.InteractionResult useOn(net.minecraft.world.item.context.UseOnContext c) {
            var p = c.getPlayer(); Level l = c.getLevel(); if (p == null) return net.minecraft.world.InteractionResult.PASS; if (p.isSecondaryUseActive()) { next(l, p, c.getItemInHand()); return net.minecraft.world.InteractionResult.sidedSuccess(l.isClientSide); }
            if (!p.getAbilities().instabuild) return net.minecraft.world.InteractionResult.PASS; if (l.isClientSide) return net.minecraft.world.InteractionResult.SUCCESS;
            int m = mode(c.getItemInHand()); BlockPos o = c.getClickedPos(); var r = l.random; int R = 4, done = 0;
            if (m == NAME.length - 1) { for (BlockPos q : BlockPos.betweenClosed(o.offset(-R, -2, -R), o.offset(R, 3, R))) { BlockState s = l.getBlockState(q); if (s.getBlock() instanceof Prop && q.distSqr(o) <= R * R + 9) { l.setBlock(q, s.getValue(WATER) ? Blocks.WATER.defaultBlockState() : Blocks.AIR.defaultBlockState(), 3); done++; } } p.displayClientMessage(Component.literal("Убрано: " + done), true); return net.minecraft.world.InteractionResult.SUCCESS; }
            for (int t = 0; t < 80 && done < COUNT[m]; t++) {
                double a = r.nextDouble() * Math.PI * 2, d = R * Math.sqrt(r.nextDouble()); BlockPos q = BlockPos.containing(o.getX() + .5 + Math.cos(a) * d, o.getY() + 2, o.getZ() + .5 + Math.sin(a) * d); int k = 0; while (k++ < 5 && l.getBlockState(q.below()).canBeReplaced()) q = q.below();
                BlockState at = l.getBlockState(q), un = l.getBlockState(q.below()); if (!at.canBeReplaced() || at.getBlock() instanceof Prop || !un.isFaceSturdy(l, q.below(), Direction.UP)) continue;
                Block b = ForgeRegistries.BLOCKS.getValue(new net.minecraft.resources.ResourceLocation("stalprops", SET[m][r.nextInt(SET[m].length)])); if (!(b instanceof Prop)) continue; l.setBlock(q, b.defaultBlockState().setValue(ROT, r.nextInt(16)).setValue(WATER, l.getFluidState(q).getType() == Fluids.WATER), 3); done++;
            }
            return net.minecraft.world.InteractionResult.SUCCESS;
        }
    }
    /** настенная вещь: за тонкой стеной (3/16) сама придвигается к ней */
    public static class WallProp extends Prop {
        static final BooleanProperty INSET = BooleanProperty.create("inset"); private final VoxelShape[] near = new VoxelShape[4];
        WallProp(String[] a) { super(a); registerDefaultState(defaultBlockState().setValue(INSET, false)); Direction[] D = {Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST}; for (int i = 0; i < 4; i++) near[i] = shape[i * 4].move(D[i].getStepX() * .8125, 0, D[i].getStepZ() * .8125); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(ROT, WATER, INSET); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) {
            BlockState s = super.getStateForPlacement(c); int r = s.getValue(ROT); if (r % 4 != 0) return s; Direction d = new Direction[]{Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST}[r / 4]; BlockPos q = c.getClickedPos().relative(d); VoxelShape v = c.getLevel().getBlockState(q).getShape(c.getLevel(), q); if (v.isEmpty()) return s;
            double gap = switch (d) { case NORTH -> 1 - v.max(Direction.Axis.Z); case SOUTH -> v.min(Direction.Axis.Z); case WEST -> 1 - v.max(Direction.Axis.X); default -> v.min(Direction.Axis.X); }; return s.setValue(INSET, gap > .7);
        }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return s.getValue(INSET) && s.getValue(ROT) % 4 == 0 ? near[s.getValue(ROT) / 4] : super.getShape(s, l, p, c); }
        @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return nocol ? Shapes.empty() : getShape(s, l, p, c); }
    }
    public static class Prop extends Block implements SimpleWaterloggedBlock {
        final boolean axis, nocol, hurt; final String id; final int kinds; final List<double[]> boxes = new ArrayList<>(); final VoxelShape[] shape = new VoxelShape[16];
        Prop(String[] a) {
            super(props(a)); axis = a[2].equals("axis"); nocol = a[4].equals("1"); hurt = a[5].equals("1"); id = a[0]; kinds = a.length > 8 ? Integer.parseInt(a[8]) : 1; PROPS.put(id, this); registerDefaultState(stateDefinition.any().setValue(ROT, 0).setValue(WATER, false));
            List<double[]> bx = boxes; for (String s : a[6].split(";")) bx.add(Arrays.stream(s.split(",")).mapToDouble(Double::parseDouble).toArray());
            for (int r = 0; r < 16; r++) { VoxelShape v = Shapes.empty(); for (double[] b : bx) v = Shapes.or(v, turn(b, r)); shape[r] = v; }
        }
        static Properties props(String[] a) { Properties p = Properties.of().strength(Float.parseFloat(a[3]), 4F).sound(snd(a[1])).noOcclusion().pushReaction(PushReaction.DESTROY); return a[4].equals("1") ? p.noCollission() : p; }
        /** коробка, повёрнутая по часовой на r·22.5°; между прямыми углами берётся чуть сжатая описанная */
        static VoxelShape turn(double[] b, int r) {
            double t = Math.toRadians(r * 22.5), c = Math.cos(t), s = Math.sin(t), cx = (b[0] + b[3]) / 2 - 8, cz = (b[2] + b[5]) / 2 - 8, hx = (b[3] - b[0]) / 2, hz = (b[5] - b[2]) / 2, X = cx * c - cz * s + 8, Z = cx * s + cz * c + 8, k = r % 4 == 0 ? 1 : .86, HX = (Math.abs(hx * c) + Math.abs(hz * s)) * k, HZ = (Math.abs(hx * s) + Math.abs(hz * c)) * k;
            return Block.box(cl(X - HX), b[1], cl(Z - HZ), cl(X + HX), b[4], cl(Z + HZ));
        }
        static double cl(double v) { return Math.max(0, Math.min(16, Math.round(v * 100) / 100.0)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(ROT, WATER); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) {
            boolean free = axis == c.isSecondaryUseActive(); double y = c.getRotation() - 180; int r = free ? (int) Math.floor(y / 22.5 + .5) & 15 : ((int) Math.floor(y / 90 + .5) & 3) * 4;
            return defaultBlockState().setValue(ROT, r).setValue(WATER, c.getLevel().getFluidState(c.getClickedPos()).getType() == Fluids.WATER);
        }
        @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return shape[s.getValue(ROT)]; }
        @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return nocol ? Shapes.empty() : shape[s.getValue(ROT)]; }
        @Override public float getShadeBrightness(BlockState s, BlockGetter l, BlockPos p) { return 1F; }
        @Override public boolean propagatesSkylightDown(BlockState s, BlockGetter l, BlockPos p) { return !s.getValue(WATER); }
        @Override public FluidState getFluidState(BlockState s) { return s.getValue(WATER) ? Fluids.WATER.getSource(false) : super.getFluidState(s); }
        @Override public BlockState updateShape(BlockState s, Direction d, BlockState n, LevelAccessor l, BlockPos p, BlockPos q) { if (s.getValue(WATER)) l.scheduleTick(p, Fluids.WATER, Fluids.WATER.getTickDelay(l)); return super.updateShape(s, d, n, l, p, q); }
        @Override public BlockState rotate(BlockState s, Rotation r) { return s.setValue(ROT, r.rotate(s.getValue(ROT), 16)); }
        @Override public BlockState mirror(BlockState s, Mirror m) { return s.setValue(ROT, m.mirror(s.getValue(ROT), 16)); }
        @Override public boolean isPathfindable(BlockState s, BlockGetter l, BlockPos p, PathComputationType t) { return nocol && !hurt; }
        @Override public List<ItemStack> getDrops(BlockState s, LootParams.Builder b) { return List.of(new ItemStack(this)); }
        @Override public void entityInside(BlockState s, Level l, BlockPos p, Entity e) {
            if (!hurt || !(e instanceof LivingEntity)) return; e.makeStuckInBlock(s, new Vec3(.35, .6, .35));
            if (!l.isClientSide && e.tickCount % 12 == 0 && (Math.abs(e.getX() - e.xOld) > .003 || Math.abs(e.getZ() - e.zOld) > .003)) e.hurt(l.damageSources().cactus(), 1F);
        }
    }
}
