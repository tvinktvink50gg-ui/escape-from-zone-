package ru.tvink.stalarmor;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;

/** «Броня Зоны»: бронежилеты, разгрузки, шлемы и маски поверх костюма — у игроков и НПС. */
@Mod("stalarmor")
public final class StalArmor {
    public static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("stalarmor");
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalarmor");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalarmor");
    public static final Map<String, RegistryObject<VestItem>> VESTS = new LinkedHashMap<>();
    /** все окраски, вместе с теми, что бывают только частью костюма */
    public static final Map<String, VestItem.Vest> LOOK = new java.util.HashMap<>();
    /** прежние броники → новые: вещи в мирах, ящиках и на НПС превращаются сами */
    private static final Map<String, String> OLD = new java.util.HashMap<>();
    static { for (String s : ("kora_navy=kora_black kora_grey=kora_black rig_coyote=slim_olive rig_olive=slim_olive rig_black=slim_black old_khaki=slim_olive old_birch=slim_olive old_red=slim_black scrap_rust=kora_black scrap_green=kora_black scrap_dark=kora_black carrier_olive=plate_olive carrier_coyote=plate_multi carrier_multi=plate_multi carrier_black=plate_black carrier_navy=plate_black carrier_snow=plate_olive "
            + "assault_tan=storm_green assault_green=storm_green assault_digital=storm_green assault_black=storm_black assault_snow=storm_green sapper_lite=stone_olive sapper_olive=stone_olive sapper_black=stone_black sapper_grey=stone_black pmk_green=pmk gp5_black=gp5 resp_grey=resp pano_tan=pano ratnik_blue=ratnik_black heavy_grey=heavy_black").split(" ")) { String[] q = s.split("="); OLD.put(q[0], q[1]); } }
    static String now(String id) { return id == null ? null : OLD.getOrDefault(id, id); }
    private void missing(net.minecraftforge.registries.MissingMappingsEvent e) { int n = 0; for (var m : e.getMappings(net.minecraft.core.registries.Registries.ITEM, "stalarmor")) { Item i = ForgeRegistries.ITEMS.getValue(new net.minecraft.resources.ResourceLocation("stalarmor", now(m.getKey().getPath()))); if (i != null && i != net.minecraft.world.item.Items.AIR) { m.remap(i); n++; } } if (n > 0) LOG.info("старые броники заменены новыми: {}", n); }
    public static final RegistryObject<PartItem> SHELL = ITEMS.register("part_shell", () -> new PartItem("shell")), PLATES = ITEMS.register("part_plates", () -> new PartItem("plates")), STRAPS = ITEMS.register("part_straps", () -> new PartItem("straps"));
    static {
        int n = 0;
        for (JsonElement e : read("stalarmor_vests.json").getAsJsonArray()) {
            JsonObject o = e.getAsJsonObject(); var v = new VestItem.Vest(n++, o.get("id").getAsString(), o.get("geo").getAsString(), o.get("name").getAsString(), o.get("cls").getAsInt(), o.get("kg").getAsDouble(), o.get("hp").getAsInt());
            LOOK.put(v.id(), v); if (v.cls() >= 0) VESTS.put(v.id(), ITEMS.register(v.id(), () -> new VestItem(v)));
        }
    }
    public static final Map<String, RegistryObject<BagItem>> BAGS = new LinkedHashMap<>();
    public static final Map<String, RegistryObject<GearItem>> GEAR = new LinkedHashMap<>();
    /** ид → форма: и для надеваемого, и для встроенного */
    public static final Map<String, String> SHAPE = new java.util.HashMap<>();
    public static final RegistryObject<FilterItem> FILTER = ITEMS.register("filter", FilterItem::new);
    static {
        for (JsonElement e : read("stalarmor_gear.json").getAsJsonArray()) {
            JsonObject o = e.getAsJsonObject(); var g = new GearItem.Gear(o.get("id").getAsString(), o.get("geo").getAsString(), o.get("kind").getAsString(), o.get("name").getAsString(), o.get("v").getAsInt(), o.get("kg").getAsDouble(), o.get("hp").getAsInt()); SHAPE.put(g.id(), g.geo());
            if (!g.kind().equals("own")) GEAR.put(g.id(), ITEMS.register(g.id(), () -> new GearItem(g)));
        }
        for (JsonElement e : read("stalarmor_bags.json").getAsJsonArray()) {
            JsonObject o = e.getAsJsonObject(); String[] c = o.get("cells").getAsString().split("x"); var b = new BagItem.Bag(o.get("id").getAsString(), o.get("look").getAsString(), o.get("geo").getAsString(), o.get("name").getAsString(), o.get("store").getAsString(), new int[]{Integer.parseInt(c[0]), Integer.parseInt(c[1])}, o.get("kg").getAsDouble(), o.get("carry").getAsDouble()); SHAPE.put(b.look(), b.geo()); BAGS.put(b.id(), ITEMS.register(b.id(), () -> new BagItem(b)));
        }
        for (String s : "exo_g exo_b exo_s exo_r".split(" ")) SHAPE.put(s, "exoframe"); for (String s : "tanks tanks_g".split(" ")) SHAPE.put(s, "tanks"); for (String s : "pack_olive pack_brown pack_black pack_digital".split(" ")) SHAPE.put(s, "pack"); SHAPE.put("chemtop", "chemtop");
    }
    /** шлемы, закрывающие всё лицо: маска под ними не видна, влезает только балаклава или платок */
    public static final java.util.Set<String> CLOSED = java.util.Set.of("heavy", "weld", "moto");
    public static BagItem bag(String id) { var r = id == null ? null : BAGS.get(id); return r == null ? null : r.get(); }
    public static GearItem gear(String id) { var r = id == null ? null : GEAR.get(now(id)); return r == null ? null : r.get(); }
    static final RegistryObject<CreativeModeTab> TAB = TABS.register("armor", () -> CreativeModeTab.builder().title(Component.literal("Броня Зоны")).icon(() -> new ItemStack(VESTS.get("plate_olive").get())).displayItems((p, o) -> {
        VESTS.values().forEach(v -> o.accept(v.get())); BAGS.values().forEach(v -> o.accept(v.get())); GEAR.values().forEach(v -> o.accept(v.get())); o.accept(FILTER.get()); VESTS.forEach((k, v) -> { if (!v.get().rig()) o.accept(SHELL.get().of(k)); }); for (int c = 2; c < 7; c++) o.accept(PLATES.get().of("c" + c)); o.accept(STRAPS.get());
    }).build());

    public static JsonElement read(String f) { try (var r = new InputStreamReader(StalArmor.class.getResourceAsStream("/" + f), StandardCharsets.UTF_8)) { return JsonParser.parseReader(r); } catch (Exception e) { LOG.error(f, e); return new JsonArray(); } }
    public static VestItem byId(String id) { var r = id == null ? null : VESTS.get(now(id)); return r == null ? null : r.get(); }

    public StalArmor() {
        var b = FMLJavaModLoadingContext.get().getModEventBus(); ITEMS.register(b); TABS.register(b); Worn.init(); Conf.load();
        MinecraftForge.EVENT_BUS.register(new Armor()); MinecraftForge.EVENT_BUS.register(new Worn()); MinecraftForge.EVENT_BUS.register(new NpcGear()); MinecraftForge.EVENT_BUS.addListener(this::missing); ru.stalker.stalinv.Wear.RULE = new Rules(); ru.stalker.stalinv.Packs.SUIT = s -> { Looks.Look l = Looks.of(s); return l != null && l.vest() != null ? "4*1x2" : ""; };
        if (ModList.get().isLoaded("stalloot")) b.addListener((FMLCommonSetupEvent e) -> e.enqueueWork(() -> LootLink.init()));
        if (FMLEnvironment.dist.isClient()) ru.tvink.stalarmor.client.Vests.init(b);
    }
}
