package ru.tvink.stalarms;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.util.Mth;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Quaternionf;

/**
 * Пушка от первого лица в движении. Поза — сдвиг (x вправо, y вверх, z к себе, блоки) и поворот (градусы: rx ствол вверх,
 * ry ствол влево, rz верх пушки влево) вокруг рукоятки; позы состояний складываются с весами из Motion.
 * Левая рука умеет отпускать цевьё: бег с пистолетом, лечь (упереться в землю), ползком (подтягиваться).
 */
final class GunMotion {
    private GunMotion() {}

    static final class P6 {
        float x, y, z, rx, ry, rz;
        void add(float[] a, float w) { x += a[0] * w; y += a[1] * w; z += a[2] * w; rx += a[3] * w; ry += a[4] * w; rz += a[5] * w; }
        void clear() { x = y = z = rx = ry = rz = 0; }
    }
    static final P6 P = new P6();
    static final float[] PIVOT = {0.2f, -0.28f, -0.85f};

    // ---- позы (подобраны в игре): x, y, z, rx, ry, rz
    static final float[] RUN_RIFLE = {-0.02f, -0.10f, 0.10f, 14, 48, 30}, RUN_SMG = {-0.02f, -0.06f, 0.10f, 34, 34, 24}, RUN_HEAVY = {-0.04f, -0.13f, 0.12f, -16, 44, -14},
            RUN_PISTOL = {0.02f, 0.02f, 0.16f, 62, 12, 10};
    static final float[] CROUCH = {-0.03f, -0.02f, 0.05f, 0, 0, 6}, PRONE = {-0.02f, -0.015f, 0.08f, 0, 0, 2.5f};
    static final float[] CRAWL = {-0.02f, -0.13f, 0.02f, 4, 24, 42};
    static final float[] DROP1 = {-0.02f, -0.24f, 0.10f, -20, 26, 24}, DROP2 = {-0.02f, -0.20f, 0.02f, 10, 10, 12}, RISE = {-0.03f, -0.20f, 0.10f, 26, 26, 20};

    /** вес свободной левой руки и её поза в системе EmptyHands */
    static float leftW;
    static final ArmsAnim.Pose LEFT = new ArmsAnim.Pose();

    /** сложить позу на этот кадр */
    static void compute(String type) {
        P.clear(); leftW = 0;
        float hip = 1 - Motion.aim, free = 1 - Motion.busy, pr = Motion.prone, s1 = Mth.sin(Motion.phase), c2 = Mth.cos(2 * Motion.phase), s2 = Mth.sin(2 * Motion.phase);
        boolean pistol = "pistol".equals(type), heavy = "mg".equals(type) || "rpg".equals(type), big = heavy || "sniper".equals(type);
        float mass = pistol ? 0.8f : heavy ? 1.35f : big ? 1.15f : 1;

        // --- бег: поза по виду оружия + раскачка восьмёркой
        float run = Motion.sprint * hip * free * (1 - Motion.air * 0.45f);
        String rn = pistol ? "pistol" : "smg".equals(type) ? "smg" : big ? "heavy" : "rifle";
        float[] rp = Dev.a("pose.run." + rn, pistol ? RUN_PISTOL : "smg".equals(type) ? RUN_SMG : big ? RUN_HEAVY : RUN_RIFLE);
        P.add(rp, run);
        float a = run * mass;
        if (pistol) { P.x += 0.02f * a * s1; P.y += a * (0.05f * s1 + 0.012f * c2); P.z += -0.06f * a * s1; P.rx += 9 * a * s1; P.rz += 4 * a * s1; }
        else { P.x += 0.045f * a * s1; P.y += -0.030f * a * c2; P.z += 0.02f * a * s2; P.rx += 3.5f * a * c2; P.ry += 5.5f * a * s1; P.rz += 6.5f * a * Mth.sin(Motion.phase - 0.5f); }

        // --- шаг: лёгкая восьмёрка; в приседе тише, в прицеле почти нет
        float wk = Motion.walk * (1 - Mth.clamp(Motion.sprint, 0, 1)) * (1 - pr) * (0.10f + 0.90f * hip) * (1 - 0.35f * Motion.crouch) * mass;
        P.x += 0.012f * wk * s1; P.y += -0.009f * wk * c2 - 0.012f * wk * hip; P.z += 0.006f * wk * s2;
        P.rx += 0.7f * wk * Mth.cos(2 * Motion.phase + 0.7f); P.ry += 1.0f * wk * s1; P.rz += 1.5f * wk * Mth.sin(Motion.phase - 0.6f);
        // --- вбок и вперёд-назад: пушка запаздывает и заваливается
        float sd = Motion.side * (1 - Mth.clamp(Motion.sprint, 0, 1)) * (0.15f + 0.85f * hip);
        P.x -= 0.022f * sd; P.rz -= 3.6f * sd; P.ry += 1.2f * sd;
        P.z += 0.018f * Motion.fwd * hip * (1 - Mth.clamp(Motion.sprint, 0, 1)); P.y -= 0.006f * Math.abs(Motion.fwd) * hip;

        // --- присед: оружие ближе и чуть набок, при самом движении — кивок
        float cr = Motion.crouch * (1 - pr);
        P.add(Dev.a("pose.crouch", CROUCH), cr * hip);
        float cv = Mth.clamp(Motion.crouchV, -6, 6) * (0.25f + 0.75f * hip) * (1 - pr);
        P.y -= 0.0085f * cv; P.rx -= 0.9f * cv; P.rz += 0.8f * cv;

        // --- прыжок, полёт, приземление
        float j = 0.35f + 0.65f * hip;
        P.y -= 0.10f * Motion.fall * j; P.rx -= 12 * Motion.fall * j; P.rz += 5 * Motion.air * j; P.z += 0.02f * Motion.air * j;
        P.y -= 0.085f * Motion.land * j * mass; P.rx -= 6.5f * Motion.land * j; P.rz += 3 * Motion.land * j;
        // --- поворот взгляда: крен
        P.rz -= 5.5f * Motion.turn * (0.2f + 0.8f * hip); P.x -= 0.012f * Motion.turn * hip;
        // --- выглядывание
        P.rz -= 5 * Motion.lean * hip; P.x += 0.02f * Motion.lean * hip;

        // --- лежит
        float still = pr >= 1 ? 1 : Motion.smooth((pr - 0.6f) / 0.4f);
        P.add(Dev.a("pose.prone", PRONE), still * hip);
        if (pr > 0 && pr < 1) {
            if (Motion.goingDown) {                                              // присел, пушку в сторону, левая — в землю, на живот, пушку в плечо
                float d1 = Motion.bump(pr, 0, 0.34f, 0.46f, 0.80f), d2 = Motion.bump(pr, 0.46f, 0.72f, 0.76f, 1);
                P.add(Dev.a("pose.drop1", DROP1), d1 * (0.4f + 0.6f * free)); P.add(Dev.a("pose.drop2", DROP2), d2 * (0.4f + 0.6f * free));
                P.y -= 0.05f * Motion.bump(pr, 0.80f, 0.87f, 0.87f, 1);
                hand(Motion.bump(pr, 0.14f, 0.38f, 0.62f, 0.90f) * free, ground(pr));
            } else {                                                             // встаёт: оттолкнулся левой, пушка вверх-вбок, поднялся
                float q = 1 - pr;
                P.add(Dev.a("pose.rise", RISE), Motion.bump(q, 0, 0.36f, 0.46f, 0.95f) * (0.4f + 0.6f * free));
                hand(Motion.bump(q, 0.02f, 0.24f, 0.40f, 0.68f) * free, PUSH);
            }
        }
        // --- ползком: пушка плашмя в правой, руки работают по очереди
        float cw = Motion.crawl * hip * free;
        if (cw > 0.001f) {
            float s = Mth.sin(Motion.crawlPhase), c = Mth.cos(Motion.crawlPhase);
            P.add(Dev.a("pose.crawl", CRAWL), cw);
            P.x += 0.05f * cw * s; P.z += 0.13f * cw * c; P.y += 0.055f * cw * Math.max(0, s) - 0.02f * cw; P.rz += 9 * cw * s; P.ry += 7 * cw * c; P.rx += 5 * cw * s;
            crawlHand(TMP, Motion.crawlPhase);
            hand(cw, TMP);
        }
        // --- пистолет на бегу: левая работает сама
        if (pistol && run > 0.001f) {
            TMP.copy(ArmsAnim.RUN_DOWN).lerp(ArmsAnim.RUN_UP, 0.5f - 0.5f * s1);
            hand(Motion.smooth(run * 1.3f), TMP);
        }
        float g = ArmsRender.gunMotion;
        P.x *= g; P.y *= g; P.z *= g; P.rx *= g; P.ry *= g; P.rz *= g;
    }
    static final ArmsAnim.Pose TMP = new ArmsAnim.Pose(), GROUND = new ArmsAnim.Pose();
    static final ArmsAnim.Pose PUSH = new ArmsAnim.Pose().set(ArmsAnim.v(0.20f, -0.30f, -0.40f), ArmsAnim.v(-0.35f, -0.25f, -1), ArmsAnim.v(0, -1, 0.15f), ArmsAnim.v(1, 0.2f, 0.2f), 1, 0, 0);

    static void hand(float w, ArmsAnim.Pose p) {
        if (w <= 0) return;
        if (leftW <= 0) LEFT.copy(p); else LEFT.lerp(p, w / (w + leftW));
        leftW = Math.max(leftW, Math.min(1, w));
    }
    /** рука тянется к земле впереди и принимает вес; к земле приближаемся — кисть поднимается в кадре */
    static ArmsAnim.Pose ground(float pr) {
        float k = Motion.smooth((pr - 0.2f) / 0.45f);
        return GROUND.set(ArmsAnim.v(0.19f, Mth.lerp(k, -0.40f, -0.24f), Mth.lerp(k, -0.36f, -0.50f)), ArmsAnim.v(-0.25f, Mth.lerp(k, -0.7f, 0.05f), -1), ArmsAnim.v(0, -1, -0.2f),
                ArmsAnim.v(1, -0.3f, 0.3f), 1, 0, 0);
    }
    /** гребок: 0…π — упёрлась и тянет назад, π…2π — вынос вперёд по воздуху */
    static void crawlHand(ArmsAnim.Pose o, float ph) {
        float c = Mth.cos(ph), s = Mth.sin(ph), up = Math.max(0, -s);
        o.set(ArmsAnim.v(0.155f + 0.035f * up, -0.265f + 0.085f * up - 0.012f * Math.max(0, s), -0.43f - 0.17f * c),
                ArmsAnim.v(-0.38f + 0.18f * up, 0.05f + 0.35f * up - 0.10f * Math.max(0, s), -1), ArmsAnim.v(0.1f, -1, 0), ArmsAnim.v(1, -0.25f + 0.5f * Math.max(0, s), 0.5f),
                0.5f * up, 0.3f, 0.7f - 0.5f * up);
    }

    private static final Matrix4f M = new Matrix4f(), B = new Matrix4f(), INV = new Matrix4f();
    /** матрица движения в системе камеры */
    static Matrix4f matrix() {
        Quaternionf q = Axis.YP.rotationDegrees(P.ry).mul(Axis.XP.rotationDegrees(P.rx)).mul(Axis.ZP.rotationDegrees(P.rz));
        return M.identity().translate(P.x + PIVOT[0], P.y + PIVOT[1], P.z + PIVOT[2]).rotate(q).translate(-PIVOT[0], -PIVOT[1], -PIVOT[2]);
    }
    /**
     * поза TACZ сейчас = V · T(0,1.5,0) · Rz180 (V — запаздывание за взглядом); вставить движение между V и остальным:
     * новая = V · M · T·Rz = поза · (T·Rz)⁻¹ · M · (T·Rz)
     */
    static void apply(PoseStack ps, ItemType t) {
        compute(t.type());
        Matrix4f m = matrix(), pose = ps.last().pose();
        B.identity().translate(0, 1.5f, 0).rotateZ(Mth.PI);
        Matrix4f bi = new Matrix4f(B).invert(), v = new Matrix4f(pose).mul(bi);     // V
        Matrix4f local = new Matrix4f(bi).mul(m).mul(B);
        pose.mul(local);
        ps.last().normal().mul(new Matrix3f(local));
        Motion.gunInv = new Matrix4f(v).mul(INV.set(m).invert()).mul(new Matrix4f(v).invert());
    }
    interface ItemType { String type(); }
}
