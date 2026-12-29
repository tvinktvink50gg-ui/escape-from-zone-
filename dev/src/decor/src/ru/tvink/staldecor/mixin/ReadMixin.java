package ru.tvink.staldecor.mixin;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.*;
import net.minecraft.world.level.chunk.storage.ChunkSerializer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Прочитанный с диска чанк игра сразу считает изменённым и при выгрузке пишет обратно — при быстром полёте это больше половины работы сервера. Если в файле уже есть свет и карты высот, чанк остаётся чистым, пока его не тронут. */
@Mixin(ChunkSerializer.class)
abstract class ReadMixin {
    @Inject(method = "m_188230_", at = @At("RETURN"), require = 0, remap = false)
    private static void staldecor$clean(ServerLevel l, PoiManager m, ChunkPos p, CompoundTag t, CallbackInfoReturnable<ProtoChunk> c) { if (c.getReturnValue() instanceof ImposterProtoChunk i && t.getBoolean("isLightOn") && !t.getBoolean("shouldSave") && t.getCompound("Heightmaps").size() >= 4) ru.tvink.staldecor.Fresh.read(i); }
}
