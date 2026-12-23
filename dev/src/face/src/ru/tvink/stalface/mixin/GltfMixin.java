package ru.tvink.stalface.mixin;

import net.minecraft.client.model.geom.ModelPart;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalface.client.Faces;

/** костюм stalzone (glb): маска и капюшон не рисуются, если лицо открыто */
@Mixin(targets = "ru.tvink.stalzone.client.GltfSuits", remap = false)
public class GltfMixin {
    @ModifyVariable(method = "render", at = @At("HEAD"), argsOnly = true, remap = false)
    private static ModelPart[] face$head(ModelPart[] b) { return Faces.suit(b); }

    /** вместо костюма — человек в одежде */
    @Inject(method = "render", at = @At("HEAD"), cancellable = true, remap = false)
    private static void face$body(CallbackInfo ci) { if (Faces.hide(false, null, -1)) ci.cancel(); }
}
