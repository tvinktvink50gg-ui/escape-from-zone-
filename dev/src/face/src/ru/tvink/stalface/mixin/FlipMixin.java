package ru.tvink.stalface.mixin;

import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalface.client.Faces;

/** игрок падает сам (Skel.die) — ванильный завал набок выключен */
@Mixin(value = LivingEntityRenderer.class, remap = false)
public class FlipMixin {
    @Inject(method = "m_6441_", at = @At("HEAD"), cancellable = true, remap = false)
    private void face$flip(LivingEntity e, CallbackInfoReturnable<Float> ci) { if (e instanceof Player && Faces.human(e)) ci.setReturnValue(0f); }
}
