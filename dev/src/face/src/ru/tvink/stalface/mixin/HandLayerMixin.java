package ru.tvink.stalface.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.layers.ItemInHandLayer;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalface.client.*;

/** своё тело от первого лица: предмет в руке уже нарисован перед камерой */
@Mixin(value = ItemInHandLayer.class, remap = false)
public class HandLayerMixin {
    @Inject(method = "m_6494_(Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/MultiBufferSource;ILnet/minecraft/world/entity/LivingEntity;FFFFFF)V", at = @At("HEAD"), cancellable = true, remap = false)
    private void face$items(PoseStack ps, MultiBufferSource b, int light, LivingEntity e, float a, float c, float d, float f, float g, float h, CallbackInfo ci) { if (FirstPerson.drawing()) ci.cancel(); }

    /** вещи в руках у всех — в настоящую величину, как и от первого лица (stalarms HeldItem); пушки уже нужного размера */
    @Inject(method = "m_117184_", at = @At(value = "INVOKE", target = "Lnet/minecraft/client/renderer/ItemInHandRenderer;m_269530_(Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/item/ItemDisplayContext;ZLcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/MultiBufferSource;I)V"), require = 0, remap = false)
    private void face$size(LivingEntity e, ItemStack st, ItemDisplayContext c, HumanoidArm arm, PoseStack ps, MultiBufferSource b, int light, CallbackInfo ci) { if (e instanceof Player) { float k = HandSize.of(st, e); ps.scale(k, k, k); } }
}
