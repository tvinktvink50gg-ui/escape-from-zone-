package ru.tvink.staledit.mixin;

import net.minecraft.client.renderer.LevelRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;

/** камера внутри стены: чанки вокруг рисуем, как для наблюдателя */
@Mixin(LevelRenderer.class)
public abstract class ViewMixin { @ModifyArg(method = "m_109599_", at = @At(value = "INVOKE", target = "Lnet/minecraft/client/renderer/LevelRenderer;m_194338_(Lnet/minecraft/client/Camera;Lnet/minecraft/client/renderer/culling/Frustum;ZZ)V", remap = false), index = 3, remap = false, require = 0) private boolean staledit$see(boolean b) { return b || ru.tvink.staledit.StalEdit.self; } }
