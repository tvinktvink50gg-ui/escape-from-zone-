package ru.tvink.stalarms.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalarms.HeldItem;
import ru.tvink.stalarms.ItemMotion;

/** Обычные предметы в руке (аптечка, фонарь, болт…): то же движение, что у пушки */
@Mixin(value = ItemInHandRenderer.class, remap = false)
public abstract class HandItemMixin {
    @Inject(method = "m_109371_", at = @At("HEAD"), remap = false, cancellable = true)
    private void stalarms$in(AbstractClientPlayer pl, float pt, float pitch, InteractionHand hand, float swing, ItemStack st, float equip, PoseStack ps, MultiBufferSource buf, int light, CallbackInfo ci) {
        ps.pushPose(); ItemMotion.apply(ps, st, hand);
        if (HeldItem.draw(pl, pt, hand, swing, st, equip, ps, buf, light)) { ps.popPose(); ci.cancel(); }
    }
    @Inject(method = "m_109371_", at = @At("RETURN"), remap = false)
    private void stalarms$out(AbstractClientPlayer pl, float pt, float pitch, InteractionHand hand, float swing, ItemStack st, float equip, PoseStack ps, MultiBufferSource buf, int light, CallbackInfo ci) {
        ps.popPose();
    }
}
