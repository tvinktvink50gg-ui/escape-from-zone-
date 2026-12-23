package ru.tvink.stalarmor.mixin;

import net.minecraft.core.NonNullList;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.tvink.stalarmor.Filter;
import ru.tvink.stalarts.ArtStats;
import ru.tvink.stalarts.Rad;
import ru.tvink.stalarts.armor.SuitItem;

/** заражение считает stalarts: добавляем маску и герметичность костюма */
@Mixin(value = Rad.class, remap = false)
public class RadMixin {
    @Inject(method = "gear", at = @At("RETURN"), remap = false)
    private static void gear$who(Player p, NonNullList<ItemStack> belt, CallbackInfoReturnable<NonNullList<ItemStack>> ci) { Filter.gear(p, ci.getReturnValue()); }

    @Inject(method = "mult", at = @At("RETURN"), cancellable = true, remap = false)
    private static void gear$mask(NonNullList<ItemStack> l, ArtStats.Stat s, CallbackInfoReturnable<Float> ci) {
        if (s != ArtStats.Stat.BIO_PROT && s != ArtStats.Stat.RAD_PROT) return; float suit = 0; for (ItemStack i : l) if (i.getItem() instanceof SuitItem a) suit = a.stat(s); ci.setReturnValue(Filter.mult(l, s.name(), ci.getReturnValueF(), suit));
    }
}
