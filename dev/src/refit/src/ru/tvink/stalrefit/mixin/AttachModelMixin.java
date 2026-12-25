package ru.tvink.stalrefit.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.tacz.guns.client.model.BedrockAttachmentModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalrefit.client.Parts;

/** стекло фонаря горит, только когда он включён; ноги сошек — сложены или стоят; луч ЛЦУ — по переключателю */
@Mixin(value = BedrockAttachmentModel.class, remap = false)
public abstract class AttachModelMixin {
    @Inject(method = "render(Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/item/ItemStack;Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/world/item/ItemDisplayContext;Lnet/minecraft/client/renderer/RenderType;IIFLnet/minecraft/client/renderer/MultiBufferSource;)V", at = @At("HEAD"), remap = false)
    private void stalrefit$state(ItemStack part, ItemStack gun, PoseStack ps, ItemDisplayContext t, RenderType rt, int light, int overlay, float alpha, MultiBufferSource b, CallbackInfo ci) { Parts.state((BedrockAttachmentModel) (Object) this, gun, t); }
}
