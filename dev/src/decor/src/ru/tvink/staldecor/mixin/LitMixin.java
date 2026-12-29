package ru.tvink.staldecor.mixin;

import net.minecraft.world.level.chunk.*;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;

/** Вторая половина ReadMixin: при загрузке движок света снимает и ставит отметку «свет готов», и это тоже считалось изменением. */
@Mixin(ImposterProtoChunk.class)
abstract class LitMixin {
    @Redirect(method = "m_8094_", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/chunk/LevelChunk;m_8094_(Z)V"), require = 0, remap = false)
    private void staldecor$lit(LevelChunk c, boolean v) { boolean u = c.isUnsaved(); c.setLightCorrect(v); if (!u) c.setUnsaved(false); }
}
