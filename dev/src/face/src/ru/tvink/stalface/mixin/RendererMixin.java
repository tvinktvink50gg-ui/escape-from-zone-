package ru.tvink.stalface.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalface.client.Faces;

/** рост персонажа */
@Mixin(value = PlayerRenderer.class, remap = false)
public class RendererMixin {
    @Inject(method = "m_7546_(Lnet/minecraft/client/player/AbstractClientPlayer;Lcom/mojang/blaze3d/vertex/PoseStack;F)V", at = @At("TAIL"), remap = false)
    private void face$size(AbstractClientPlayer p, PoseStack ps, float pt, CallbackInfo ci) { float s = Faces.size(p); if (s != 1) ps.scale(s, s, s); }
}
