package ru.tvink.stalarms;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.util.Mth;
import net.minecraftforge.fml.ModList;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import ru.tvink.stalface.client.Arm;
import ru.tvink.stalface.client.FirstPerson;

/** Руки перед камерой — те же, что у персонажа (stalface): рукав его одежды и кисть-брусок. Движения — прежние (ArmsAnim, TACZ). Без stalface — BodyArm. */
final class Block {
    private Block() {}
    /** блоков на 16 точек модели и толщина: свободные руки; руки на оружии — от размера руки TACZ */
    static final float FREE = .82f, THICK = .92f, GUN = 1.65f;
    static boolean ready(MultiBufferSource buf, AbstractClientPlayer pl) { return Human.ON && pl != null && ArmsRender.enabled && ArmsRender.body && !ArmsRender.human && In.ready(buf, pl); }
    static void up(int mask) { if (Human.ON) In.up(mask); }
    static void free(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, ArmsAnim.Pose p, boolean right) { In.free(ps, buf, light, pl, p, right); }
    static void gun(BodyArm.Arm a, Vector3f end, MultiBufferSource buf, int light, AbstractClientPlayer pl, boolean right) { In.gun(a, end, buf, light, pl, right); }
    /** середина кулака от запястья вдоль кисти, блоки */
    static final float FIST = 1.15f / 16 * FREE;

    private static final class In {
        private static final PoseStack CAM = new PoseStack();
        static boolean ready(MultiBufferSource b, AbstractClientPlayer pl) { return Arm.blockReady(b, pl); }
        static void up(int m) { FirstPerson.arms(m); }
        static void free(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, ArmsAnim.Pose p, boolean right) {
            float m = right ? 1 : -1; Vector3f sh = new Vector3f(); if (FirstPerson.shoulder(ps.last().pose(), !right, FREE * 17.72f / 16, sh)) { if (!right) sh.x = -sh.x; } else sh.set(ArmsAnim.SHOULDER).mul(m, 1, 1);
            Arm.block(ps, buf, light, pl, !right, sh, new Vector3f(p.w).mul(m, 1, 1), new Vector3f(p.h).mul(m, 1, 1), new Vector3f(p.pn).mul(m, 1, 1), new Vector3f(p.pole).mul(m, 1, 1), null, FREE, THICK, Mth.clamp(p.grip, 0, 1));
        }
        /** место руки — как его отдаёт TACZ: конец кулака и направление предплечья остаются прежними, плечо — своё */
        static void gun(BodyArm.Arm a, Vector3f end, MultiBufferSource buf, int light, AbstractClientPlayer pl, boolean right) {
            float sc = a.sc * GUN; Vector3f d = new Vector3f(a.hand).normalize(), w = new Vector3f(end).sub(new Vector3f(d).mul(Arm.PAW * sc)), e = new Vector3f(w).sub(new Vector3f(d).mul(Arm.FORE * 1.3f * sc)), sh = new Vector3f();
            if (FirstPerson.shoulder(CAM.last().pose(), !right, sc * 17.72f / 16, sh)) { if (!right) sh.x = -sh.x; } else sh.set(right ? .28f : -.28f, -.30f, .10f).mul(sc);
            Vector3f to = new Vector3f(sh).sub(e); if (to.dot(d) > -.2f * to.length()) sh.set(e).sub(new Vector3f(d).mul(Arm.UPPER * sc));        // локоть не складывается вперёд
            Arm.block(CAM, buf, light, pl, !right, sh, w, d, new Vector3f(a.x).mul(right ? 1 : -1), a.pole, e, sc, 1, 1);
        }
    }
}
