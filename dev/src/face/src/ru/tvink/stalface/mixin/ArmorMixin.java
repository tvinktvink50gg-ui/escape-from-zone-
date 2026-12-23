package ru.tvink.stalface.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.layers.HumanoidArmorLayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalface.client.Faces;

/** костюм на человеке — это одежда, модель брони поверх не рисуется */
@Mixin(value = HumanoidArmorLayer.class, priority = 800, remap = false)
public class ArmorMixin {
    @Inject(method = "m_117118_", at = @At("HEAD"), cancellable = true, remap = false)
    private void face$armor(PoseStack ps, MultiBufferSource b, LivingEntity e, EquipmentSlot s, int light, HumanoidModel<?> m, CallbackInfo ci) { if (Faces.noArmor(e, s)) ci.cancel(); }
}
