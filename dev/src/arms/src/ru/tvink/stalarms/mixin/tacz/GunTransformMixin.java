package ru.tvink.stalarms.mixin.tacz;

import com.mojang.blaze3d.vertex.PoseStack;
import com.tacz.guns.client.event.FirstPersonRenderGunEvent;
import com.tacz.guns.client.model.BedrockGunModel;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalarms.GunHooks;

/** Пушка TACZ от первого лица: движение (бег, присед, лёжа…) добавляется к её позе в системе камеры */
@Mixin(value = FirstPersonRenderGunEvent.class, remap = false)
public abstract class GunTransformMixin {
    @Inject(method = "applyFirstPersonGunTransform", at = @At("HEAD"), remap = false)
    private static void stalarms$move(LocalPlayer player, ItemStack stack, PoseStack ps, BedrockGunModel model, float pt, CallbackInfo ci) { GunHooks.apply(ps, stack); }
}
