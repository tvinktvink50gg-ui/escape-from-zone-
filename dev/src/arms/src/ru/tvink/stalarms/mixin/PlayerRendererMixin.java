package ru.tvink.stalarms.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalarms.ArmsRender;

/**
 * Рука от первого лица рисуется через PlayerRenderer.renderRightHand / renderLeftHand —
 * и ванильная (пустая рука), и TACZ (руки на оружии, RenderHelper.renderFirstPersonArm). Подменяем обе.
 */
@Mixin(value = PlayerRenderer.class, remap = false)
public abstract class PlayerRendererMixin {
    @Inject(method = "m_117770_", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalarms$right(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, CallbackInfo ci) {
        if (ArmsRender.render((PlayerRenderer) (Object) this, ps, buf, light, pl, true)) ci.cancel();
    }

    @Inject(method = "m_117813_", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalarms$left(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, CallbackInfo ci) {
        if (ArmsRender.render((PlayerRenderer) (Object) this, ps, buf, light, pl, false)) ci.cancel();
    }
}
