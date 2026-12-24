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

/** Настоящие руки человека из stalface (кисть с пальцами, перчатка и рукав надетой одежды). Без stalface — прежние руки. */
final class Human {
    private Human() {}
    static final boolean ON = ModList.get().isLoaded("stalface");
    /** блоков в метре: свободные руки и руки на оружии (пушки — 48,9 точки модели на метр) */
    static final float FREE = 1.05f, GUN = 48.9f / 16;
    private static final float[] F = new float[20], G = new float[20];

    static boolean ready(MultiBufferSource buf, AbstractClientPlayer pl) { return ON && ArmsRender.human && In.ready(buf, pl); }
    /** какие руки сейчас перед камерой: 1 — правая, 2 — левая; на теле они спрятаны */
    static void up(int mask) { if (ON) In.up(mask); }
    static void free(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, ArmsAnim.Pose p, boolean right) { In.free(ps, buf, light, pl, p, right); }

    /** рука на оружии TACZ: ps — место руки, как его отдаёт TACZ (плечо в начале, кисть внизу) */
    static boolean gun(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, boolean right) { return ready(buf, pl) && In.gun(ps, buf, light, pl, right); }

    private static final class In {
        private static final Vector3f[] WR = {new Vector3f(), new Vector3f(1, 0, 0)};
        private static final PoseStack CAM = new PoseStack();
        static boolean gun(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, boolean right) {
            var st = pl.getMainHandItem(); Grips.Gun g = Grips.of(st); if (g == null) return false; FirstPerson.arms(3); int k = right ? 0 : 1; Grips.Side s = right ? g.right() : g.left(); float[] f = Grips.fingers(st, g, k); System.arraycopy(f, 0, G, 0, 20);
            if (right) { float t = (System.currentTimeMillis() - Motion.shotAt) / 90f; if (t >= 0 && t < 1) { float p = (float) Math.sin(t * Math.PI); G[6] += .30f * p; G[7] += .18f * p; } }      // спуск
            Matrix4f m = new Matrix4f(ps.last().pose()); if (!right) m = new Matrix4f().scaling(-1, 1, 1).mul(m).scale(-1, 1, 1);                                                                // левая — в отражённом мире
            Vector3f o = m.transformPosition(new Vector3f(-6 / 16f, 12 / 16f, 0)), x = m.transformDirection(new Vector3f(1, 0, 0)), y = m.transformDirection(new Vector3f(0, 1, 0)); float sg = x.length(); x.normalize(); y.sub(new Vector3f(x).mul(y.dot(x))).normalize(); Vector3f z = new Vector3f(x).cross(y); float sc = GUN * sg;
            Matrix4f h = new Matrix4f(x.x, x.y, x.z, 0, y.x, y.y, y.z, 0, z.x, z.y, z.z, 0, o.x, o.y, o.z, 1).scale(sc); float[] p = Grips.push(k), q = s.shift(); h.translate(-q[0] * p[1], -q[1] * p[1], -q[2] * p[1]).mul(s.hand()).translate(Arm.PN0.x * p[0], Arm.PN0.y * p[0], Arm.PN0.z * p[0]);
            Vector3f sh = new Vector3f(); if (!FirstPerson.shoulder(CAM.last().pose(), !right, sc, sh)) sh.set(right ? .20f : .17f, -.25f, right ? .02f : -.02f).mul(sc);
            // пистолет в двух руках — кисти рядом, локти врозь; у цевья левый локоть под стволом
            Vector3f wr = h.transformPosition(new Vector3f(Arm.wrist())).div(sc); if (!right) wr.x = -wr.x; WR[k].set(wr); float near = Mth.clamp((.24f - WR[0].distance(WR[1])) / .10f, 0, 1); Vector3f pole = right ? new Vector3f(.75f, -1, .35f) : new Vector3f(.45f, -1, .05f).lerp(new Vector3f(.80f, -1, .25f), near);
            Arm.draw(CAM, buf, light, pl, !right, sh, pole, h, sc, G); return true;
        }
        static boolean ready(MultiBufferSource b, AbstractClientPlayer pl) { return Arm.ready(b, pl); }
        static void up(int m) { FirstPerson.arms(m); }
        static void free(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, ArmsAnim.Pose p, boolean right) {
            float s = p.open + p.relaxed + p.grip; if (s < 1e-4f) s = 1; for (int i = 0; i < 20; i++) F[i] = (Arm.OPEN[i] * p.open + Arm.RELAXED[i] * p.relaxed + Arm.FIST[i] * p.grip) / s;
            Matrix4f h = Arm.hand(p.w, p.h, p.pn, FREE); Vector3f sh = new Vector3f(); if (!FirstPerson.shoulder(ps.last().pose(), !right, FREE, sh)) sh.set(ArmsAnim.SHOULDER); Arm.draw(ps, buf, light, pl, !right, sh, p.pole, h, FREE, F);
        }
    }
}
