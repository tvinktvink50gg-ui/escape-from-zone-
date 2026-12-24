package ru.tvink.stalstyle.mixin;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalstyle.*;
/** первым у входа: берём цвет, который посчитали игра и stalflora, и делаем его пасмурным */
@Mixin(value = ClientLevel.class, priority = 400)
public class SkyMixin {
    @Unique private boolean stalstyle$busy;
    @Inject(method = "m_171660_", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalstyle$sky(Vec3 p, float t, CallbackInfoReturnable<Vec3> c) {
        ClientLevel l = (ClientLevel) (Object) this; if (stalstyle$busy || Cfg.sky <= 0 || !l.dimensionType().hasSkyLight()) return;
        stalstyle$busy = true; try { c.setReturnValue(StalStyle.Sky.gray(l.getSkyColor(p, t), Cfg.sky)); } finally { stalstyle$busy = false; }
    }
}
