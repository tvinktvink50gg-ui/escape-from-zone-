package ru.tvink.stalrefit.mixin;

import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalrefit.client.Spot;

/** частицы и блоки со своим рисованием (ящики, шлюзы) в луче фонаря */
@Mixin(value = LevelRenderer.class, remap = false)
public abstract class WorldLightMixin {
    @Inject(method = "m_109541_", at = @At("RETURN"), cancellable = true, remap = false)
    private static void stalrefit$lit(BlockAndTintGetter w, BlockPos p, CallbackInfoReturnable<Integer> ci) { if (!(w instanceof ClientLevel) || !RenderSystem.isOnRenderThread()) return; int a = ci.getReturnValueI(), b = Spot.light(a, Vec3.atCenterOf(p), -1); if (a != b) ci.setReturnValue(b); }
}
