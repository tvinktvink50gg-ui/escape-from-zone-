package ru.tvink.stalface.mixin;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.*;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalface.client.Round;

import java.util.Optional;

/** сетки костюмов и тела читаются уже скруглёнными (Round) */
@Mixin(value = ReloadableResourceManager.class, remap = false)
public class RoundMixin {
    @Inject(method = "m_213713_", at = @At("RETURN"), cancellable = true, require = 0, remap = false)
    private void face$round(ResourceLocation id, CallbackInfoReturnable<Optional<Resource>> c) { Optional<Resource> a = c.getReturnValue(), b = Round.of(id, a); if (a != b) c.setReturnValue(b); }
}
