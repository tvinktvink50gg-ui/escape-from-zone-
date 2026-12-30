package ru.tvink.staledit.mixin;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** пока идёт правка, запомнить блок перед заменой */
@Mixin(Level.class)
public abstract class LevelMixin { @Inject(method = "m_6933_", at = @At("HEAD"), remap = false) private void staledit$note(BlockPos p, BlockState s, int f, int n, CallbackInfoReturnable<Boolean> c) { ru.tvink.staledit.Rec.note((Level) (Object) this, p); } }
