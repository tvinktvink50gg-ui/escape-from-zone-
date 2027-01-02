package ru.tvink.stalgraf.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.LevelRenderer;
import org.joml.Matrix4f;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalgraf.Air;

/** облака рисует небо (sky.fsh) одним проходом — прежние 16 слоёв не нужны */
@Mixin(value = LevelRenderer.class, remap = false)
public abstract class CloudMixin {
    @Inject(method = "m_253054_", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalgraf$clouds(PoseStack p, Matrix4f m, float t, double x, double y, double z, CallbackInfo ci) { if (Air.sky()) ci.cancel(); }
}
