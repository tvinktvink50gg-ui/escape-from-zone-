package ru.tvink.stalarms.mixin;

import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalarms.Motion;

/** Высота глаз в приседе и лёжа меняется плавно, по своим кривым (Motion.eye) */
@Mixin(value = Camera.class, remap = false)
public abstract class CameraMixin {
    @Shadow(remap = false) private Vec3 f_90552_;
    @Shadow(remap = false) private float f_90562_;
    @Shadow(remap = false) private float f_90563_;
    @Shadow(remap = false) protected abstract void m_90584_(double x, double y, double z);

    @Inject(method = "m_90575_", at = @At("TAIL"), remap = false)
    private void stalarms$eye(BlockGetter level, Entity e, boolean detached, boolean mirrored, float pt, CallbackInfo ci) {
        if (detached || e != Minecraft.getInstance().player) return;
        float dy = Motion.cameraDy(Mth.lerp(pt, f_90563_, f_90562_));
        if (Math.abs(dy) < 1e-4f) return;
        m_90584_(f_90552_.x, f_90552_.y + Motion.room(e, f_90552_, dy), f_90552_.z);
    }
}
