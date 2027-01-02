package ru.tvink.stalgraf.mixin;

import me.jellysquid.mods.sodium.client.gl.shader.ShaderParser;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalgraf.Patch;

@Mixin(targets = "me.jellysquid.mods.sodium.client.gl.shader.ShaderLoader", remap = false)
public abstract class TextMixin {
    @Inject(method = "getShaderSource", at = @At("RETURN"), cancellable = true, remap = false)
    private static void stalgraf$text(ResourceLocation id, CallbackInfoReturnable<String> ci) { if (id.getPath().contains("block_layer_opaque")) ci.setReturnValue(Patch.apply(id.getPath(), ci.getReturnValue(), s -> String.join("\n", ShaderParser.parseShader(s)))); }
}
