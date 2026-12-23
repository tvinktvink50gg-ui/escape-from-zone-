package ru.tvink.stallean.mixin;

import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stallean.Leaner;
import ru.tvink.stallean.Steps;

@Mixin(value = Player.class, remap = false)
public abstract class PlayerMixin implements Leaner {
    @Unique private int stallean$w;
    @Unique private float stallean$v, stallean$o;
    @Override public void stallean$want(int side) { stallean$w = side; }
    @Override public int stallean$want() { return stallean$w; }
    @Override public float stallean$lean(float pt) { return stallean$v == 0 && stallean$o == 0 ? 0 : Steps.ease(stallean$o + (stallean$v - stallean$o) * pt); }
    @Override public void stallean$tick() { stallean$o = stallean$v; stallean$v = Steps.next((Player) (Object) this, stallean$w, stallean$v); }
    @Inject(method = "m_8119_", at = @At("TAIL"), remap = false)
    private void stallean$onTick(CallbackInfo ci) { stallean$tick(); }
}
