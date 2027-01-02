package ru.tvink.stalgraf.mixin;

import me.jellysquid.mods.sodium.client.model.quad.ModelQuadView;
import me.jellysquid.mods.sodium.client.model.quad.properties.ModelQuadFacing;
import me.jellysquid.mods.sodium.client.render.chunk.compile.buffers.ChunkModelBuilder;
import me.jellysquid.mods.sodium.client.render.chunk.compile.pipeline.FluidRenderer;
import me.jellysquid.mods.sodium.client.render.chunk.terrain.material.Material;
import net.minecraft.core.BlockPos;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import ru.tvink.stalgraf.Ground;

@Mixin(value = FluidRenderer.class, remap = false)
public abstract class FluidMixin {
    @ModifyVariable(method = "writeQuad", at = @At("HEAD"), argsOnly = true, remap = false)
    private Material stalgraf$water(Material m, ChunkModelBuilder b, Material m2, BlockPos o, ModelQuadView q, ModelQuadFacing f, boolean flip) { return Ground.tag(m, q.getSprite(), true); }
}
