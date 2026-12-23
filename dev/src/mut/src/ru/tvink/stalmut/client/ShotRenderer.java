package ru.tvink.stalmut.client;

import com.mojang.blaze3d.vertex.*;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.entity.*;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.Blocks;
import ru.tvink.stalmut.*;

public class ShotRenderer extends EntityRenderer<Shot> {
    static final ResourceLocation ACID = new ResourceLocation(StalMut.MODID, "textures/entity/acid.png"); ShotRenderer(EntityRendererProvider.Context c) { super(c); } @Override public ResourceLocation getTextureLocation(Shot e) { return ACID; }
    @Override public void render(Shot e, float yaw, float pt, PoseStack ps, MultiBufferSource bs, int light) {
        float t = e.tickCount + pt; ps.pushPose(); if (e.rock()) { ps.translate(0, .35, 0); ps.mulPose(Axis.XP.rotationDegrees(t * 14)); ps.mulPose(Axis.ZP.rotationDegrees(t * 9)); for (int i = 0; i < 3; i++) { ps.pushPose(); ps.mulPose(Axis.YP.rotationDegrees(i * 40)); float s = .85f - i * .14f; ps.translate(i * .18 - .18, i * .12 - .1, 0); ps.scale(s, s, s); ps.translate(-.5, -.5, -.5); Minecraft.getInstance().getBlockRenderer().renderSingleBlock((i == 1 ? Blocks.STONE : Blocks.COARSE_DIRT).defaultBlockState(), ps, bs, light, OverlayTexture.NO_OVERLAY); ps.popPose(); } }
        else { VertexConsumer v = bs.getBuffer(RenderType.entityTranslucent(ACID)); int glow = Math.max(light, 0xA0); if (e.pool()) { float s = Math.min(1.25f, .4f + t * .12f), a = Math.min(1, Math.max(0, (112 - t % 1000) / 20f)); ps.mulPose(Axis.YP.rotationDegrees(e.getId() * 57 % 360)); quad(ps, v, s, 0, 0, 1, glow, .92f, true); } else { ps.translate(0, .25, 0); ps.mulPose(entityRenderDispatcher.cameraOrientation()); for (int i = 0; i < 2; i++) { ps.mulPose(Axis.ZP.rotationDegrees(t * 11 + i * 70)); quad(ps, v, .34f - i * .08f, .001f * i, 0, 1, glow, 1, false); } } }
        ps.popPose(); super.render(e, yaw, pt, ps, bs, light);
    }
    static void quad(PoseStack ps, VertexConsumer v, float s, float z, float u0, float u1, int light, float a, boolean flat) { var p = ps.last(); float[][] c = {{-1, -1, 0, 1}, {1, -1, 1, 1}, {1, 1, 1, 0}, {-1, 1, 0, 0}}; for (float[] q : c) { float x = q[0] * s, y = q[1] * s; (flat ? v.vertex(p.pose(), x, .015f, y) : v.vertex(p.pose(), x, y, z)).color(1, 1, 1, a).uv(q[2], q[3]).overlayCoords(OverlayTexture.NO_OVERLAY).uv2(light).normal(p.normal(), 0, 1, 0).endVertex(); } }
}
