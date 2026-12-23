package ru.tvink.stalmut;

import com.google.gson.*;
import com.mojang.logging.LogUtils;
import java.nio.file.*;
import java.util.*;
import java.util.function.Supplier;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.item.*;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.*;
import net.minecraftforge.event.entity.*;
import net.minecraftforge.eventbus.api.*;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLPaths;
import net.minecraftforge.network.*;
import net.minecraftforge.network.simple.SimpleChannel;
import net.minecraftforge.registries.*;
import org.slf4j.Logger;

@Mod(StalMut.MODID)
public class StalMut {
    public static final String MODID = "stalmut"; public static final Logger LOG = LogUtils.getLogger();
    static final DeferredRegister<EntityType<?>> ENTITIES = DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, MODID); static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, MODID); static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MODID);
    public static final Map<Kind, RegistryObject<EntityType<Mutant>>> TYPES = new EnumMap<>(Kind.class); public static final Map<Kind, RegistryObject<Item>> EGGS = new EnumMap<>(Kind.class);
    static { for (Kind k : Kind.values()) { var t = ENTITIES.register(k.id, () -> EntityType.Builder.<Mutant>of(Mutant::new, MobCategory.MONSTER).sized(k.w, k.h).clientTrackingRange(10).updateInterval(2).build(k.id)); TYPES.put(k, t); EGGS.put(k, ITEMS.register(k.id + "_spawn_egg", () -> new ForgeSpawnEggItem(t, k.egg1, k.egg2, new Item.Properties()))); } }
    public static final RegistryObject<EntityType<Shot>> SHOT = ENTITIES.register("shot", () -> EntityType.Builder.<Shot>of(Shot::new, MobCategory.MISC).sized(.5f, .5f).clientTrackingRange(6).updateInterval(2).build("shot"));
    static final RegistryObject<CreativeModeTab> TAB = TABS.register("mutants", () -> CreativeModeTab.builder().title(Component.literal("Мутанты Зоны")).icon(() -> new ItemStack(EGGS.get(Kind.SNORK).get())).displayItems((p, o) -> EGGS.values().forEach(e -> o.accept(e.get()))).build());

    static final String V = "2"; static final SimpleChannel CH = NetworkRegistry.newSimpleChannel(new ResourceLocation(MODID, "main"), () -> V, NetworkRegistry.acceptMissingOr(V), NetworkRegistry.acceptMissingOr(V));
    /** что видит игрок: psi — пси-удар (сила 0…1), shake — тряска, fear — рёв химеры */
    public record Fx(String type, float power, int ticks, int entity) {
        static void enc(Fx m, FriendlyByteBuf b) { b.writeUtf(m.type, 16); b.writeFloat(m.power); b.writeVarInt(m.ticks); b.writeVarInt(m.entity); } static Fx dec(FriendlyByteBuf b) { return new Fx(b.readUtf(16), b.readFloat(), b.readVarInt(), b.readVarInt()); }
        static void run(Fx m, Supplier<NetworkEvent.Context> c) { c.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalmut.client.Effects.on(m))); c.get().setPacketHandled(true); }
    }
    static void fx(ServerPlayer p, String t, float power, int ticks, Entity e) { CH.send(PacketDistributor.PLAYER.with(() -> p), new Fx(t, power, ticks, e == null ? -1 : e.getId())); }

    public StalMut() {
        IEventBus b = FMLJavaModLoadingContext.get().getModEventBus(); ENTITIES.register(b); ITEMS.register(b); TABS.register(b); Sounds.REG.register(b); CH.registerMessage(0, Fx.class, Fx::enc, Fx::dec, Fx::run); config(); MinecraftForge.EVENT_BUS.register(this); Compat.init();
        b.addListener((EntityAttributeCreationEvent e) -> { for (Kind k : Kind.values()) e.put(TYPES.get(k).get(), Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, k.hp).add(Attributes.ATTACK_DAMAGE, k.dmg).add(Attributes.MOVEMENT_SPEED, k.run).add(Attributes.ARMOR, k.armor).add(Attributes.KNOCKBACK_RESISTANCE, k.kb).add(Attributes.FOLLOW_RANGE, 48).build()); });
        b.addListener((SpawnPlacementRegisterEvent e) -> { for (Kind k : Kind.values()) e.register(TYPES.get(k).get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Monster::checkAnyLightMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE); });
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalmut.client.MutClient.init(b));
    }
    /** старые тушканы стали крысами */
    @SubscribeEvent public void missing(MissingMappingsEvent e) { e.getMappings(ForgeRegistries.Keys.ENTITY_TYPES, MODID).forEach(m -> { if (m.getKey().getPath().equals("tushkan")) m.remap(TYPES.get(Kind.RAT).get()); }); e.getMappings(ForgeRegistries.Keys.ITEMS, MODID).forEach(m -> { if (m.getKey().getPath().startsWith("tushkan")) m.remap(EGGS.get(Kind.RAT).get()); }); e.getMappings(ForgeRegistries.Keys.SOUND_EVENTS, MODID).forEach(m -> { if (m.getKey().getPath().startsWith("tushkan")) m.ignore(); }); }

    /** config/stalmut.json: здоровье, урон и скорость каждого вида */
    static void config() {
        Path f = FMLPaths.CONFIGDIR.get().resolve("stalmut.json"); Gson g = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create();
        try { JsonObject o = Files.exists(f) ? JsonParser.parseString(Files.readString(f)).getAsJsonObject() : new JsonObject(); for (Kind k : Kind.values()) { JsonObject q = o.has(k.id) ? o.getAsJsonObject(k.id) : new JsonObject(); if (q.has("hp")) k.hp = q.get("hp").getAsDouble(); if (q.has("damage")) k.dmg = q.get("damage").getAsDouble(); if (q.has("run")) k.run = q.get("run").getAsDouble(); q.addProperty("_name", k.title); q.addProperty("hp", k.hp); q.addProperty("damage", k.dmg); q.addProperty("run", k.run); o.add(k.id, q); } Files.writeString(f, g.toJson(o)); } catch (Exception e) { LOG.error("[мутанты] config/stalmut.json", e); }
    }
}
