package ru.tvink.stalrefit.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalrefit.client.Parts;

@Mixin(targets = "com.tacz.guns.client.model.functional.BeamRenderer", remap = false)
public abstract class BeamMixin {
    @Inject(method = "renderLaserBeam", at = @At("HEAD"), cancellable = true, remap = false)
    private static void stalrefit$off(CallbackInfo ci) { if (!Parts.beam) ci.cancel(); }
}
