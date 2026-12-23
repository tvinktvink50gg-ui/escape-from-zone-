package ru.tvink.stallean.mixin;

import net.minecraft.client.Camera;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stallean.Lean;

@Mixin(value = Camera.class, remap = false)
public abstract class CameraMixin {
    @Shadow(remap = false) private Vec3 f_90552_;
    @Shadow(remap = false) protected abstract void m_90584_(double x, double y, double z);
    @Inject(method = "m_90575_", at = @At("TAIL"), remap = false)
    private void stallean$move(BlockGetter level, Entity e, boolean detached, boolean mirrored, float pt, CallbackInfo ci) {
        if (detached) return;
        Vec3 o = Lean.offset(e, pt);
        if (o != Vec3.ZERO) m_90584_(f_90552_.x + o.x, f_90552_.y + o.y, f_90552_.z + o.z);
    }
}
