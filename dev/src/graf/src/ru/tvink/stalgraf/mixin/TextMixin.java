package ru.tvink.stalgraf.mixin;

import me.jellysquid.mods.sodium.client.gl.shader.*;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import ru.tvink.stalgraf.Patch;

/** Перехват там, где текст берут, а не в самом getShaderSource: там stalrefit (фонари) заканчивает метод сам, и вторая правка в RETURN до дела не доходит. */
@Mixin(value = ShaderLoader.class, remap = false)
public abstract class TextMixin {
    @Redirect(method = "loadShader", at = @At(value = "INVOKE", target = "Lme/jellysquid/mods/sodium/client/gl/shader/ShaderLoader;getShaderSource(Lnet/minecraft/resources/ResourceLocation;)Ljava/lang/String;", remap = false), remap = false)
    private static String stalgraf$text(ResourceLocation id) { String s = ShaderLoader.getShaderSource(id); return id.getPath().contains("block_layer_opaque") ? Patch.apply(id.getPath(), s, t -> String.join("\n", ShaderParser.parseShader(t))) : s; }
}
