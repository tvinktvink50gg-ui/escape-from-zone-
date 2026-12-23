package ru.tvink.stalarmor.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalarmor.client.Vests;

/** после тела и костюма stalzone — броник */
@Mixin(targets = "ru.tvink.stalzone.client.SuitMeshClient$MeshLayer", remap = false)
public class LayerMixin {
    @Inject(method = "m_6494_", at = @At("HEAD"), remap = false)
    private void vest$0(PoseStack ps, MultiBufferSource b, int light, Entity e, float a, float c, float d, float f, float g, float h, CallbackInfo ci) { Vests.begin(e); }

    @Inject(method = "m_6494_", at = @At("RETURN"), remap = false)
    private void vest$1(PoseStack ps, MultiBufferSource b, int light, Entity e, float a, float c, float d, float f, float g, float h, CallbackInfo ci) {
        if (((RenderLayer<?, ?>) (Object) this).getParentModel() instanceof PlayerModel<?> m && e instanceof LivingEntity l) Vests.end(ps, b, light, l, m);
    }
}
