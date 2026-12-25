package ru.tvink.stalrefit.mixin;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import ru.tvink.stalrefit.Quiet;

/** stalnpc: выстрел с глушителем слышно вблизи (шаги и бег — с меньшим радиусом, их не трогаем) */
@Mixin(targets = "ru.tvink.stalnpc.ai.Hearing", remap = false)
public abstract class NpcEarMixin {
    @ModifyVariable(method = "noise", at = @At("HEAD"), argsOnly = true, ordinal = 0, remap = false)
    private static double stalrefit$quiet(double r, LivingEntity src, Vec3 pos, double r0, boolean loud) { return loud && r > 40 && Quiet.gun(src) ? Quiet.near(r) : r; }
}
