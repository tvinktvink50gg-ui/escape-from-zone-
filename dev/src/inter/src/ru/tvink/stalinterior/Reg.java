package ru.tvink.stalinterior;

import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

/** «Интерьеры Зоны»: стены с реалистичной отделкой, накладки и набор отделочника. */
@Mod("stalinterior")
public class Reg {
    static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, "stalinterior");
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalinterior");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalinterior");
    static final List<RegistryObject<? extends Item>> TAB_ITEMS = new ArrayList<>();

    /** полноблочные стены */
    public static final String[] WALLS = {"paint_green", "paint_blue", "paint_two_green", "paint_two_blue", "whitewash", "whitewash_dirty",
            "plaster_peel", "plaster_brick", "concrete_stain", "tile_white", "tile_broken", "wallpaper_faded", "wallpaper_stripe",
            "wallpaper_torn", "ceiling_whitewash", "ceiling_stain"};

    static RegistryObject<Block> overlay(String n, double[] box, boolean solid, int v, SoundType snd) {
        RegistryObject<Block> b = BLOCKS.register(n, () -> new Overlay(BlockBehaviour.Properties.of().mapColor(MapColor.NONE)
                .strength(0.3f).noOcclusion().sound(snd).pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY), box, solid, v));
        TAB_ITEMS.add(ITEMS.register(n, () -> new BlockItem(b.get(), new Item.Properties())));
        return b;
    }

    public static final RegistryObject<Block> PLINTH = overlay("plinth", new double[]{0, 0, 0, 16, 2.5, 1.2}, false, 1, SoundType.WOOD);
    /** угловой плинтус: стены с севера и с запада (для facing=south) */
    public static final RegistryObject<Block> PLINTH_CORNER = overlay("plinth_corner", new double[]{0, 0, 0, 16, 2.5, 1.2, 0, 0, 0, 1.2, 2.5, 16}, false, 1, SoundType.WOOD);
    public static final RegistryObject<Block> PLINTH_OUTER = overlay("plinth_outer", new double[]{0, 0, 0, 1.2, 2.5, 1.2}, false, 1, SoundType.WOOD);
    public static final RegistryObject<Block> CORNICE = overlay("cornice", new double[]{0, 13, 0, 16, 16, 1.6}, false, 1, SoundType.STONE);
    public static final RegistryObject<Block> DECAL = overlay("decal", new double[]{0, 0, 0, 16, 16, 0.2}, false, 8, SoundType.WOOL);
    public static final RegistryObject<Block> OUTLET = overlay("outlet", new double[]{6, 1, 0, 10, 5, 0.9}, false, 1, SoundType.STONE);
    public static final RegistryObject<Block> SWITCH = overlay("switch", new double[]{6.5, 5, 0, 9.5, 9, 0.9}, false, 1, SoundType.STONE);
    public static final RegistryObject<Block> PIPE = overlay("pipe", new double[]{1, 0, 1, 4.5, 16, 4.5}, true, 1, SoundType.METAL);
    public static final RegistryObject<Item> FINISHER = ITEMS.register("finisher", () -> new Finisher(new Item.Properties().stacksTo(1)));
    public static final RegistryObject<Item> CUTTER = ITEMS.register("wall_cutter", () -> new Tools.WallCutter(new Item.Properties().stacksTo(1)));
    public static final RegistryObject<Item> MOVER = ITEMS.register("mover", () -> new Tools.Mover(new Item.Properties().stacksTo(1)));
    public static final RegistryObject<Item> STRETCHER = ITEMS.register("stretcher", () -> new Tools.Stretcher(new Item.Properties().stacksTo(1)));
    public static final RegistryObject<Block> THIN_WALL = BLOCKS.register("thin_wall", () -> new MimicBlock(BlockBehaviour.Properties.of()
            .mapColor(MapColor.STONE).strength(1.5f, 6f).noOcclusion().dynamicShape(), true));
    public static final RegistryObject<Block> OFFSET = BLOCKS.register("offset_decor", () -> new MimicBlock(BlockBehaviour.Properties.of()
            .mapColor(MapColor.NONE).strength(0.5f).noOcclusion().dynamicShape(), false));
    static final DeferredRegister<net.minecraft.world.level.block.entity.BlockEntityType<?>> BES = DeferredRegister.create(ForgeRegistries.BLOCK_ENTITY_TYPES, "stalinterior");
    public static final RegistryObject<net.minecraft.world.level.block.entity.BlockEntityType<MimicBE>> MIMIC_BE = BES.register("mimic",
            () -> BeReg.make(THIN_WALL.get(), OFFSET.get()));

    public static final String[] DOORS = {"dark", "walnut", "white", "kitchen", "balcony", "bathroom", "steel", "dermatin", "podezd", "basement", "podezd_metal", "podezd_wood", "kitchen_glass"};
    public static final java.util.List<RegistryObject<Block>> DOOR_BLOCKS = new java.util.ArrayList<>();
    static {
        for (String v : DOORS) {
            RegistryObject<Block> b = BLOCKS.register("door_" + v, () -> new ZDoor(BlockBehaviour.Properties.of().mapColor(MapColor.WOOD)
                    .strength(ZDoor.metal(v) ? 5f : 2f).sound(ZDoor.metal(v) ? SoundType.METAL : SoundType.WOOD).noOcclusion().dynamicShape(), v));
            DOOR_BLOCKS.add(b);
            TAB_ITEMS.add(ITEMS.register("door_" + v, () -> new BlockItem(b.get(), new Item.Properties())));
        }
    }
    static {
        for (boolean bars : new boolean[]{false, true}) {
            String n = bars ? "window_bars" : "window";
            RegistryObject<Block> b = BLOCKS.register(n, () -> new ZWindow(BlockBehaviour.Properties.of().mapColor(MapColor.WOOD)
                    .strength(1.5f).sound(net.minecraft.world.level.block.SoundType.WOOD).noOcclusion(), bars));
            TAB_ITEMS.add(ITEMS.register(n, () -> new BlockItem(b.get(), new Item.Properties())));
        }
    }
    public static final RegistryObject<net.minecraft.world.level.block.entity.BlockEntityType<ZDoorBE>> DOOR_BE = BES.register("door",
            () -> BeReg.door(DOOR_BLOCKS.stream().map(RegistryObject::get).toArray(Block[]::new)));

    static final DeferredRegister<net.minecraft.world.entity.EntityType<?>> ENTS = DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, "stalinterior");
    public static final RegistryObject<net.minecraft.world.entity.EntityType<DecorEntity>> DECOR = ENTS.register("decor",
            () -> net.minecraft.world.entity.EntityType.Builder.<DecorEntity>of(DecorEntity::new, net.minecraft.world.entity.MobCategory.MISC)
                    .sized(1f, 1f).clientTrackingRange(10).updateInterval(2).build("decor"));

    // ---- сеть: настройки набора отделочника
    public static final net.minecraftforge.network.simple.SimpleChannel NET = net.minecraftforge.network.NetworkRegistry.newSimpleChannel(
            new net.minecraft.resources.ResourceLocation("stalinterior", "main"), () -> "1", "1"::equals, "1"::equals);
    public record SetTag(boolean main, net.minecraft.nbt.CompoundTag tag) {
        static void enc(SetTag m, net.minecraft.network.FriendlyByteBuf b) { b.writeBoolean(m.main); b.writeNbt(m.tag); }
        static SetTag dec(net.minecraft.network.FriendlyByteBuf b) { return new SetTag(b.readBoolean(), b.readNbt()); }
        static void handle(SetTag m, java.util.function.Supplier<net.minecraftforge.network.NetworkEvent.Context> ctx) {
            ctx.get().enqueueWork(() -> {
                var p = ctx.get().getSender();
                if (p == null || m.tag == null) return;
                ItemStack s = p.getItemInHand(m.main ? net.minecraft.world.InteractionHand.MAIN_HAND : net.minecraft.world.InteractionHand.OFF_HAND);
                if (s.getItem() instanceof Finisher || s.getItem() instanceof Tools.WallCutter) s.setTag(m.tag.copy());
            });
            ctx.get().setPacketHandled(true);
        }
    }

    static {
        for (String w : WALLS) {
            RegistryObject<Block> b = BLOCKS.register(w, () -> new Block(BlockBehaviour.Properties.of().mapColor(MapColor.STONE).strength(1.5f, 6f).sound(SoundType.STONE)));
            TAB_ITEMS.add(ITEMS.register(w, () -> new BlockItem(b.get(), new Item.Properties())));
        }
    }

    public static final RegistryObject<CreativeModeTab> TAB = TABS.register("main", () -> CreativeModeTab.builder(CreativeModeTab.Row.TOP, 0)
            .title(Component.literal("Интерьеры Зоны"))
            .icon(() -> new ItemStack(FINISHER.get()))
            .displayItems((params, out) -> { out.accept(FINISHER.get()); out.accept(CUTTER.get()); out.accept(MOVER.get()); out.accept(STRETCHER.get()); for (RegistryObject<? extends Item> i : TAB_ITEMS) out.accept(i.get()); })
            .build());

    /** Из перил SBM оставляем только выбранные и их синие аналоги. */
    static final java.util.Set<String> KEEP_RAILS = java.util.Set.of("perilakray", "perilakraypolubpravocentr", "perilakraypolubcentrlevo",
            "perilaugolcentr", "perilapravocentr", "perilakraysin", "perilakraypolubsin", "perilaugolsin", "perilapravosin");
    /** 2D-артефакты убраны из сборки: у игроков они заменяются на 3D-аналоги. */
    static final java.util.Map<String, String> ART_REPL = java.util.Map.ofEntries(
            java.util.Map.entry("medusa", "gravi"), java.util.Map.entry("night_star", "gravi"), java.util.Map.entry("golden_fish", "gravi"),
            java.util.Map.entry("wrenched", "gravi"), java.util.Map.entry("moms_beads", "gravi"), java.util.Map.entry("spring", "battery"),
            java.util.Map.entry("compass", "eye"), java.util.Map.entry("stone_flower", "droplets"), java.util.Map.entry("film", "crystal"),
            java.util.Map.entry("moonlight", "flash"), java.util.Map.entry("shell", "sparkler"), java.util.Map.entry("firefly", "heart_oasis"),
            java.util.Map.entry("slug", "slime"), java.util.Map.entry("bubble", "stone_blood"), java.util.Map.entry("thorn", "crystal_thorn"),
            java.util.Map.entry("urchin", "crystal_thorn"), java.util.Map.entry("kolobok", "heart_oasis"), java.util.Map.entry("meat_chunk", "stone_blood"),
            java.util.Map.entry("soul", "heart_oasis"));
    static void swapArts(net.minecraftforge.event.TickEvent.PlayerTickEvent e) {
        if (e.phase != net.minecraftforge.event.TickEvent.Phase.END || e.player.level().isClientSide || e.player.tickCount % 40 != 0) return;
        net.minecraft.world.entity.player.Inventory inv = e.player.getInventory();
        for (int i = 0; i < inv.getContainerSize(); i++) {
            ItemStack st = inv.getItem(i);
            if (st.isEmpty()) continue;
            net.minecraft.resources.ResourceLocation id = ForgeRegistries.ITEMS.getKey(st.getItem());
            if (id == null || !id.getNamespace().equals("stalarts")) continue;
            String to = ART_REPL.get(id.getPath());
            if (to == null) continue;
            Item it = ForgeRegistries.ITEMS.getValue(new net.minecraft.resources.ResourceLocation("stalarts", to));
            if (it == null) continue;
            ItemStack n = new ItemStack(it, st.getCount());
            if (st.getTag() != null) n.setTag(st.getTag().copy());
            inv.setItem(i, n);
        }
    }

    /** Ванильные мобы не появляются: ни естественно, ни в структурах, ни из спавнеров. Яйцо/команда — можно (помечаются). */
    static void noVanillaSpawn(net.minecraftforge.event.entity.living.MobSpawnEvent.FinalizeSpawn e) {
        net.minecraft.world.entity.Mob m = e.getEntity();
        net.minecraft.resources.ResourceLocation id = ForgeRegistries.ENTITY_TYPES.getKey(m.getType());
        if (id == null || !id.getNamespace().equals("minecraft")) return;
        net.minecraft.world.entity.MobSpawnType t = e.getSpawnType();
        if (t == net.minecraft.world.entity.MobSpawnType.SPAWN_EGG || t == net.minecraft.world.entity.MobSpawnType.COMMAND
                || t == net.minecraft.world.entity.MobSpawnType.BUCKET || t == net.minecraft.world.entity.MobSpawnType.DISPENSER) { m.addTag("stal_ok"); return; }
        e.setSpawnCancelled(true);
    }
    /** уже сохранённые в мире ванильные мобы (не из яйца/команды) убираются при загрузке */
    static void noVanillaJoin(net.minecraftforge.event.entity.EntityJoinLevelEvent e) {
        if (e.getLevel().isClientSide() || !(e.getEntity() instanceof net.minecraft.world.entity.Mob m)) return;
        net.minecraft.resources.ResourceLocation id = ForgeRegistries.ENTITY_TYPES.getKey(m.getType());
        if (id == null || !id.getNamespace().equals("minecraft") || m.getTags().contains("stal_ok") || m.hasCustomName() || m.isPersistenceRequired() && m.getTags().contains("stal_keep")) return;
        e.setCanceled(true);
    }

    static void tabs(net.minecraftforge.event.BuildCreativeModeTabContentsEvent e) {
        java.util.List<ItemStack> del = new java.util.ArrayList<>();
        for (Object o : (Iterable<?>) e.getEntries()) {
            ItemStack st = (ItemStack) ((java.util.Map.Entry<?, ?>) o).getKey();
            net.minecraft.resources.ResourceLocation id = net.minecraftforge.registries.ForgeRegistries.ITEMS.getKey(st.getItem());
            if (id != null && id.getNamespace().equals("sbm") && id.getPath().startsWith("perila") && !KEEP_RAILS.contains(id.getPath())) del.add(st);
            if (id != null && id.getNamespace().equals("stalarts") && ART_REPL.containsKey(id.getPath())) del.add(st);
            // электрощитки SBM: оставляем только синий и зелёный
            if (id != null && id.getNamespace().equals("sbm") && id.getPath().startsWith("elektroshit")
                    && !id.getPath().equals("elektroshitoksin") && !id.getPath().equals("elektroshitokzel")) del.add(st);
        }
        for (ItemStack st : del) e.getEntries().remove(st);
    }

    public Reg() {
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        bus.addListener(Reg::tabs);
        net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(Reg::swapArts);
        net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(Reg::noVanillaSpawn);
        net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(Reg::noVanillaJoin);
        BLOCKS.register(bus); ITEMS.register(bus); TABS.register(bus); BES.register(bus); ENTS.register(bus);
        NET.registerMessage(0, SetTag.class, SetTag::enc, SetTag::dec, SetTag::handle);
        NET.registerMessage(1, Adjust.Open.class, Adjust.Open::enc, Adjust.Open::dec, Adjust.Open::handle);
        NET.registerMessage(2, Adjust.Op.class, Adjust.Op::enc, Adjust.Op::dec, Adjust.Op::handle);
        NET.registerMessage(3, ZDoorBE.Msg.class, ZDoorBE.Msg::enc, ZDoorBE.Msg::dec, ZDoorBE.Msg::handle);
    }
}
