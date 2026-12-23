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

/** «Броня Зоны»: бронежилеты поверх костюма — у игроков и НПС. */
@Mod("stalarmor")
public final class StalArmor {
    public static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("stalarmor");
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalarmor");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalarmor");
    public static final Map<String, RegistryObject<VestItem>> VESTS = new LinkedHashMap<>();
    public static final RegistryObject<PartItem> SHELL = ITEMS.register("part_shell", () -> new PartItem("shell")), PLATES = ITEMS.register("part_plates", () -> new PartItem("plates")), STRAPS = ITEMS.register("part_straps", () -> new PartItem("straps"));
    static {
        int n = 0;
        for (JsonElement e : read("stalarmor_vests.json").getAsJsonArray()) {
            JsonObject o = e.getAsJsonObject(); var v = new VestItem.Vest(n++, o.get("id").getAsString(), o.get("geo").getAsString(), o.get("name").getAsString(), o.get("cls").getAsInt(), o.get("kg").getAsDouble(), o.get("hp").getAsInt());
            VESTS.put(v.id(), ITEMS.register(v.id(), () -> new VestItem(v)));
        }
    }
    public static final Map<String, RegistryObject<GearItem>> GEAR = new LinkedHashMap<>();
    /** ид → форма: и для надеваемого, и для встроенного */
    public static final Map<String, String> SHAPE = new java.util.HashMap<>();
    public static final RegistryObject<FilterItem> FILTER = ITEMS.register("filter", FilterItem::new);
    static {
        for (JsonElement e : read("stalarmor_gear.json").getAsJsonArray()) {
            JsonObject o = e.getAsJsonObject(); var g = new GearItem.Gear(o.get("id").getAsString(), o.get("geo").getAsString(), o.get("kind").getAsString(), o.get("name").getAsString(), o.get("v").getAsInt(), o.get("kg").getAsDouble(), o.get("hp").getAsInt()); SHAPE.put(g.id(), g.geo());
            if (!g.kind().equals("own")) GEAR.put(g.id(), ITEMS.register(g.id(), () -> new GearItem(g)));
        }
        for (String s : "exo_g exo_b exo_s exo_r".split(" ")) SHAPE.put(s, "exoframe"); for (String s : "tanks tanks_g".split(" ")) SHAPE.put(s, "tanks"); for (String s : "pack_olive pack_brown pack_black pack_digital".split(" ")) SHAPE.put(s, "pack"); SHAPE.put("chemtop", "chemtop");
    }
    public static GearItem gear(String id) { var r = id == null ? null : GEAR.get(id); return r == null ? null : r.get(); }
    static final RegistryObject<CreativeModeTab> TAB = TABS.register("armor", () -> CreativeModeTab.builder().title(Component.literal("Броня Зоны")).icon(() -> new ItemStack(VESTS.get("carrier_olive").get())).displayItems((p, o) -> {
        VESTS.values().forEach(v -> o.accept(v.get())); GEAR.values().forEach(v -> o.accept(v.get())); o.accept(FILTER.get()); VESTS.keySet().forEach(k -> o.accept(SHELL.get().of(k))); for (int c = 2; c < 7; c++) o.accept(PLATES.get().of("c" + c)); o.accept(STRAPS.get());
    }).build());

    public static JsonElement read(String f) { try (var r = new InputStreamReader(StalArmor.class.getResourceAsStream("/" + f), StandardCharsets.UTF_8)) { return JsonParser.parseReader(r); } catch (Exception e) { LOG.error(f, e); return new JsonArray(); } }
    public static VestItem byId(String id) { var r = VESTS.get(id); return r == null ? null : r.get(); }

    public StalArmor() {
        var b = FMLJavaModLoadingContext.get().getModEventBus(); ITEMS.register(b); TABS.register(b); Worn.init(); Conf.load();
        MinecraftForge.EVENT_BUS.register(new Armor()); MinecraftForge.EVENT_BUS.register(new Worn()); MinecraftForge.EVENT_BUS.register(new NpcGear()); ru.stalker.stalinv.Sizes.BUILT_IN = (p, slot) -> (slot.equals("mask") || slot.equals("helmet")) && Looks.sealed(p);
        if (ModList.get().isLoaded("stalloot")) b.addListener((FMLCommonSetupEvent e) -> e.enqueueWork(() -> LootLink.init()));
        if (FMLEnvironment.dist.isClient()) ru.tvink.stalarmor.client.Vests.init(b);
    }
}
