package ru.tvink.stalrefit.mixin;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import ru.tvink.stalrefit.Lamp;

/** stalnpc: темнота не прячет того, у кого горит фонарь */
@Mixin(targets = "ru.tvink.stalnpc.ai.Sense", remap = false)
public abstract class NpcEyeMixin {
    @Redirect(method = "*", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/Level;m_46803_(Lnet/minecraft/core/BlockPos;)I", remap = false), remap = false, require = 0)
    private static int stalrefit$lamp(Level w, BlockPos p) { int l = w.getMaxLocalRawBrightness(p); if (l < 5) for (Player q : w.getEntitiesOfClass(Player.class, new AABB(p).inflate(.6))) if (Lamp.lit(q.getMainHandItem())) { if (Boolean.getBoolean("stalrefit.debug")) System.out.println("[stalrefit] npc sees lamp"); return 15; } return l; }
}
