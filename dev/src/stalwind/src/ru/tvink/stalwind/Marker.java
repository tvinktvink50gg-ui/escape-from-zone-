package ru.tvink.stalwind;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraftforge.event.BuildCreativeModeTabContentsEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

/**
 * Невидимый маркер зоны погоды. Видно и можно трогать, только держа маркер в руке.
 * ПКМ — сменить тип (снег → дождь → без осадков), Shift+ПКМ — размер, сломать — удалить зону.
 */
public final class Marker extends Block {
    public static final IntegerProperty TYPE = IntegerProperty.create("type", 1, 3);
    public static final IntegerProperty SIZE = IntegerProperty.create("size", 0, 6);
    public static final int[] RADII = {8, 16, 32, 64, 128, 256, 512};

    static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, "stalwind");
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalwind");
    public static final RegistryObject<Block> BLOCK = BLOCKS.register("weather_marker", Marker::new);
    public static final RegistryObject<Item> ITEM = ITEMS.register("weather_marker", () -> new MItem(BLOCK.get()));

    static void register(IEventBus bus) {
        BLOCKS.register(bus); ITEMS.register(bus);
        bus.addListener((BuildCreativeModeTabContentsEvent e) -> { if ("tools_and_utilities".equals(e.getTabKey().location().getPath())) e.accept(ITEM.get()); });
    }

    Marker() {
        super(BlockBehaviour.Properties.of().noCollission().noOcclusion().instabreak().noLootTable());
        registerDefaultState(stateDefinition.any().setValue(TYPE, Zones.SNOW).setValue(SIZE, 2));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(TYPE, SIZE); }
    @Override public RenderShape getRenderShape(BlockState s) { return RenderShape.INVISIBLE; }

    /** Shift+ПКМ по маркеру обходит use() блока — ловим в предмете. */
    static final class MItem extends BlockItem {
        MItem(Block b) { super(b, new Item.Properties()); }
        @Override public InteractionResult useOn(net.minecraft.world.item.context.UseOnContext c) {
            BlockState s = c.getLevel().getBlockState(c.getClickedPos());
            if (s.getBlock() instanceof Marker m && c.getPlayer() != null) return m.change(s, c.getLevel(), c.getClickedPos(), c.getPlayer());
            return super.useOn(c);
        }
    }

    InteractionResult change(BlockState s, Level lv, BlockPos p, Player pl) {
        if (lv.isClientSide) return InteractionResult.SUCCESS;
        BlockState n = pl.isShiftKeyDown() ? s.cycle(SIZE) : s.setValue(TYPE, s.getValue(TYPE) == Zones.SNOW ? Zones.RAIN : s.getValue(TYPE) == Zones.RAIN ? Zones.NONE : Zones.SNOW);
        lv.setBlock(p, n, 3); sync(lv, p, n); info(pl, n, lv, p);
        return InteractionResult.CONSUME;
    }

    static boolean holding(CollisionContext c) { return ITEM.isPresent() && c.isHoldingItem(ITEM.get()); }
    @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return holding(c) ? Shapes.box(0.2, 0.2, 0.2, 0.8, 0.8, 0.8) : Shapes.empty(); }
    @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return Shapes.empty(); }

    static String name(BlockPos p) { return "marker_" + p.getX() + "_" + p.getY() + "_" + p.getZ(); }

    static void sync(Level lv, BlockPos p, BlockState s) {
        if (!(lv instanceof ServerLevel sl)) return;
        int r = RADII[s.getValue(SIZE)];
        Zones.putMarker(sl.getServer(), name(p), s.getValue(TYPE), p.getX() - r, p.getZ() - r, p.getX() + r, p.getZ() + r);
    }

    @Override public void setPlacedBy(Level lv, BlockPos p, BlockState s, LivingEntity who, ItemStack st) { sync(lv, p, s); if (who instanceof Player pl) info(pl, s, lv, p); }

    @Override public InteractionResult use(BlockState s, Level lv, BlockPos p, Player pl, InteractionHand h, BlockHitResult hit) {
        if (!pl.getItemInHand(h).is(ITEM.get())) return InteractionResult.PASS;
        return change(s, lv, p, pl);
    }

    @Override public void onRemove(BlockState s, Level lv, BlockPos p, BlockState ns, boolean moved) {
        if (!ns.is(this) && lv instanceof ServerLevel sl) Zones.removeMarker(sl.getServer(), name(p));
        super.onRemove(s, lv, p, ns, moved);
    }

    static void info(Player pl, BlockState s, Level lv, BlockPos p) {
        if (lv.isClientSide) return;
        String now = lv.getBiome(p).value().getPrecipitationAt(p).name();
        pl.displayClientMessage(Component.literal("Зона: " + Zones.RU[s.getValue(TYPE)] + ", радиус " + RADII[s.getValue(SIZE)]
                + " (проверка: здесь " + now + ")"), true);
    }
}
