package ru.tvink.stalarmor.mixin;

import net.minecraft.client.model.geom.ModelPart;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import ru.tvink.stalarmor.client.Vests;

@Mixin(targets = "ru.tvink.stalzone.client.GltfSuits", remap = false)
public class GltfMixin {
    @ModifyVariable(method = "render", at = @At("HEAD"), argsOnly = true, remap = false)
    private static ModelPart[] vest$body(ModelPart[] b) { return Vests.suit(b); }
}
