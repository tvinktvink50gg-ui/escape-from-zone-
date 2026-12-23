package ru.tvink.stallean.mixin;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stallean.Lean;
import ru.tvink.stallean.Leaner;

/** Глаза выглядывающего игрока — там, куда он наклонился */
@Mixin(value = Entity.class, remap = false)
public abstract class EntityMixin {
    @Inject(method = "m_146892_", at = @At("RETURN"), cancellable = true, remap = false)
    private void stallean$eye(CallbackInfoReturnable<Vec3> c) {
        if (this instanceof Leaner l && l.stallean$lean(1) != 0) c.setReturnValue(c.getReturnValue().add(Lean.offset((Entity) (Object) this, 1)));
    }
    @Inject(method = "m_20299_", at = @At("RETURN"), cancellable = true, remap = false)
    private void stallean$eyeAt(float pt, CallbackInfoReturnable<Vec3> c) {
        if (this instanceof Leaner l && l.stallean$lean(pt) != 0) c.setReturnValue(c.getReturnValue().add(Lean.offset((Entity) (Object) this, pt)));
    }
}
