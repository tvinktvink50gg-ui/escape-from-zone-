package ru.tvink.stalgraf.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalgraf.Uniforms;

@Mixin(targets = "me.jellysquid.mods.sodium.client.render.chunk.shader.ChunkShaderInterface", remap = false)
public abstract class UseMixin {
    @Inject(method = "setupState", at = @At("TAIL"), remap = false)
    private void stalgraf$use(CallbackInfo ci) { Uniforms.upload(); }
}
