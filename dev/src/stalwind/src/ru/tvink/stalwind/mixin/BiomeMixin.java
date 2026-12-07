package ru.tvink.stalwind.mixin;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.biome.Biome;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalwind.Zones;

/** Осадки по зонам: дождь / снег / без осадков — поверх биома. Влияет на Pretty Rain, Primal Winter, снег на земле и наши звуки. */
@Mixin(value = Biome.class, remap = false)
public abstract class BiomeMixin {
    @Inject(method = "m_264600_", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalwind$precip(BlockPos pos, CallbackInfoReturnable<Biome.Precipitation> cir) {
        int t = Zones.at(pos);
        if (t == Zones.RAIN) cir.setReturnValue(Biome.Precipitation.RAIN);
        else if (t == Zones.SNOW) cir.setReturnValue(Biome.Precipitation.SNOW);
        else if (t == Zones.NONE) cir.setReturnValue(Biome.Precipitation.NONE);
    }

    @Inject(method = "m_198904_", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalwind$warm(BlockPos pos, CallbackInfoReturnable<Boolean> cir) {
        int t = Zones.at(pos);
        if (t == Zones.SNOW) cir.setReturnValue(false);
        else if (t == Zones.RAIN || t == Zones.NONE) cir.setReturnValue(true);
    }
}
