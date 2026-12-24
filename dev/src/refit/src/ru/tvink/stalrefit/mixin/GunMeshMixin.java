package ru.tvink.stalrefit.mixin;

import org.joml.Matrix4f;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalrefit.GunGpu;

/** деталь пушки: одна копия в видеопамяти вместо восьми по уровням света */
@Mixin(targets = "com.example.taczmeshloader.core.PolyMesh", remap = false)
public abstract class GunMeshMixin {
    @Shadow @Final private float[] bakedX; @Shadow @Final private float[] bakedY; @Shadow @Final private float[] bakedZ;
    @Shadow @Final private float[] bakedNX; @Shadow @Final private float[] bakedNY; @Shadow @Final private float[] bakedNZ;
    @Shadow @Final private float[] bakedU; @Shadow @Final private float[] bakedV; @Shadow @Final private int vertexCount;
    @Unique private GunGpu stalrefit$gpu;

    @Inject(method = "ensureUploaded", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalrefit$load(int light, CallbackInfo ci) {
        if (vertexCount == 0 || !GunGpu.on()) return; ci.cancel(); if (stalrefit$gpu == null) stalrefit$gpu = new GunGpu(bakedX, bakedY, bakedZ, bakedNX, bakedNY, bakedNZ, bakedU, bakedV, vertexCount);
    }
    @Inject(method = "isVboReady", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalrefit$ready(int light, CallbackInfoReturnable<Boolean> ci) { if (GunGpu.on()) ci.setReturnValue(stalrefit$gpu != null); }
    @Inject(method = "drawVBO", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalrefit$draw(Matrix4f pose, int light, CallbackInfo ci) { if (stalrefit$gpu != null && GunGpu.on()) { ci.cancel(); stalrefit$gpu.draw(pose, light); } }
    @Inject(method = "close", at = @At("HEAD"), remap = false)
    private void stalrefit$close(CallbackInfo ci) { if (stalrefit$gpu != null) { stalrefit$gpu.free(); stalrefit$gpu = null; } }
}
