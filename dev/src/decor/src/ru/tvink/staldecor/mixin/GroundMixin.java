package ru.tvink.staldecor.mixin;

import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.staldecor.Soft;

/** Земля stalflora сглаживает склоны, но наших пород, троп и щебня не знала: рядом с ними склон обрывался торчащим клином, а борта карьера стояли лесенкой. */
@Mixin(targets = "ru.tvink.stalflora.GroundShape", remap = false)
public abstract class GroundMixin {
    @Inject(method = "isGround", at = @At("HEAD"), cancellable = true, remap = false)
    private static void staldecor$soft(BlockState s, CallbackInfoReturnable<Boolean> ci) { if (Soft.is(s)) ci.setReturnValue(true); }
    @Inject(method = "free", at = @At("HEAD"), cancellable = true, remap = false)
    private static void staldecor$layer(BlockState s, CallbackInfoReturnable<Boolean> ci) { if (Soft.layer(s)) ci.setReturnValue(false); }
    @Inject(method = "corner", at = @At("HEAD"), cancellable = true, remap = false)
    private static void staldecor$corner(BlockGetter l, int[] t, int dx, int dz, int x, int z, CallbackInfoReturnable<Float> ci) { float f = Soft.corner(l, t, dx, dz, x, z); if (f != Soft.ASK) ci.setReturnValue(f); }
}
