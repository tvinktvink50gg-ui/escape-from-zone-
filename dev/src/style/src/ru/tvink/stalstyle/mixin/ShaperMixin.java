package ru.tvink.stalstyle.mixin;

import net.minecraft.client.renderer.block.BlockModelShaper;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** модель блока, когда её спросили, — с полотнами (работает и с ModernFix) */
@Mixin(BlockModelShaper.class)
public abstract class ShaperMixin { @Inject(method = "m_110893_", at = @At("RETURN"), cancellable = true, require = 0, remap = false) private void stalstyle$span(BlockState s, CallbackInfoReturnable<BakedModel> c) { BakedModel a = c.getReturnValue(), b = ru.tvink.stalstyle.StalStyle.Bus.wrap(s, a); if (a != b) c.setReturnValue(b); } }
