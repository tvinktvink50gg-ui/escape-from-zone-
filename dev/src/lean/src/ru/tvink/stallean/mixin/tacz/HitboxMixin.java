package ru.tvink.stallean.mixin.tacz;

import com.tacz.guns.util.HitboxHelper;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stallean.Lean;

/** По выглянувшему можно попасть: коробка тянется в сторону наклона */
@Mixin(value = HitboxHelper.class, remap = false)
public abstract class HitboxMixin {
    @Inject(method = "getFixedBoundingBox", at = @At("RETURN"), cancellable = true, remap = false)
    private static void stallean$box(Entity e, Entity owner, CallbackInfoReturnable<AABB> c) {
        Vec3 d = Lean.offset(e, 1);
        if (d != Vec3.ZERO) c.setReturnValue(c.getReturnValue().expandTowards(d.x, 0, d.z));
    }
}
