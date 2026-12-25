package ru.tvink.stalrefit.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalrefit.client.Spot;

@Mixin(targets = "me.jellysquid.mods.sodium.client.render.chunk.shader.ChunkShaderInterface", remap = false)
public abstract class ShaderUseMixin {
    @Inject(method = "setupState", at = @At("TAIL"), remap = false)
    private void stalrefit$lamps(CallbackInfo ci) { Spot.upload(); }
}
