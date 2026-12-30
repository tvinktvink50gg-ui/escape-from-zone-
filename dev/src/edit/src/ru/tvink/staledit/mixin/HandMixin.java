package ru.tvink.staledit.mixin;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.*;
import net.minecraft.world.*;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.staledit.Hand;

/** обычные установка и ломание блоков в редакторе тоже отменяются */
@Mixin(ServerPlayerGameMode.class)
public abstract class HandMixin {
    @Shadow(remap = false) @Final protected ServerPlayer f_9245_;
    @Inject(method = "m_7179_", at = @At("HEAD"), remap = false) private void staledit$a(ServerPlayer p, Level l, ItemStack s, InteractionHand h, BlockHitResult r, CallbackInfoReturnable<InteractionResult> c) { Hand.begin(p, r.getBlockPos()); }
    @Inject(method = "m_7179_", at = @At("RETURN"), remap = false) private void staledit$b(ServerPlayer p, Level l, ItemStack s, InteractionHand h, BlockHitResult r, CallbackInfoReturnable<InteractionResult> c) { Hand.end(p); }
    @Inject(method = "m_9280_", at = @At("HEAD"), remap = false) private void staledit$c(BlockPos b, CallbackInfoReturnable<Boolean> c) { Hand.begin(f_9245_, b); }
    @Inject(method = "m_9280_", at = @At("RETURN"), remap = false) private void staledit$d(BlockPos b, CallbackInfoReturnable<Boolean> c) { Hand.end(f_9245_); }
}
