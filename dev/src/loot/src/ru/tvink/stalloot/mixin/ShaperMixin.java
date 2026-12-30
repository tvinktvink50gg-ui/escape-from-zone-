package ru.tvink.stalloot.mixin;

import net.minecraft.client.renderer.block.BlockModelShaper;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** модель двери, которая умеет пропасть, пока полотно идёт (Swing) */
@Mixin(BlockModelShaper.class)
public abstract class ShaperMixin { @Inject(method = "m_110893_", at = @At("RETURN"), cancellable = true, require = 0, remap = false) private void stalloot$door(BlockState s, CallbackInfoReturnable<BakedModel> c) { BakedModel a = c.getReturnValue(), b = ru.tvink.stalloot.client.Swing.wrap(s, a); if (a != b) c.setReturnValue(b); } }
