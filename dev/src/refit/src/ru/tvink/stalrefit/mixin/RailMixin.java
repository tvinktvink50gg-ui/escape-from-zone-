package ru.tvink.stalrefit.mixin;

import com.tacz.guns.api.item.IAttachment;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalrefit.Rail;

/** прицел на пушку со съёмной планкой — только когда планка стоит (и в нашем окне, и в стандартном) */
@Mixin(targets = "com.tacz.guns.api.item.gun.AbstractGunItem", remap = false)
public abstract class RailMixin {
    @Inject(method = "allowAttachment", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalrefit$rail(ItemStack gun, ItemStack part, CallbackInfoReturnable<Boolean> ci) {
        IAttachment a = IAttachment.getIAttachmentOrNull(part); if (a != null && Rail.missing(gun, a.getType(part))) ci.setReturnValue(false);
    }
}
