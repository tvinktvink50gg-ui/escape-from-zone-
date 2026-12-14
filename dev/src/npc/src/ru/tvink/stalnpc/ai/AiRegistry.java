package ru.tvink.stalnpc.ai;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.Item;
import net.minecraftforge.event.BuildCreativeModeTabContentsEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegisterEvent;

/** Регистрация гранаты (предмет + сущность). Шина мода. */
@Mod.EventBusSubscriber(modid = "stalnpc", bus = Mod.EventBusSubscriber.Bus.MOD)
public final class AiRegistry {
    private AiRegistry() {}
    public static final ResourceLocation GRENADE = new ResourceLocation("stalnpc", "grenade");
    public static EntityType<GrenadeEntity> GRENADE_TYPE;
    public static Item GRENADE_ITEM;
    public static final ResourceLocation FLASH = new ResourceLocation("stalnpc", "flashbang");
    public static EntityType<FlashEntity> FLASH_TYPE;
    public static Item FLASH_ITEM;
    public static final ResourceLocation SMOKE = new ResourceLocation("stalnpc", "smoke");
    public static EntityType<SmokeEntity> SMOKE_TYPE;
    public static Item SMOKE_ITEM;
    public static final ResourceLocation TRIP = new ResourceLocation("stalnpc", "tripwire");
    public static EntityType<TripwireEntity> TRIP_TYPE;

    @SubscribeEvent
    public static void register(RegisterEvent e) {
        e.register(ForgeRegistries.Keys.ITEMS, h -> {
            GRENADE_ITEM = new GrenadeItem(new Item.Properties().stacksTo(8), false);
            h.register(GRENADE, GRENADE_ITEM);
            FLASH_ITEM = new GrenadeItem(new Item.Properties().stacksTo(8), true);
            h.register(FLASH, FLASH_ITEM);
            SMOKE_ITEM = new GrenadeItem(new Item.Properties().stacksTo(8), false).smoke();
            h.register(SMOKE, SMOKE_ITEM);
        });
        e.register(ForgeRegistries.Keys.ENTITY_TYPES, h -> {
            GRENADE_TYPE = EntityType.Builder.<GrenadeEntity>of(GrenadeEntity::new, MobCategory.MISC)
                    .sized(0.25f, 0.25f).clientTrackingRange(6).updateInterval(2).build(GRENADE.toString());
            h.register(GRENADE, GRENADE_TYPE);
            FLASH_TYPE = EntityType.Builder.<FlashEntity>of(FlashEntity::new, MobCategory.MISC)
                    .sized(0.25f, 0.25f).clientTrackingRange(6).updateInterval(2).build(FLASH.toString());
            h.register(FLASH, FLASH_TYPE);
            SMOKE_TYPE = EntityType.Builder.<SmokeEntity>of(SmokeEntity::new, MobCategory.MISC)
                    .sized(0.25f, 0.25f).clientTrackingRange(6).updateInterval(2).build(SMOKE.toString());
            h.register(SMOKE, SMOKE_TYPE);
            TRIP_TYPE = EntityType.Builder.<TripwireEntity>of(TripwireEntity::new, MobCategory.MISC)
                    .sized(0.4f, 0.25f).clientTrackingRange(6).updateInterval(20).build(TRIP.toString());
            h.register(TRIP, TRIP_TYPE);
        });
    }

    @SubscribeEvent
    public static void tabs(BuildCreativeModeTabContentsEvent e) {
        if (e.getTabKey().location().getPath().equals("combat")) { e.accept(GRENADE_ITEM); e.accept(FLASH_ITEM); e.accept(SMOKE_ITEM); }
    }
}
