package ru.tvink.stalarms.mixin.tacz;

import com.tacz.guns.client.renderer.item.GunItemRendererWrapper;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalarms.GunHooks;

@Mixin(value = GunItemRendererWrapper.class, remap = false)
public abstract class GunRenderMixin {
    @Inject(method = "renderFirstPerson", at = @At("RETURN"), remap = false)
    private void stalarms$done(CallbackInfo ci) { GunHooks.done(); }
}
