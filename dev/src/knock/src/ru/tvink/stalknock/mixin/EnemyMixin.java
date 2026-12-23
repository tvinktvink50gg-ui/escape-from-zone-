package ru.tvink.stalknock.mixin;

import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalknock.StalKnock;

/** Раненый, который стреляет, — снова цель */
@Mixin(value = Player.class, remap = false)
public abstract class EnemyMixin {
    @Inject(method = "m_142066_", at = @At("RETURN"), cancellable = true, remap = false)
    private void stalknock$enemy(CallbackInfoReturnable<Boolean> c) {
        Player p = (Player) (Object) this;
        if (!c.getReturnValue() && !p.level().isClientSide && StalKnock.armed(p) && StalKnock.down(p) && !p.isCreative() && !p.isSpectator()) c.setReturnValue(true);
    }
}
