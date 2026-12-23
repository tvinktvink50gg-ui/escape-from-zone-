package ru.tvink.stalknock.mixin;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalknock.StalKnock;
import team.creative.playerrevive.client.ReviveEventClient;

import java.util.List;

/** Свои надписи раненому рисует KnockClient */
@Mixin(value = ReviveEventClient.class, remap = false)
public abstract class TextMixin {
    @Inject(method = "render(Lnet/minecraft/client/gui/GuiGraphics;Ljava/util/List;)V", at = @At("HEAD"), cancellable = true, remap = false)
    private static void stalknock$text(GuiGraphics g, List<?> l, CallbackInfo ci) { if (StalKnock.down(Minecraft.getInstance().player)) ci.cancel(); }
}
