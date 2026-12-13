package ru.tvink.stalarms;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RenderHandEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Пустые руки от первого лица: вместо одной ванильной правой руки — обе, с анимациями (ArmsAnim).
 * F (клавиша «сменить руку») при пустых руках — осмотр рук.
 * Если в любой руке что-то есть — работает обычная отрисовка (с нашей рукой через миксин).
 */
@Mod.EventBusSubscriber(modid = "stalarms", value = Dist.CLIENT)
public final class EmptyHands {
    private EmptyHands() {}

    static final float SCALE = 0.42f;
    static final ArmsAnim.Pose R = new ArmsAnim.Pose(), L = new ArmsAnim.Pose();
    static float[] blendR, blendL;

    static boolean active(LocalPlayer pl) {
        return pl != null && ArmsRender.enabled && pl.getMainHandItem().isEmpty() && pl.getOffhandItem().isEmpty()
                && !pl.isSleeping() && !pl.isSwimming() && !pl.isPassenger() && !pl.isSpectator() && !pl.isFallFlying();
    }

    @SubscribeEvent
    public static void key(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.screen != null || !active(mc.player)) return;
        // F при пустых руках менять нечего — забираем нажатие под осмотр (до того, как его обработает игра)
        while (mc.options.keySwapOffhand.consumeClick()) ArmsAnim.inspect();
    }

    @SubscribeEvent
    public static void render(RenderHandEvent e) {
        ArmsRender.config();
        LocalPlayer pl = Minecraft.getInstance().player;
        if (!active(pl)) return;
        ArmsRender.load();
        if (ArmsRender.MESH == null) return;
        e.setCanceled(true);
        if (e.getHand() != InteractionHand.MAIN_HAND) return;               // обе руки рисуем за один раз

        float pt = e.getPartialTick();
        ArmsAnim.compute(pl, pt, R, L);
        PoseStack ps = e.getPoseStack();
        ps.pushPose();
        // запаздывание рук при повороте головы, как у ванильной руки
        float xb = Mth.lerp(pt, pl.xBobO, pl.xBob), yb = Mth.lerp(pt, pl.yBobO, pl.yBob);
        ps.mulPose(Axis.XP.rotationDegrees((pl.getViewXRot(pt) - xb) * 0.1f));
        ps.mulPose(Axis.YP.rotationDegrees((pl.getViewYRot(pt) - yb) * 0.1f));
        VertexConsumer vc = e.getMultiBufferSource().getBuffer(RenderType.entityCutoutNoCull(ArmsRender.TEX));
        int light = e.getPackedLight();
        blendR = drawArm(ps, vc, light, R, false, blendR);
        blendL = drawArm(ps, vc, light, L, true, blendL);
        ps.popPose();
    }

    /** локоть в камере · рысканье · подъём · разворот кисти · масштаб · (модель «вниз головой» → прямо) */
    static float[] drawArm(PoseStack ps, VertexConsumer vc, int light, ArmsAnim.Pose p, boolean left, float[] buf) {
        float m = left ? -1 : 1;
        ps.pushPose();
        ps.translate(p.x * m, p.y, p.z);
        ps.mulPose(Axis.YP.rotationDegrees(p.yaw * m));
        ps.mulPose(Axis.XP.rotationDegrees(p.pitch));
        ps.mulPose(Axis.YP.rotationDegrees(p.roll * m));
        ps.scale(SCALE, SCALE, SCALE);
        ps.mulPose(Axis.ZP.rotationDegrees(180));
        String sfx = left ? "_L" : "";
        var pm = ps.last().pose(); var nm = ps.last().normal();
        int ov = OverlayTexture.NO_OVERLAY;
        ArmsRender.emit(vc, ArmsRender.MESH.get("sleeve" + sfx), pm, nm, light, ov, null, ArmsRender.tint);
        buf = ArmsRender.blend(buf, sfx, p.open, p.relaxed, p.grip);
        ArmsRender.emit(vc, buf, pm, nm, light, ov, null, null);
        ps.popPose();
        return buf;
    }
}
