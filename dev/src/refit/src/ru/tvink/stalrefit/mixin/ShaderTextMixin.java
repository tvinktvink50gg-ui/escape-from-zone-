package ru.tvink.stalrefit.mixin;

import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalrefit.client.Spot;

@Mixin(targets = "me.jellysquid.mods.sodium.client.gl.shader.ShaderLoader", remap = false)
public abstract class ShaderTextMixin {
    @Inject(method = "getShaderSource", at = @At("RETURN"), cancellable = true, remap = false)
    private static void stalrefit$cone(ResourceLocation id, CallbackInfoReturnable<String> ci) { if (id.getPath().contains("block_layer_opaque")) { Spot.forget(); ci.setReturnValue(Spot.patch(id.getPath(), ci.getReturnValue())); } }
}
