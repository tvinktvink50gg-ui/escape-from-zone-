package ru.tvink.staldecor.mixin;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.pathfinder.*;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.staldecor.Walk;

/** Тонкие стенки и мебель других модов игра считает пустым местом и ведёт путь сквозь них. */
@Mixin(WalkNodeEvaluator.class)
abstract class PathMixin {
    @Inject(method = "m_77643_", at = @At("RETURN"), cancellable = true, require = 0, remap = false)
    private static void staldecor$thin(BlockGetter l, BlockPos p, CallbackInfoReturnable<BlockPathTypes> c) { if (c.getReturnValue() == BlockPathTypes.OPEN) { BlockPathTypes t = Walk.other(l, p, l.getBlockState(p)); if (t != null) c.setReturnValue(t); } }
}
