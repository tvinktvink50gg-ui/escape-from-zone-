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
 * Состояния: стоит (дыхание), идёт (покачивание), бежит (руки согнуты в локтях, кулаки, работают попеременно),
 * удар, осмотр на F (тыльная сторона → ладонь вбок → ладонями к себе → сжать/разжать → опустить).
 * Подбор поз — dev/src/arms/ik.py (та же математика, рендер в картинку).
 */
public final class ArmsAnim {
    private ArmsAnim() {}

    public static final class Pose {
        public final Vector3f w = new Vector3f(), h = new Vector3f(), pn = new Vector3f(), pole = new Vector3f();
        public float open, relaxed, grip;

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

    static float[] v(float x, float y, float z) { return new float[]{x, y, z}; }

    // ---- ключевые позы правой руки
    static final Pose IDLE = new Pose().set(v(0.17f, -0.22f, -0.42f), v(-0.25f, 0.05f, -1), v(-0.8f, -0.5f, 0), v(0.5f, -1, 0.3f), 0, 1, 0);
    static final Pose BACK = new Pose().set(v(0.12f, -0.13f, -0.33f), v(-0.3f, 0.7f, -0.6f), v(0.15f, 0.3f, -1), v(0.6f, -1, 0), 0.7f, 0.3f, 0);
    static final Pose SIDE = new Pose().set(v(0.12f, -0.13f, -0.34f), v(-0.3f, 0.7f, -0.6f), v(-1, 0.1f, -0.1f), v(0.6f, -1, 0), 1, 0, 0);
    static final Pose PALMS = new Pose().set(v(0.12f, -0.13f, -0.33f), v(-0.3f, 0.7f, -0.6f), v(-0.2f, -0.2f, 1), v(0.6f, -1, 0), 1, 0, 0);
    static final Pose FIST = new Pose().set(v(0.12f, -0.14f, -0.34f), v(-0.3f, 0.7f, -0.6f), v(-0.3f, -0.2f, 1), v(0.6f, -1, 0), 0, 0, 1);
    static final Pose RUN_UP = new Pose().set(v(0.15f, -0.20f, -0.36f), v(-0.2f, 0.5f, -1), v(-1, 0, 0), v(0.4f, -1, 0.6f), 0, 0.2f, 0.8f);
    static final Pose RUN_DOWN = new Pose().set(v(0.22f, -0.42f, -0.05f), v(0, -0.3f, -1), v(-1, 0, 0), v(0.2f, -0.3f, 1), 0, 0.2f, 0.8f);
    static final Pose PUNCH = new Pose().set(v(0.10f, -0.14f, -0.58f), v(-0.1f, 0.1f, -1), v(-0.3f, -1, 0), v(0.5f, -1, 0.2f), 0, 0, 1);

    // ---- состояние
    static float sprintW, moveW, inspectT = -1, lastTime;
    static final float INSPECT_LEN = 4.4f;
    public static void inspect() { if (inspectT < 0 || inspectT > 3.6f) inspectT = 0; }
    static final Pose tmp = new Pose(), tmp2 = new Pose();
    public static final Vector3f SHOULDER = new Vector3f(0.20f, -0.27f, 0.02f);

    /** обновить таймеры и вычислить позы обеих рук на кадр */
    static void compute(LocalPlayer pl, float pt, Pose right, Pose left) {
        float time = (pl.tickCount + pt) / 20f;
        float dt = Mth.clamp(time - lastTime, 0, 0.1f); lastTime = time;
        double vx = pl.getDeltaMovement().x, vz = pl.getDeltaMovement().z;
        double sp = Math.sqrt(vx * vx + vz * vz);
        float wantMove = pl.onGround() ? (float) Mth.clamp(sp / 0.2, 0, 1) : 0.4f;
        float wantSprint = pl.isSprinting() && sp > 0.1 ? 1 : 0;
        moveW += (wantMove - moveW) * Math.min(1, dt * 6);
        sprintW += (wantSprint - sprintW) * Math.min(1, dt * 5);
        if (inspectT >= 0) { inspectT += dt; if (inspectT > INSPECT_LEN || sprintW > 0.5f) inspectT = -1; }
        float phase = Mth.lerp(pt, pl.walkDistO, pl.walkDist) * 3.0f;
        arm(right, time, phase, 0f, pl.getAttackAnim(pt));
        arm(left, time, phase + Mth.PI, 0.25f, 0f);
    }

    static void arm(Pose out, float time, float phase, float lag, float swing) {
        out.copy(IDLE);
        float br = Mth.sin(time * 1.6f + lag * 4);                           // дыхание
        out.w.y += 0.004f * br; out.w.z += 0.003f * br;
        float s = Mth.sin(phase);                                             // шаг
        out.w.y += moveW * (0.010f * Math.abs(s) - 0.006f); out.w.z += moveW * 0.012f * s; out.w.x += moveW * 0.004f * s;
        if (sprintW > 0.001f) {                                               // бег
            tmp.copy(RUN_DOWN).lerp(RUN_UP, 0.5f + 0.5f * s);
            out.lerp(tmp, sprintW);
        }
        if (inspectT >= 0) {                                                  // осмотр
            float t = inspectT - lag;
            inspectPose(tmp2, Math.max(0, t), time);
            float env = smooth(t / 0.6f) * (1 - smooth((t - (INSPECT_LEN - 0.8f)) / 0.65f));
            out.lerp(tmp2, env);
        }
        if (swing > 0) out.lerp(PUNCH, Mth.sin(swing * Mth.PI));             // удар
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
