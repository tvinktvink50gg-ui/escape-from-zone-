package ru.tvink.stalrefit.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.tacz.guns.client.model.BedrockAnimatedModel;
import com.tacz.guns.client.model.BedrockGunModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.item.ItemDisplayContext;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalrefit.client.GripHand;

/** левая рука берётся за рукоятку, если она стоит */
@Mixin(targets = "com.tacz.guns.client.model.functional.LeftHandRender", remap = false)
public abstract class LeftHandMixin {
    @Shadow @Final private BedrockAnimatedModel bedrockGunModel;
    @Inject(method = "render(Lcom/mojang/blaze3d/vertex/PoseStack;Lcom/mojang/blaze3d/vertex/VertexConsumer;Lnet/minecraft/world/item/ItemDisplayContext;IILnet/minecraft/client/renderer/MultiBufferSource;)V", at = @At("HEAD"), remap = false)
    private void stalrefit$grip(PoseStack ps, VertexConsumer v, ItemDisplayContext t, int light, int overlay, MultiBufferSource b, CallbackInfo ci) {
        if (t.firstPerson() && bedrockGunModel instanceof BedrockGunModel g) GripHand.apply(ps, g);
    }
}
