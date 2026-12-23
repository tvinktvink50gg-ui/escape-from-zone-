package ru.tvink.stalface.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import ru.tvink.stalface.client.Faces;

/** сетка stalzone: голова скина (кубик) не рисуется, если есть лицо */
@Mixin(targets = "ru.tvink.stalzone.client.SuitMesh", remap = false)
public class MeshMixin {
    @ModifyVariable(method = "render(Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/MultiBufferSource;II[Lnet/minecraft/client/model/geom/ModelPart;Lnet/minecraft/resources/ResourceLocation;[ZI)V", at = @At("HEAD"), argsOnly = true, remap = false)
    private ModelPart[] face$head(ModelPart[] b, PoseStack ps, MultiBufferSource buf, int light, int ov, ModelPart[] b2, ResourceLocation tex, boolean[] outer, int only) { return Faces.mesh(b, tex, only); }
}
