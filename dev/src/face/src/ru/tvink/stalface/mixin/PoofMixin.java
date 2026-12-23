package ru.tvink.stalface.mixin;

import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalface.client.Faces;

/** от человека остаётся тело — белого облачка нет */
@Mixin(value = LivingEntity.class, remap = false)
public class PoofMixin {
    @Inject(method = "m_147246_", at = @At("HEAD"), cancellable = true, remap = false)
    private void face$poof(CallbackInfo ci) { if (Faces.human((LivingEntity) (Object) this)) ci.cancel(); }
}
