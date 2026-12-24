package ru.tvink.stalrefit.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/** tacz-mesh-loader хранит готовую пушку отдельно для каждого уровня света (не больше 8) и при новом уровне грузит её заново.
 *  Вспышка выстрела перебирает уровни подряд — отсюда рывки. Округляем свет до 5 ступеней: нужные копии всегда под рукой. */
@Mixin(targets = "com.example.taczmeshloader.core.PolyMeshModel", remap = false)
public class GunLightMixin {
    private static int stalrefit$step(int v) { return v >= 14 ? 15 : v >= 10 ? 12 : v >= 6 ? 8 : v >= 2 ? 4 : 0; }

    @ModifyVariable(method = {"renderCutoutOnly", "renderTranslucentOnly"}, at = @At("HEAD"), argsOnly = true, ordinal = 0, remap = false, require = 0)
    private int stalrefit$light(int light) {
        if (ru.tvink.stalrefit.GunGpu.on()) return light;                    // одна копия на любой свет — округлять незачем
        int block = stalrefit$step((light >> 4) & 15), sky = stalrefit$step((light >> 20) & 15);
        return block << 4 | sky << 20;
    }
}
