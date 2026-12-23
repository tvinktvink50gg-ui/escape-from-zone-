package ru.tvink.stalloot;

import com.google.gson.*;
import com.mojang.logging.LogUtils;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.*;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.*;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.living.LivingDropsEvent;
import net.minecraftforge.eventbus.api.*;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.*;
import org.slf4j.Logger;
import ru.stalker.stalinv.Sizes;

/** Добыча Зоны: предметы, которые нельзя держать в руках, ящики для обыска, добыча на полках, бартер. */
@Mod(LootMod.ID)
public class LootMod {
    public static final String ID = "stalloot"; public static final Logger LOG = LogUtils.getLogger();
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, ID); static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, ID); static final DeferredRegister<BlockEntityType<?>> BES = DeferredRegister.create(ForgeRegistries.BLOCK_ENTITY_TYPES, ID); static final DeferredRegister<EntityType<?>> ENTS = DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, ID); static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, ID);
    public static final Map<String, RegistryObject<LootItem>> LOOT = new LinkedHashMap<>(); public static final Map<String, JsonObject> BOXES = new LinkedHashMap<>(); public static final Map<String, RegistryObject<LootBox>> BOX = new LinkedHashMap<>();
    public static final RegistryObject<Item> TOOL = ITEMS.register("placer", Placer::new); public static final RegistryObject<Item> LOCKS = ITEMS.register("locks", LockTool::new); public static final RegistryObject<Block> TABLE = BLOCKS.register("barter_table", BarterTable::new); static final RegistryObject<Item> TABLE_ITEM = ITEMS.register("barter_table", () -> new BlockItem(TABLE.get(), new Item.Properties()));
    static {
        Parts.register(); JsonObject o = read("stalloot_items.json"); for (var e : o.entrySet()) { JsonObject j = e.getValue().getAsJsonObject(); LOOT.put(e.getKey(), ITEMS.register(e.getKey(), () -> j.get("group").getAsString().equals("key") ? new KeyItem(j) : new LootItem(j))); }
        JsonObject b = read("stalloot_boxes.json"); for (var e : b.entrySet()) { JsonObject j = e.getValue().getAsJsonObject(); BOXES.put(e.getKey(), j); BOX.put(e.getKey(), BLOCKS.register(e.getKey(), () -> new LootBox(e.getKey(), j))); ITEMS.register(e.getKey(), () -> new BlockItem(BOX.get(e.getKey()).get(), new Item.Properties())); }
    }
    public static final RegistryObject<BlockEntityType<LootBoxBE>> BE = BES.register("box", () -> BlockEntityType.Builder.of(LootBoxBE::new, BOX.values().stream().map(RegistryObject::get).toArray(Block[]::new)).build(null));
    public static final RegistryObject<EntityType<LootEntity>> LOOSE = ENTS.register("loose", () -> EntityType.Builder.<LootEntity>of(LootEntity::new, MobCategory.MISC).sized(.35f, .25f).clientTrackingRange(5).updateInterval(4).build("loose"));
    static final RegistryObject<CreativeModeTab> TAB = TABS.register("tab", () -> CreativeModeTab.builder().title(Component.literal("Добыча Зоны")).icon(() -> new ItemStack(LOOT.get("samovar").get())).displayItems((p, out) -> { out.accept(TOOL.get()); out.accept(LOCKS.get()); out.accept(TABLE_ITEM.get()); BOX.values().forEach(b -> out.accept(b.get())); LOOT.values().forEach(i -> { if (!(i.get() instanceof KeyItem)) out.accept(i.get()); }); }).build());

    static final RegistryObject<CreativeModeTab> TAB_PARTS = TABS.register("gun_parts", () -> CreativeModeTab.builder().title(Component.literal("Части оружия")).icon(() -> Parts.ITEMS.get("receiver").get().of("ak74m")).displayItems((p, out) -> Parts.all().forEach(out::accept)).build());

    static JsonObject read(String f) { try (Reader r = new InputStreamReader(LootMod.class.getResourceAsStream("/" + f), StandardCharsets.UTF_8)) { return JsonParser.parseReader(r).getAsJsonObject(); } catch (Exception e) { throw new RuntimeException("[stalloot] " + f, e); } }

    public LootMod() {
        IEventBus b = FMLJavaModLoadingContext.get().getModEventBus(); BLOCKS.register(b); ITEMS.register(b); BES.register(b); ENTS.register(b); TABS.register(b); ru.tvink.stalloot.gate.Gates.init(b); Net.init(); MinecraftForge.EVENT_BUS.register(this); MinecraftForge.EVENT_BUS.register(Rooms.class); b.addListener((FMLCommonSetupEvent e) -> { Keys.load(); Tables.load(); Parts.load(); Barter.load(); });
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalloot.client.ClientInit.init(b));
    }

    /** брошенная громоздкая добыча не парит, а лежит на земле */
    @SubscribeEvent(priority = EventPriority.LOW) public void drop(EntityJoinLevelEvent e) {
        if (e.getLevel().isClientSide || e.loadedFromDisk() || !(e.getEntity() instanceof ItemEntity it) || !Sizes.bulky(it.getItem())) return; ServerLevel w = (ServerLevel) e.getLevel(); ItemStack t = it.getItem().copy(); var p = it.position(); var v = it.getDeltaMovement(); e.setCanceled(true);
        w.getServer().tell(new net.minecraft.server.TickTask(w.getServer().getTickCount(), () -> { LootEntity x = LootEntity.of(w, p.x, p.y, p.z, t, w.random.nextFloat() * 360); x.setDeltaMovement(v); w.addFreshEntity(x); }));
    }

    static final String[][] PARTS = {{"pseudodog", "pseudodog_hide", "45"}, {"psydog", "pseudodog_hide", "35"}, {"blinddog", "dog_tail", "50"}, {"dog", "dog_tail", "45"}, {"boar", "boar_hoof", "50"}, {"kaban", "boar_hoof", "50"}, {"flesh", "eye_jar", "40"}, {"plot", "eye_jar", "40"}, {"bloodsucker", "tentacles", "60"}, {"krovosos", "tentacles", "60"}, {"snork", "snork_foot", "50"}, {"chimera", "chimera_claw", "85"}, {"himera", "chimera_claw", "85"}, {"controller", "brain_jar", "75"}, {"kontroler", "brain_jar", "75"}};
    /** части мутантов */
    @SubscribeEvent public void parts(LivingDropsEvent e) {
        LivingEntity m = e.getEntity(); if (m.level().isClientSide || m instanceof net.minecraft.world.entity.player.Player) return; String id = EntityType.getKey(m.getType()).getPath(); if (EntityType.getKey(m.getType()).getNamespace().equals("minecraft")) return;
        for (String[] q : PARTS) if (id.contains(q[0])) { if (m.getRandom().nextInt(100) < Integer.parseInt(q[2])) e.getDrops().add(new ItemEntity(m.level(), m.getX(), m.getY() + .3, m.getZ(), new ItemStack(LOOT.get(q[1]).get()))); return; }
    }
    /** НПС роняет пушку частями: после stalraid (HIGH), до тела (LOW) */
    @SubscribeEvent public void gunParts(LivingDropsEvent e) { Parts.drops(e); }
    @SubscribeEvent public void commands(RegisterCommandsEvent e) { Barter.commands(e.getDispatcher()); Tables.commands(e.getDispatcher()); }
}
