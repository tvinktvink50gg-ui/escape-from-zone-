package ru.tvink.stalmil;

import net.minecraft.client.model.HumanoidModel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraftforge.client.extensions.common.IClientItemExtensions;

import java.util.function.Consumer;

public class MilSuit extends ArmorItem {
    public enum Cls {
        LIGHT(4, 0.0f, 0.0f, 300), MEDIUM(6, 1.0f, 0.0f, 450), HEAVY(8, 2.5f, 0.1f, 650), HAZMAT(4, 0.0f, 0.0f, 350);
        final int def, dur; final float tough, kb;
        Cls(int def, float tough, float kb, int dur) { this.def = def; this.tough = tough; this.kb = kb; this.dur = dur; }
    }

    final String id;

    public MilSuit(String id, Cls c) {
        super(mat(c), ArmorItem.Type.CHESTPLATE, new Properties().stacksTo(1));
        this.id = id;
    }

    static ArmorMaterial mat(Cls c) {
        return new ArmorMaterial() {
            public int getDurabilityForType(ArmorItem.Type t) { return c.dur; }
            public int getDefenseForType(ArmorItem.Type t) { return c.def; }
            public int getEnchantmentValue() { return 8; }
            public SoundEvent getEquipSound() { return c == Cls.HEAVY ? SoundEvents.ARMOR_EQUIP_IRON : SoundEvents.ARMOR_EQUIP_LEATHER; }
            public Ingredient getRepairIngredient() { return Ingredient.EMPTY; }
            public String getName() { return "stalmil:" + c.name().toLowerCase(); }
            public float getToughness() { return c.tough; }
            public float getKnockbackResistance() { return c.kb; }
        };
    }

    public String getArmorTexture(ItemStack stack, Entity e, EquipmentSlot slot, String type) {
        return "stalmil:textures/models/suit/" + id + ".png";
    }

    public void initializeClient(Consumer<IClientItemExtensions> c) {
        c.accept(new IClientItemExtensions() {
            @Override
            public HumanoidModel<?> getHumanoidArmorModel(LivingEntity e, ItemStack s, EquipmentSlot slot, HumanoidModel<?> def) {
                return MilClient.model(id);
            }
        });
    }
}
