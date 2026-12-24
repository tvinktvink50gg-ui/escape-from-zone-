package ru.tvink.stalface.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.layers.ItemInHandLayer;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalface.client.FirstPerson;

/** своё тело от первого лица: предмет в руке уже нарисован перед камерой */
@Mixin(value = ItemInHandLayer.class, remap = false)
public class HandLayerMixin {
    @Inject(method = "m_6494_(Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/MultiBufferSource;ILnet/minecraft/world/entity/LivingEntity;FFFFFF)V", at = @At("HEAD"), cancellable = true, remap = false)
    private void face$items(PoseStack ps, MultiBufferSource b, int light, LivingEntity e, float a, float c, float d, float f, float g, float h, CallbackInfo ci) { if (FirstPerson.drawing()) ci.cancel(); }
}
