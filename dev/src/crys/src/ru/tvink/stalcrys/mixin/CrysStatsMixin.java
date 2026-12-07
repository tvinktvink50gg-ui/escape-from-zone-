package ru.tvink.stalcrys.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalarts.Art;
import ru.tvink.stalarts.ArtStats;
import ru.tvink.stalcrys.Crys;

@Mixin(value = ArtStats.class, remap = false)
public abstract class CrysStatsMixin {
    @Inject(method = "defaults", at = @At("HEAD"), cancellable = true, remap = false)
    private static void stalcrys$defaults(Art a, CallbackInfoReturnable<float[]> cir) {
        if (a != null && (a == Crys.GRAVI || a == Crys.PSI)) cir.setReturnValue(Crys.stats(a));
    }
}
