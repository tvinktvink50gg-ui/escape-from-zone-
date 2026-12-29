package ru.tvink.staldecor.mixin;

import net.minecraft.core.Direction;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.control.MoveControl;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import ru.tvink.staldecor.Walk;

/** MoveControl.tick: моб прыгает каждый раз, когда верх формы в его клетке выше ног, — даже если это тонкая стенка у края клетки или ступенька. Отсюда прыжки на месте у заборов и панелей. */
@Mixin(MoveControl.class)
abstract class MoveMixin {
    @Shadow(remap = false) @Final protected Mob f_24974_;
    @Redirect(method = "m_8126_", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/phys/shapes/VoxelShape;m_83297_(Lnet/minecraft/core/Direction$Axis;)D", remap = false), require = 0, remap = false)
    private double staldecor$top(VoxelShape s, Direction.Axis a) { return Walk.stuck(f_24974_) ? s.max(a) : -1e9; }
}
