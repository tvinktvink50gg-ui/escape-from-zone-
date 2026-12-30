package ru.tvink.stalloot.mixin;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalloot.client.Swing;

/** у клиента сменился блок: дверь — на анимацию (setBlocksDirty) */
@Mixin(ClientLevel.class)
abstract class DoorMixin { @Inject(method = "m_6550_", at = @At("HEAD"), require = 0, remap = false) private void stalloot$door(BlockPos p, BlockState a, BlockState b, CallbackInfo c) { if (a != b) Swing.change((ClientLevel) (Object) this, p, a, b); } }
