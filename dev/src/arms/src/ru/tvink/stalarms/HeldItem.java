package ru.tvink.stalarms;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.*;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * Предмет в настоящей руке: кулак держит вещь за нижний край, рука растёт из плеча своего тела. Место вещи в кулаке — как от третьего лица,
 * размер — ближе к настоящему (в игре булка с полметра). Карты, луки, щиты и вещи со своим рисованием остаются как в игре.
 */
public final class HeldItem {
    private HeldItem() {}
    static final ArmsAnim.Pose HOLD = new ArmsAnim.Pose().set(v(.205f, -.235f, -.36f), v(-.22f, .10f, -1), v(-1, .12f, .2f), v(.6f, -1, .3f), 0, 0, 1),
            TOOL = new ArmsAnim.Pose().set(v(.215f, -.225f, -.36f), v(-.10f, -.50f, -1), v(-1, .05f, .1f), v(.6f, -1, .3f), 0, 0, 1),
            HIT = new ArmsAnim.Pose().set(v(.10f, -.17f, -.50f), v(-.35f, -.35f, -1), v(-1, -.25f, .3f), v(.7f, -1, .1f), 0, 0, 1),
            MOUTH = new ArmsAnim.Pose().set(v(.085f, -.215f, -.235f), v(-.55f, .45f, -.75f), v(-.8f, -.1f, .6f), v(.8f, -1, 0), 0, 0, 1);
    private static float[] v(float x, float y, float z) { return new float[]{x, y, z}; }
    private static final ArmsAnim.Pose P = new ArmsAnim.Pose(), B = new ArmsAnim.Pose();

    /** true — нарисовано (или рисовать нечего) */
    public static boolean draw(AbstractClientPlayer pl, float pt, InteractionHand hand, float swing, ItemStack st, float equip, PoseStack ps, MultiBufferSource buf, int light) {
        boolean man = Human.ready(buf, pl), blk = !man && Block.ready(buf, pl); if (!man && !blk && !(ArmsRender.enabled && ArmsRender.body && BodyArm.ready(pl)) || ArmsRender.isGun(st) || pl.isScoping()) return false;
        if (st.isEmpty()) return true;                                            // пустая рука висит на своём теле
        Item it = st.getItem(); if (it instanceof MapItem || it instanceof BowItem || it instanceof CrossbowItem || it instanceof ShieldItem || it instanceof SpyglassItem || it instanceof TridentItem) return false;
        var mc = Minecraft.getInstance(); var model = mc.getItemRenderer().getModel(st, pl.level(), pl, pl.getId()); boolean tacz = it.getClass().getName().startsWith("com.tacz"); if (model.isCustomRenderer() && !tacz) return false;
        boolean right = (hand == InteractionHand.MAIN_HAND) == (pl.getMainArm() == HumanoidArm.RIGHT); float s3 = model.getTransforms().thirdPersonRightHand.scale.x(); boolean block = model.isGui3d(), tool = !block && s3 > .7f;
        float size = tacz ? (it.getClass().getSimpleName().startsWith("Ammo") ? .20f : .55f) : tool ? .62f : block ? .42f : .38f, down = tool ? 0 : block ? .02f : .06f;
        P.copy(ArmsAnim.dv(tool ? "tool" : "hold", tool ? TOOL : HOLD)); float br = Mth.sin((pl.tickCount + pt) / 20f * 1.6f); P.w.y += .003f * br;
        if (swing > 0) { float q = Mth.sin(Mth.sqrt(swing) * Mth.PI); P.lerp(ArmsAnim.dv("hit", HIT), q); }
        if (pl.isUsingItem() && pl.getUsedItemHand() == hand) {
            var a = st.getUseAnimation(); float t = pl.getUseItemRemainingTicks() - pt + 1, done = Mth.clamp((st.getUseDuration() - t) / 5f, 0, 1); done = done * done * (3 - 2 * done);
            if (a == UseAnim.EAT || a == UseAnim.DRINK) { P.lerp(ArmsAnim.dv("mouth", MOUTH), done); P.w.y += .012f * done * Mth.sin(t * Mth.PI / 2); } else { P.w.y += .03f * done; P.w.x -= .05f * done; }
        }
        P.w.y -= .42f * equip; P.w.z += .10f * equip;
        if (man) Human.free(ps, buf, light, pl, P, right); else { B.copy(P); B.h.normalize().add(-.12f, .85f, .30f); B.w.add(.05f, -.075f, -.01f); BodyArm.free(ps, buf, light, pl, B, right); }        // рука без пальцев: кулак продолжает предплечье, вещь торчит из него
        // оси руки, как у модели: Y вдоль кисти, −Z к большому пальцу
        Vector3f h = new Vector3f(P.h).normalize(), pn = new Vector3f(P.pn); pn.sub(new Vector3f(h).mul(pn.dot(h))).normalize(); Vector3f th = new Vector3f(h).cross(pn), c = new Vector3f(P.w).add(new Vector3f(h).mul(.092f)).add(new Vector3f(pn).mul(.034f));
        if (blk) c.set(B.h).normalize().mul(Block.FIST).add(B.w); else if (!man) c.set(B.h).normalize().mul((BodyArm.END - BodyArm.Y_WRIST) * EmptyHands.S * .80f).add(B.w);
        if (!right) { h.x = -h.x; th.x = -th.x; c.x = -c.x; } Vector3f z = new Vector3f(th).negate(), x = new Vector3f(h).cross(z);
        ps.pushPose(); ps.mulPoseMatrix(new Matrix4f(x.x, x.y, x.z, 0, h.x, h.y, h.z, 0, z.x, z.y, z.z, 0, c.x, c.y, c.z, 1)); ps.last().normal().mul(new org.joml.Matrix3f(x, h, z));
        ps.scale(size, size, size); ps.mulPose(Axis.XP.rotationDegrees(-90)); ps.mulPose(Axis.YP.rotationDegrees(180)); ps.translate(0, -down, 0);
        mc.getItemRenderer().renderStatic(pl, st, right ? ItemDisplayContext.THIRD_PERSON_RIGHT_HAND : ItemDisplayContext.THIRD_PERSON_LEFT_HAND, !right, ps, buf, pl.level(), light, OverlayTexture.NO_OVERLAY, pl.getId());
        ps.popPose(); return true;
    }
}
