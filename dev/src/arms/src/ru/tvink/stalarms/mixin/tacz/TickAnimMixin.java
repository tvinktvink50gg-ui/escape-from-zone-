package ru.tvink.stalarms.mixin.tacz;

import com.tacz.guns.client.event.TickAnimationEvent;
import net.minecraftforge.event.TickEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalarms.GunHooks;

/** Анимации бега и шага TACZ (одинаковые на все пушки) не нужны — движение даёт GunMotion; покой, стрельба, перезарядка — как были */
@Mixin(value = TickAnimationEvent.class, remap = false)
public abstract class TickAnimMixin {
    @Inject(method = "tickAnimation(Lnet/minecraftforge/event/TickEvent$ClientTickEvent;)V", at = @At("HEAD"), cancellable = true, remap = false)
    private static void stalarms$idle(TickEvent.ClientTickEvent e, CallbackInfo ci) { if (GunHooks.idle()) ci.cancel(); }
}
