package ru.tvink.stalarms;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraftforge.fml.ModList;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import ru.tvink.stalface.client.Arm;
import ru.tvink.stalface.client.FirstPerson;

/** Настоящие руки человека из stalface (кисть с пальцами, перчатка и рукав надетой одежды). Без stalface — прежние руки. */
final class Human {
    private Human() {}
    static final boolean ON = ModList.get().isLoaded("stalface");
    /** блоков в метре: свободные руки и руки на оружии (пушки — 29,3 точки на метр) */
    static final float FREE = 1.05f, GUN = 29.3f / 16;
    private static final float[] F = new float[20], G = new float[20];

    static boolean ready(MultiBufferSource buf, AbstractClientPlayer pl) { return ON && ArmsRender.human && In.ready(buf, pl); }
    /** какие руки сейчас перед камерой: 1 — правая, 2 — левая; на теле они спрятаны */
    static void up(int mask) { if (ON) In.up(mask); }
    static void free(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, ArmsAnim.Pose p, boolean right) { In.free(ps, buf, light, pl, p, right); }

    private static final class In {
        static boolean ready(MultiBufferSource b, AbstractClientPlayer pl) { return Arm.ready(b, pl); }
        static void up(int m) { FirstPerson.arms(m); }
        static void free(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, ArmsAnim.Pose p, boolean right) {
            float s = p.open + p.relaxed + p.grip; if (s < 1e-4f) s = 1; for (int i = 0; i < 20; i++) F[i] = (Arm.OPEN[i] * p.open + Arm.RELAXED[i] * p.relaxed + Arm.FIST[i] * p.grip) / s;
            Matrix4f h = Arm.hand(p.w, p.h, p.pn, FREE); Arm.draw(ps, buf, light, pl, !right, new Vector3f(ArmsAnim.SHOULDER), p.pole, h, FREE, F);
        }
    }
}
