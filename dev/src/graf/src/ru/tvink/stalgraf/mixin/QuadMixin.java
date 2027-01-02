package ru.tvink.stalgraf.mixin;

import me.jellysquid.mods.sodium.client.model.light.data.QuadLightData;
import me.jellysquid.mods.sodium.client.model.quad.BakedQuadView;
import me.jellysquid.mods.sodium.client.render.chunk.compile.buffers.ChunkModelBuilder;
import me.jellysquid.mods.sodium.client.render.chunk.compile.pipeline.*;
import me.jellysquid.mods.sodium.client.render.chunk.terrain.material.Material;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalgraf.Ground;

@Mixin(value = BlockRenderer.class, remap = false)
public abstract class QuadMixin {
    @Inject(method = "writeGeometry", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalgraf$ground(BlockRenderContext c, ChunkModelBuilder b, Vec3 o, Material m, BakedQuadView q, int[] col, QuadLightData l, CallbackInfo ci) { if (Ground.write(c, b, m, q, l, col)) ci.cancel(); }
    @ModifyVariable(method = "writeGeometry", at = @At("HEAD"), argsOnly = true, remap = false)
    private Material stalgraf$tag(Material m, BlockRenderContext c, ChunkModelBuilder b, Vec3 o, Material m2, BakedQuadView q, int[] col, QuadLightData l) { return Ground.tag(m, q.getSprite(), false); }
}
