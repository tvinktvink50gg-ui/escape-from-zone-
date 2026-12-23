package ru.tvink.stalarms;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;

/** Предмет в руке в движении: бег — рука уходит вниз и качается, присед, лечь, ползком, прыжок */
public final class ItemMotion {
    private ItemMotion() {}
    public static void apply(PoseStack ps, ItemStack st, InteractionHand hand) {
        var pl = Minecraft.getInstance().player;
        if (!ArmsRender.motion || pl == null || ArmsRender.isGun(pl.getMainHandItem())) return;
        boolean using = pl.isUsingItem();
        HumanoidArm arm = hand == InteractionHand.MAIN_HAND ? pl.getMainArm() : pl.getMainArm().getOpposite();
        float m = arm == HumanoidArm.RIGHT ? 1 : -1, k = using ? 0.25f : 1, s = Mth.sin(Motion.phase) * m, c2 = Mth.cos(2 * Motion.phase), cs = Mth.sin(Motion.crawlPhase) * m, cc = Mth.cos(Motion.crawlPhase) * m;
        float x = 0, y = 0, z = 0, rx = 0, rz = 0, r = Motion.sprint * k;
        y += r * (-0.10f + 0.07f * s); z += r * (0.05f - 0.10f * s); x += r * -0.03f * s; rx += r * (12 + 14 * s); rz += r * 6 * m;
        float cr = Motion.crouch * (1 - Motion.prone) * k;
        x -= 0.03f * m * cr; z += 0.03f * cr; rz += 3 * m * cr;
        float cv = Mth.clamp(Motion.crouchV, -6, 6) * k; y -= 0.008f * cv; rx -= 0.8f * cv;
        y -= 0.10f * Motion.fall * k + 0.09f * Motion.land * k; rx -= 8 * Motion.fall * k + 5 * Motion.land * k;
        rz -= (4 * Motion.turn + 3 * Motion.side * (1 - Mth.clamp(Motion.sprint, 0, 1))) * k;
        float pr = Motion.prone;
        if (pr > 0 && pr < 1) { float q = Motion.goingDown ? pr : 1 - pr, w = Motion.bump(q, 0, 0.35f, 0.5f, 0.95f) * k; y -= 0.24f * w; rx -= 22 * w; rz += 14 * m * w; }
        float cw = Motion.crawl * k;
        y += cw * (-0.06f + 0.06f * Math.max(0, cs)); z += cw * 0.14f * cc; x += cw * 0.03f * cs; rz += cw * (14 * m + 6 * cs); rx += cw * 6 * cs;
        float px = 0.45f * m, py = -0.45f, pz = -0.6f, g = ArmsRender.gunMotion;
        ps.translate(x * g + px, y * g + py, z * g + pz);
        ps.mulPose(Axis.XP.rotationDegrees(rx * g)); ps.mulPose(Axis.ZP.rotationDegrees(rz * g));
        ps.translate(-px, -py, -pz);
    }
}
