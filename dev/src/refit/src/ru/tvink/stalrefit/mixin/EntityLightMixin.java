package ru.tvink.stalrefit.mixin;

import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalrefit.client.Spot;

/** в луче фонаря светлеют и существа (свой фонарь себя не освещает) */
@Mixin(value = EntityRenderer.class, remap = false)
public abstract class EntityLightMixin {
    @Inject(method = "m_114505_", at = @At("RETURN"), cancellable = true, remap = false)
    private void stalrefit$lit(Entity e, float pt, CallbackInfoReturnable<Integer> ci) { int a = ci.getReturnValueI(), b = Spot.light(a, e.getPosition(pt).add(0, e.getBbHeight() * .6, 0), e.getId()); if (a != b) ci.setReturnValue(b); }
}
