package ru.tvink.stalrefit.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.tacz.guns.client.model.BedrockGunModel;
import com.tacz.guns.client.model.bedrock.BedrockPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Патрон, который рука вставляет при перезарядке (помповые дробовики, «Наган»), в покое прячет анимация от первого лица.
 * У НПС, других игроков, на земле и в окне модификации её нет — патроны висели рядом с пушкой. Здесь прячем их сами.
 * Размер возвращаем сразу после отрисовки: анимация на него умножает, а модель на всех одна.
 */
@Mixin(targets = "com.example.taczmeshloader.tacz.TaczPolyMeshGunModel", remap = false)
public abstract class SpareRoundMixin {
    @Unique private static final String R = "render(Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/item/ItemDisplayContext;Lnet/minecraft/client/renderer/RenderType;IIFFFFLnet/minecraft/client/renderer/MultiBufferSource;)V";
    @Unique private float[] stalrefit$was;

    @Unique private BedrockPart[] stalrefit$spare(ItemStack gun) {
        BedrockGunModel m = (BedrockGunModel) (Object) this; BedrockPart port = m.getNode("shell_port");
        if (port == null && !(gun.hasTag() && gun.getTag().getString("GunId").equals("zone:nagant"))) return new BedrockPart[0];
        return new BedrockPart[]{port, m.getNode("mag_and_bullet"), m.getNode("magazine"), m.getNode("mag_standard")};
    }
    @Inject(method = R, at = @At("HEAD"), remap = false)
    private void stalrefit$hide(PoseStack ps, ItemStack gun, ItemDisplayContext t, RenderType rt, int light, int overlay, float r, float g, float b, float a, MultiBufferSource buf, CallbackInfo ci) {
        stalrefit$was = null; if (t.firstPerson()) return; BedrockPart[] p = stalrefit$spare(gun); if (p.length == 0) return;
        float[] w = new float[p.length * 3]; for (int i = 0; i < p.length; i++) if (p[i] != null) { w[i * 3] = p[i].xScale; w[i * 3 + 1] = p[i].yScale; w[i * 3 + 2] = p[i].zScale; p[i].xScale = p[i].yScale = p[i].zScale = 1e-4f; }
        stalrefit$was = w;
    }
    @Inject(method = R, at = @At("RETURN"), remap = false)
    private void stalrefit$back(PoseStack ps, ItemStack gun, ItemDisplayContext t, RenderType rt, int light, int overlay, float r, float g, float b, float a, MultiBufferSource buf, CallbackInfo ci) {
        float[] w = stalrefit$was; if (w == null) return; stalrefit$was = null; BedrockPart[] p = stalrefit$spare(gun);
        for (int i = 0; i < p.length; i++) if (p[i] != null) { p[i].xScale = w[i * 3]; p[i].yScale = w[i * 3 + 1]; p[i].zScale = w[i * 3 + 2]; }
    }
}
