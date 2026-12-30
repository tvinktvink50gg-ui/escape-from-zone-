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
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * Пустые руки от первого лица: обе руки из трёх частей (плечо, предплечье, кисть), локоть считается
 * двухзвенным IK от плеча к запястью; поза — ArmsAnim. F при пустых руках — осмотр рук.
 * Стиль body — рука персонажа (BodyArm.free), glove — рукав и перчатка с пальцами.
 * Если в руках что-то есть — обычная отрисовка (наша рука через миксин).
 */
@Mod.EventBusSubscriber(modid = "stalarms", value = Dist.CLIENT)
public final class EmptyHands {
    private EmptyHands() {}

    static final float S = 0.45f;                                  // масштаб меша (в блоках на 1/16)
    // суставы в координатах меша правой руки (arms.py: плечо 32.8, локоть 23.3, запястье 14.3 px)
    static final Vector3f J0 = new Vector3f(-1 / 16f, (24 - 32.8f - 2) / 16f, 0), J1 = new Vector3f(-1 / 16f, (24 - 23.3f - 2) / 16f, 0),
            J2 = new Vector3f(-1 / 16f, (24 - 14.3f - 2) / 16f, 0);
    static final float LU = 9.5f / 16f * S, LF = 9f / 16f * S;
    static final ArmsAnim.Pose R = new ArmsAnim.Pose(), L = new ArmsAnim.Pose();
    static float[] bufR, bufL;

    static boolean active(LocalPlayer pl) {
        return pl != null && ArmsRender.enabled && pl.getMainHandItem().isEmpty() && pl.getOffhandItem().isEmpty()
                && !pl.isSleeping() && !pl.isSwimming() && !pl.isPassenger() && !pl.isSpectator() && !pl.isFallFlying();
    }

    @SubscribeEvent
    public static void key(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.screen != null || !active(mc.player)) return;
        while (mc.options.keySwapOffhand.consumeClick()) ArmsAnim.inspect();   // менять руками нечего — это осмотр
    }

    @SubscribeEvent
    public static void render(RenderHandEvent e) {
        ArmsRender.config();
        LocalPlayer pl = Minecraft.getInstance().player;
        boolean man = Human.ready(e.getMultiBufferSource(), pl), blk = !man && Block.ready(e.getMultiBufferSource(), pl);
        if ((man || blk) && pl != null && !(pl.getMainHandItem().isEmpty() && pl.getOffhandItem().isEmpty())) Human.up(ArmsRender.isGun(pl.getMainHandItem()) ? 3 : (pl.getMainHandItem().isEmpty() ? 0 : 1) | (pl.getOffhandItem().isEmpty() ? 0 : 2));
        if (!active(pl)) return;
        ArmsAnim.hang = man;
        if (man || blk) ; else if (ArmsRender.body ? !BodyArm.ready(pl) : !glove()) return;
        e.setCanceled(true);
        if (e.getHand() != InteractionHand.MAIN_HAND) return;

        float pt = e.getPartialTick();
        ArmsAnim.compute(pl, pt, R, L);
        PoseStack ps = e.getPoseStack();
        ps.pushPose();
        float xb = Mth.lerp(pt, pl.xBobO, pl.xBob), yb = Mth.lerp(pt, pl.yBobO, pl.yBob);   // руки чуть запаздывают за взглядом
        ps.mulPose(Axis.XP.rotationDegrees((pl.getViewXRot(pt) - xb) * 0.1f));
        ps.mulPose(Axis.YP.rotationDegrees((pl.getViewYRot(pt) - yb) * 0.1f));
        ps.mulPose(Axis.ZP.rotationDegrees(-3 * Motion.turn - 2.2f * Motion.side * (1 - Mth.clamp(Motion.sprint, 0, 1)) - 4 * Motion.lean + 2.5f * Motion.sprint * Mth.sin(Motion.phase) + 3 * Motion.crawl * Mth.sin(Motion.crawlPhase)));
        int light = e.getPackedLight();
        if (man) {                                                               // стоит и идёт — руки висят на своём теле; перед камерой они только в деле
            int up = 0; if (R.up > .02f) { up |= 1; Human.free(ps, e.getMultiBufferSource(), light, pl, R, true); } if (L.up > .02f) { up |= 2; Human.free(ps, e.getMultiBufferSource(), light, pl, L, false); }
            Human.up(up); ps.popPose(); return;
        }
        if (ArmsRender.body) {
            if (blk) Block.up(3);                                                // руки одни: на теле они в это время спрятаны
            BodyArm.free(ps, e.getMultiBufferSource(), light, pl, R, true);
            BodyArm.free(ps, e.getMultiBufferSource(), light, pl, L, false);
            ps.popPose();
            return;
        }
        VertexConsumer vc = e.getMultiBufferSource().getBuffer(RenderType.entityCutoutNoCull(ArmsRender.TEX));
        bufR = arm(ps, vc, light, R, false, bufR);
        bufL = arm(ps, vc, light, L, true, bufL);
        ps.popPose();
    }

    static boolean glove() { ArmsRender.load(); return ArmsRender.MESH != null && ArmsRender.MESH.get("upper") != null; }

    static Vector3f perp(Vector3f v, Vector3f u) { return new Vector3f(v).sub(new Vector3f(u).mul(v.dot(u))); }

    /** двухзвенный IK и отрисовка одной руки (правой или зеркальной левой) */
    static float[] arm(PoseStack ps, VertexConsumer vc, int light, ArmsAnim.Pose p, boolean left, float[] buf) {
        float m = left ? -1 : 1;
        Vector3f sh = new Vector3f(ArmsAnim.SHOULDER).mul(m, 1, 1);
        Vector3f W = new Vector3f(p.w).mul(m, 1, 1), h = new Vector3f(p.h).mul(m, 1, 1).normalize();
        Vector3f pn = new Vector3f(p.pn).mul(m, 1, 1).normalize(), pole = new Vector3f(p.pole).mul(m, 1, 1).normalize();
        Vector3f d = new Vector3f(W).sub(sh);
        float len = Math.min(d.length(), (LU + LF) * 0.999f);
        Vector3f dir = new Vector3f(d).normalize();
        W.set(sh).add(new Vector3f(dir).mul(len));
        float a = (LU * LU - LF * LF + len * len) / (2 * len), hh = (float) Math.sqrt(Math.max(0, LU * LU - a * a));
        Vector3f pp = perp(pole, dir).normalize();
        Vector3f E = new Vector3f(sh).add(new Vector3f(dir).mul(a)).add(new Vector3f(pp).mul(hh));
        Vector3f uu = new Vector3f(E).sub(sh).normalize(), uf = new Vector3f(W).sub(E).normalize();
        // кисть: Y — пальцы, X — ладонь (у зеркальной левой — −X)
        Vector3f hY = h, hX = perp(pn, hY).normalize().mul(m), hZ = new Vector3f(hX).cross(hY);
        // предплечье поворачивается вслед за ладонью
        Vector3f fY = uf, fX = perp(hX, fY).normalize(), fZ = new Vector3f(fX).cross(fY);
        // плечо: предплечье лежит по −Z плеча (локоть гнётся вперёд)
        Vector3f uY = uu, bz = perp(uf, uY);
        Vector3f uZ = bz.lengthSquared() > 1e-6f ? bz.normalize().negate() : perp(pp, uY).normalize().negate();
        Vector3f uX = new Vector3f(uY).cross(uZ);
        Vector3f j0 = new Vector3f(J0).mul(m, 1, 1), j1 = new Vector3f(J1).mul(m, 1, 1), j2 = new Vector3f(J2).mul(m, 1, 1);
        String sfx = left ? "_L" : "";
        int ov = OverlayTexture.NO_OVERLAY;
        draw(ps, vc, light, ov, seg(sh, uX, uY, uZ, j0), ArmsRender.MESH.get("upper" + sfx), ArmsRender.tint);
        draw(ps, vc, light, ov, seg(E, fX, fY, fZ, j1), ArmsRender.MESH.get("fore" + sfx), ArmsRender.tint);
        buf = ArmsRender.blend(buf, sfx, p.open, p.relaxed, p.grip);
        draw(ps, vc, light, ov, seg(W, hX, hY, hZ, j2), buf, null);
        return buf;
    }

    /** матрица звена: локальные координаты меша (сустав J) → камера (сустав в origin, оси X/Y/Z, масштаб S) */
    static Matrix4f seg(Vector3f o, Vector3f X, Vector3f Y, Vector3f Z, Vector3f J) {
        float tx = o.x - (X.x * J.x + Y.x * J.y + Z.x * J.z) * S, ty = o.y - (X.y * J.x + Y.y * J.y + Z.y * J.z) * S,
                tz = o.z - (X.z * J.x + Y.z * J.y + Z.z * J.z) * S;
        return new Matrix4f(X.x * S, X.y * S, X.z * S, 0, Y.x * S, Y.y * S, Y.z * S, 0, Z.x * S, Z.y * S, Z.z * S, 0, tx, ty, tz, 1);
    }

    static void draw(PoseStack ps, VertexConsumer vc, int light, int ov, Matrix4f mtx, float[] mesh, float[] tint) {
        if (mesh == null) return;
        ps.pushPose();
        ps.mulPoseMatrix(mtx);
        ArmsRender.emit(vc, mesh, ps.last().pose(), ps.last().normal(), light, ov, null, tint);
        ps.popPose();
    }
}
