package ru.tvink.stallean.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Pose;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stallean.Lean;

/** Со стороны: тело наклоняется от ступней — голова приходит туда же, где глаза у выглядывающего */
@Mixin(value = PlayerRenderer.class, remap = false)
public abstract class BodyMixin {
    @Inject(method = "m_7523_(Lnet/minecraft/client/player/AbstractClientPlayer;Lcom/mojang/blaze3d/vertex/PoseStack;FFF)V", at = @At("TAIL"), remap = false)
    private void stallean$tilt(AbstractClientPlayer p, PoseStack ps, float age, float bodyYaw, float pt, CallbackInfo ci) {
        float v = Lean.value(p, pt);
        if (v == 0 || p.getPose() == Pose.SWIMMING || Lean.BODY != null && Lean.BODY.test(p)) return;
        float a = (float) Math.toDegrees(Math.asin(Lean.SIDE / Math.max(1f, p.getEyeHeight()))) * v;
        float d = Mth.wrapDegrees(p.getViewYRot(pt) - bodyYaw);                 // корпус повёрнут не туда, куда взгляд, — наклон всё равно вбок от взгляда
        ps.mulPose(Axis.YP.rotationDegrees(-d)); ps.mulPose(Axis.ZP.rotationDegrees(-a)); ps.mulPose(Axis.YP.rotationDegrees(d));
    }
}
