package ru.tvink.staldecor.mixin;

import net.minecraft.server.level.ChunkHolder;
import net.minecraft.world.level.chunk.ChunkAccess;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import ru.tvink.staldecor.Fresh;

/** см. Fresh: готовый свет, принятый из файла, — не изменение */
@Mixin(ChunkHolder.class)
abstract class HolderMixin {
    @Redirect(method = "m_140036_", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/chunk/ChunkAccess;m_8092_(Z)V"), require = 0, remap = false)
    private void staldecor$light(ChunkAccess c, boolean v) { if (Fresh.dirty(c)) c.setUnsaved(v); }
}
