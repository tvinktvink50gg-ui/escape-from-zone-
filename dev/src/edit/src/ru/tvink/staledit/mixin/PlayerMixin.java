package ru.tvink.staledit.mixin;

import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;

/** редактор летает сквозь стены, как наблюдатель */
@Mixin(Player.class)
public abstract class PlayerMixin { @Redirect(method = "m_8119_", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/player/Player;m_5833_()Z", remap = false), remap = false) private boolean staledit$ghost(Player p) { return p.isSpectator() || ru.tvink.staledit.StalEdit.ghost(p); } }
