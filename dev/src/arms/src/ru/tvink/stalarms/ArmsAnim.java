package ru.tvink.stalarms;

import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import org.joml.Vector3f;

/**
 * Процедурные анимации пустых рук от первого лица (обе руки, с локтем — см. EmptyHands, двухзвенный IK).
 *
 * Поза руки задаётся в системе камеры (x вправо, y вверх, −z вперёд), для правой руки; левая — зеркально:
 *   W — где запястье, h — куда направлены пальцы, pn — куда смотрит ладонь, pole — куда «торчит» локоть,
 *   и смесь поз пальцев (раскрытая / расслабленная / кулак).
 * Состояния берутся из Motion: стоит (дыхание), идёт (маятник), бежит (кулаки, работают попеременно), присел, прыжок,
 * ложится (упор в землю), лежит, ползёт (гребки по очереди), встаёт; удар, осмотр на F (тыльная сторона → ладонь вбок → ладонями к себе → сжать/разжать → опустить).
 * Подбор поз — dev/src/arms/ik.py (та же математика, рендер в картинку).
 */
public final class ArmsAnim {
    private ArmsAnim() {}

    public static final class Pose {
        public final Vector3f w = new Vector3f(), h = new Vector3f(), pn = new Vector3f(), pole = new Vector3f();
        public float open, relaxed, grip;
        /** насколько рука поднята из висячего положения */
        public float up;

        Pose set(float[] w, float[] h, float[] pn, float[] pole, float open, float relaxed, float grip) {
            this.w.set(w[0], w[1], w[2]); this.h.set(h[0], h[1], h[2]).normalize(); this.pn.set(pn[0], pn[1], pn[2]).normalize();
            this.pole.set(pole[0], pole[1], pole[2]).normalize(); this.open = open; this.relaxed = relaxed; this.grip = grip; return this;
        }
        Pose copy(Pose o) {
            w.set(o.w); h.set(o.h); pn.set(o.pn); pole.set(o.pole); open = o.open; relaxed = o.relaxed; grip = o.grip; return this;
        }
        /** this = this·(1−t) + o·t (направления нормируются в IK) */
        Pose lerp(Pose o, float t) {
            w.lerp(o.w, t); h.lerp(o.h, t); pn.lerp(o.pn, t); pole.lerp(o.pole, t);
            open += (o.open - open) * t; relaxed += (o.relaxed - relaxed) * t; grip += (o.grip - grip) * t; return this;
        }
    }

    /** подбор позы на ходу: arm.<имя>=запястье x,y,z, пальцы x,y,z[, ладонь x,y,z, локоть x,y,z, раскрыта, расслаблена, кулак] */
    static Pose dv(String k, Pose d) {
        if (Dev.P == null || Dev.P.getProperty("arm." + k) == null) return d;
        float[] a = Dev.a("arm." + k, new float[]{d.w.x, d.w.y, d.w.z, d.h.x, d.h.y, d.h.z, d.pn.x, d.pn.y, d.pn.z, d.pole.x, d.pole.y, d.pole.z, d.open, d.relaxed, d.grip});
        return new Pose().set(v(a[0], a[1], a[2]), v(a[3], a[4], a[5]), v(a[6], a[7], a[8]), v(a[9], a[10], a[11]), a[12], a[13], a[14]);
    }
    static float[] v(float x, float y, float z) { return new float[]{x, y, z}; }

    // ---- ключевые позы правой руки
    static final Pose IDLE = new Pose().set(v(0.215f, -0.285f, -0.40f), v(-0.28f, 0.28f, -1), v(-0.85f, -0.5f, 0), v(0.6f, -1, 0.3f), 0.1f, 0.9f, 0);
    /** рука висит вдоль тела — ниже кадра */
    static final Pose HANG = new Pose().set(v(0.25f, -0.66f, -0.06f), v(0, -1, -0.12f), v(-1, 0, 0), v(0.45f, -0.2f, 1), 0, 1, 0);
    static boolean hang;
    static final Pose BACK = new Pose().set(v(0.12f, -0.13f, -0.33f), v(-0.3f, 0.7f, -0.6f), v(0.15f, 0.3f, -1), v(0.6f, -1, 0), 0.7f, 0.3f, 0);
    static final Pose SIDE = new Pose().set(v(0.12f, -0.13f, -0.34f), v(-0.3f, 0.7f, -0.6f), v(-1, 0.1f, -0.1f), v(0.6f, -1, 0), 1, 0, 0);
    static final Pose PALMS = new Pose().set(v(0.12f, -0.13f, -0.33f), v(-0.3f, 0.7f, -0.6f), v(-0.2f, -0.2f, 1), v(0.6f, -1, 0), 1, 0, 0);
    static final Pose FIST = new Pose().set(v(0.12f, -0.14f, -0.34f), v(-0.3f, 0.7f, -0.6f), v(-0.3f, -0.2f, 1), v(0.6f, -1, 0), 0, 0, 1);
    static final Pose RUN_UP = new Pose().set(v(0.135f, -0.165f, -0.335f), v(-0.45f, 0.95f, -0.75f), v(-0.85f, -0.35f, 0.2f), v(0.55f, -1, 0.35f), 0, 0, 1),
            RUN_MID = new Pose().set(v(0.205f, -0.265f, -0.335f), v(-0.35f, 0.45f, -1), v(-0.95f, -0.3f, 0), v(0.5f, -1, 0.5f), 0, 0, 1);
    static final Pose RUN_DOWN = new Pose().set(v(0.265f, -0.40f, -0.17f), v(-0.15f, 0.05f, -1), v(-1, -0.1f, 0), v(0.4f, -0.6f, 1), 0, 0, 1);
    static final Pose PUNCH = new Pose().set(v(0.10f, -0.14f, -0.58f), v(-0.1f, 0.1f, -1), v(-0.3f, -1, 0), v(0.5f, -1, 0.2f), 0, 0, 1);

    static final Pose CROUCH = new Pose().set(v(0.215f, -0.225f, -0.37f), v(-0.24f, 0.32f, -1), v(-0.9f, -0.45f, 0), v(0.6f, -1, 0.3f), 0.15f, 0.85f, 0);
    static final Pose AIR = new Pose().set(v(0.235f, -0.185f, -0.37f), v(-0.15f, 0.45f, -1), v(-0.6f, -0.8f, 0), v(0.9f, -0.7f, 0.2f), 0.6f, 0.4f, 0);
    /** лёжа: предплечья на земле перед собой */
    static final Pose PRONE = new Pose().set(v(0.165f, -0.265f, -0.37f), v(-0.60f, 0.0f, -1), v(0.05f, -1, 0), v(1, -0.15f, 0.4f), 0.35f, 0.65f, 0);
    /** упор: ладонь на земле впереди */
    static final Pose BRACE = new Pose().set(v(0.175f, -0.255f, -0.41f), v(-0.22f, -0.02f, -1), v(0, -1, -0.1f), v(1, -0.2f, 0.4f), 1, 0, 0);
    static final Pose REACH = new Pose().set(v(0.19f, -0.36f, -0.38f), v(-0.1f, -0.55f, -1), v(0, -1, -0.4f), v(1, -0.3f, 0.3f), 1, 0, 0);

    // ---- состояние
    static float inspectT = -1, lastTime;
    static final float INSPECT_LEN = 4.4f;
    public static void inspect() { if (inspectT < 0 || inspectT > 3.6f) inspectT = 0; }
    static final Pose tmp = new Pose(), tmp2 = new Pose();
    public static final Vector3f SHOULDER = new Vector3f(0.20f, -0.27f, 0.02f);

    /** обновить таймеры и вычислить позы обеих рук на кадр (движение — Motion) */
    static void compute(LocalPlayer pl, float pt, Pose right, Pose left) {
        float time = (pl.tickCount + pt) / 20f;
        float dt = Mth.clamp(time - lastTime, 0, 0.1f); lastTime = time;
        if (inspectT >= 0) { inspectT += dt; if (inspectT > INSPECT_LEN || Motion.sprint > 0.5f || Motion.prone > 0.05f && Motion.prone < 1 || Motion.crawl > 0.3f) inspectT = -1; }
        arm(right, time, Motion.phase, 0f, pl.getAttackAnim(pt), false);
        arm(left, time, Motion.phase + Mth.PI, 0.25f, 0f, true);
    }

    static final Pose tmp3 = new Pose();
    static void arm(Pose out, float time, float phase, float lag, float swing, boolean left) {
        out.copy(hang ? HANG : dv("idle", IDLE)); float up = 0;
        float pr = Motion.prone, run = Mth.clamp(Motion.sprint, 0, 1), s = Mth.sin(phase), c2 = Mth.cos(2 * phase);
        float br = Mth.sin(time * 1.6f + lag * 4);                           // дыхание
        out.w.y += 0.004f * br; out.w.z += 0.003f * br;
        if (!hang) out.lerp(dv("crouch", CROUCH), Mth.clamp(Motion.crouch, 0, 1.1f) * (1 - pr));
        // --- шаг: руки идут маятником навстречу друг другу
        float mv = hang ? 0 : Motion.walk * (1 - run) * (1 - 0.45f * Motion.crouch);
        out.w.z -= mv * 0.036f * s; out.w.y += mv * (0.020f * s - 0.006f * c2 - 0.006f); out.w.x -= mv * 0.006f * s; out.h.y += mv * 0.12f * s;
        // --- бег: кулаки, согнутые локти, работают попеременно; рывок вверх быстрее, чем уход вниз
        if (run > 0.001f) {
            float q = Mth.sin(phase + 0.45f * Mth.sin(phase));
            tmp.copy(dv("mid", RUN_MID));                                      // дуга через три позы: вниз-назад → пояс → к груди
            if (q >= 0) tmp.lerp(dv("up", RUN_UP), q); else tmp.lerp(dv("down", RUN_DOWN), -q);
            tmp.w.y -= 0.010f * c2;
            out.lerp(tmp, Motion.smooth(run) * (1 - 0.6f * Motion.air)); up = run;
        }
        out.lerp(dv("air", AIR), Motion.air * 0.8f * (1 - pr)); up = Math.max(up, Math.max(Motion.air, pr));
        out.w.y -= 0.10f * Motion.fall + 0.075f * Motion.land; out.w.y -= 0.006f * Mth.clamp(Motion.crouchV, -6, 6) * (1 - pr);
        // --- лечь / встать / ползком
        if (pr > 0) {
            float still = pr >= 1 ? 1 : Motion.smooth((pr - 0.62f) / 0.38f);
            out.lerp(dv("prone", PRONE), still);
            if (pr < 1) {
                float d = left ? 0 : 0.05f;                                     // левая касается земли чуть раньше
                if (Motion.goingDown) { out.lerp(dv("reach", REACH), Motion.bump(pr, 0.02f + d, 0.30f + d, 0.36f + d, 0.60f)); out.lerp(dv("brace", BRACE), Motion.bump(pr, 0.32f + d, 0.58f + d, 0.70f, 0.96f)); }
                else { float q = 1 - pr; out.lerp(dv("brace", BRACE), Motion.bump(q, 0, 0.22f, 0.34f, 0.66f)); out.w.y -= 0.05f * Motion.bump(q, 0.2f, 0.45f, 0.5f, 0.9f); }
            }
            if (Motion.crawl > 0.001f) { GunMotion.crawlHand(tmp3, Motion.crawlPhase + (left ? 0 : Mth.PI)); out.lerp(tmp3, Motion.crawl); }
        }
        if (inspectT >= 0) {                                                  // осмотр
            float t = inspectT - lag;
            inspectPose(tmp2, Math.max(0, t), time);
            float env = smooth(t / 0.6f) * (1 - smooth((t - (INSPECT_LEN - 0.8f)) / 0.65f));
            out.lerp(tmp2, env); up = Math.max(up, env);
        }
        if (swing > 0) { out.lerp(PUNCH, Mth.sin(swing * Mth.PI)); up = 1; } out.up = up;             // удар
    }

    static void inspectPose(Pose o, float t, float time) {
        if (t < 1.3f) {                                                       // тыльной стороной, пошевелить пальцами
            o.copy(BACK);
            float k = Mth.clamp((t - 0.5f) / 0.8f, 0, 1), wig = 0.5f + 0.5f * Mth.sin(time * 9);
            o.open = 0.4f + 0.6f * (1 - k * wig * 0.5f); o.relaxed = 1 - o.open;
        } else if (t < 1.85f) o.copy(BACK).lerp(SIDE, smooth((t - 1.3f) / 0.55f));
        else if (t < 2.4f) o.copy(SIDE).lerp(PALMS, smooth((t - 1.85f) / 0.55f));
        else if (t < 3.3f) o.copy(PALMS).lerp(FIST, Mth.sin(Mth.clamp((t - 2.4f) / 0.9f, 0, 1) * Mth.PI));
        else o.copy(PALMS).lerp(SIDE, smooth((t - 3.3f) / 0.5f));
    }

    static float smooth(float x) { x = Mth.clamp(x, 0, 1); return x * x * (3 - 2 * x); }
}
