package ru.tvink.stalvest;

import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraftforge.event.BuildCreativeModeTabContentsEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

/** Свои бронежилеты: сталкерский самодельный и штурмовой «Гранит». Модели рисует stalzone. */
@Mod("stalvest")
public class StalVest {
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalvest");

    enum Mat implements ArmorMaterial {
        STALKER("stalvest:stalker", 260, 6, 1.0f, 0.0f, 10),
        GRANIT("stalvest:granit", 480, 8, 3.0f, 0.1f, 6);
        final String name; final int dur, def, ench; final float tough, kb;
        Mat(String n, int dur, int def, float tough, float kb, int ench) { this.name = n; this.dur = dur; this.def = def; this.tough = tough; this.kb = kb; this.ench = ench; }
        public int getDurabilityForType(ArmorItem.Type t) { return dur; }
        public int getDefenseForType(ArmorItem.Type t) { return t == ArmorItem.Type.CHESTPLATE ? def : 0; }
        public int getEnchantmentValue() { return ench; }
        public SoundEvent getEquipSound() { return SoundEvents.ARMOR_EQUIP_IRON; }
        public Ingredient getRepairIngredient() { return Ingredient.of(Items.IRON_INGOT); }
        public String getName() { return name; }
        public float getToughness() { return tough; }
        public float getKnockbackResistance() { return kb; }
    }

    static final RegistryObject<Item> STALKER = ITEMS.register("stalker_vest", () -> new ArmorItem(Mat.STALKER, ArmorItem.Type.CHESTPLATE, new Item.Properties()));
    static final RegistryObject<Item> GRANIT = ITEMS.register("granit_vest", () -> new ArmorItem(Mat.GRANIT, ArmorItem.Type.CHESTPLATE, new Item.Properties()));

    public StalVest() {
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        ITEMS.register(bus);
        bus.addListener(StalVest::tab);
    }

    static void tab(BuildCreativeModeTabContentsEvent e) {
        if ("combat".equals(e.getTabKey().location().getPath())) { e.accept(STALKER); e.accept(GRANIT); }
    }
}
