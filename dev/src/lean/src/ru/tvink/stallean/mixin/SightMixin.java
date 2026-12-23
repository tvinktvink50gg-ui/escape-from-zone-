package ru.tvink.stallean.mixin;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stallean.Leaner;

/** Выглянул из-за угла — его голову видно (НПС и мутанты), хотя сам он за стеной */
@Mixin(value = LivingEntity.class, remap = false)
public abstract class SightMixin {
    @Inject(method = "m_142582_", at = @At("RETURN"), cancellable = true, remap = false)
    private void stallean$sees(Entity e, CallbackInfoReturnable<Boolean> c) {
        LivingEntity me = (LivingEntity) (Object) this;
        if (c.getReturnValue() || !(e instanceof Leaner l) || l.stallean$lean(1) == 0 || e.level() != me.level()) return;
        Vec3 a = me.getEyePosition(), b = e.getEyePosition();
        if (a.distanceToSqr(b) > 128 * 128) return;
        c.setReturnValue(me.level().clip(new ClipContext(a, b, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, me)).getType() == HitResult.Type.MISS);
    }
}
