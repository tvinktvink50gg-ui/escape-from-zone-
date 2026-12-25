package ru.tvink.stalrefit.mixin;

import com.tacz.guns.api.item.IGun;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import ru.tvink.stalrefit.Lamp;

/** место «магазин» у наших пушек занято фонарём: ставить и снимать его — не повод разряжать оружие */
@Mixin(targets = {"com.tacz.guns.network.message.ClientMessageRefitGun", "com.tacz.guns.network.message.ClientMessageUnloadAttachment"}, remap = false)
public abstract class AmmoKeepMixin {
    @Redirect(method = "*", at = @At(value = "INVOKE", target = "Lcom/tacz/guns/api/item/IGun;dropAllAmmo(Lnet/minecraft/world/entity/player/Player;Lnet/minecraft/world/item/ItemStack;)V", remap = false), remap = false, require = 0)
    private static void stalrefit$keep(IGun g, Player p, ItemStack gun) { if (!Lamp.ours(gun)) g.dropAllAmmo(p, gun); }
}
