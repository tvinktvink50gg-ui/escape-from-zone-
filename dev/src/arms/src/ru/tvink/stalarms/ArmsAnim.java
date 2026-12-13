package ru.tvink.stalarms;

import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;

/**
 * Процедурные анимации пустых рук от первого лица (обе руки).
 *
 * Поза руки — {@link Pose}: где «локоть» (начало рукава) в системе камеры, повороты (рысканье, подъём, разворот кисти
 * вокруг предплечья) и смесь поз пальцев (раскрытая / расслабленная / кулак). Позы задаются для правой руки,
 * левая — зеркально. Состояния смешиваются плавно:
 *   стоит → дыхание; идёт → покачивание в такт шагам; бежит → руки работают попеременно, кулаки;
 *   удар → правая выбрасывается вперёд; F → осмотр рук (тыльная сторона, разворот ладонями к себе, сжать-разжать).
 * Подбор чисел — dev/src/arms/sim.py (та же математика, рендер в картинку).
 */
public final class ArmsAnim {
    private ArmsAnim() {}

    public static final class Pose {
        public float x, y, z, yaw, pitch, roll, open, relaxed, grip;
        Pose set(float x, float y, float z, float yaw, float pitch, float roll, float open, float relaxed, float grip) {
            this.x = x; this.y = y; this.z = z; this.yaw = yaw; this.pitch = pitch; this.roll = roll;
            this.open = open; this.relaxed = relaxed; this.grip = grip; return this;
        }
        Pose copy(Pose o) { return set(o.x, o.y, o.z, o.yaw, o.pitch, o.roll, o.open, o.relaxed, o.grip); }
        /** this = this·(1−t) + o·t */
        Pose lerp(Pose o, float t) {
            x += (o.x - x) * t; y += (o.y - y) * t; z += (o.z - z) * t; yaw += (o.yaw - yaw) * t; pitch += (o.pitch - pitch) * t;
            roll += (o.roll - roll) * t; open += (o.open - open) * t; relaxed += (o.relaxed - relaxed) * t; grip += (o.grip - grip) * t;
            return this;
        }
    }

    // ---- опорные позы (правая рука): x, y, z, рысканье, подъём, разворот, open, relaxed, grip
    static final Pose IDLE = new Pose().set(0.25f, -0.17f, -0.22f, 8, 72, 95, 0, 1, 0);
    static final Pose RAISED = new Pose().set(0.20f, -0.15f, -0.21f, 25, 113, 100, 0.6f, 0.4f, 0);      // тыльной стороной к себе
    static final Pose PALMS = new Pose().set(0.19f, -0.15f, -0.21f, 26, 112, -85, 0.8f, 0.2f, 0);       // ладонями к себе
    static final Pose FIST = new Pose().set(0.19f, -0.15f, -0.22f, 26, 110, -70, 0, 0, 1);
    static final Pose SPRINT = new Pose().set(0.24f, -0.245f, -0.27f, 6, 74, 75, 0, 0.35f, 0.65f);

    // ---- состояние
    static float sprintW, moveW, inspectT = -1, lastTime;
    static final float INSPECT_LEN = 4.2f;
    public static void inspect() { if (inspectT < 0 || inspectT > 3.4f) inspectT = 0; }
    public static boolean inspecting() { return inspectT >= 0; }

    static final Pose tmp = new Pose(), tmp2 = new Pose();

    /** обновить таймеры и вычислить позы обеих рук на этот кадр */
    static void compute(LocalPlayer pl, float pt, Pose right, Pose left) {
        float time = (pl.tickCount + pt) / 20f;
        float dt = Mth.clamp(time - lastTime, 0, 0.1f); lastTime = time;
        // плавные веса движения
        double sp = Math.sqrt(pl.getDeltaMovement().x * pl.getDeltaMovement().x + pl.getDeltaMovement().z * pl.getDeltaMovement().z);
        boolean ground = pl.onGround();
        float wantMove = ground ? (float) Mth.clamp(sp / 0.2, 0, 1) : 0.3f;
        float wantSprint = pl.isSprinting() && ground && sp > 0.1 ? 1 : 0;
        moveW += (wantMove - moveW) * Math.min(1, dt * 6);
        sprintW += (wantSprint - sprintW) * Math.min(1, dt * 5);
        if (inspectT >= 0) { inspectT += dt; if (inspectT > INSPECT_LEN || sprintW > 0.5f) inspectT = -1; }

        float dist = Mth.lerp(pt, pl.walkDistO, pl.walkDist);
        float phase = dist * 3.4f;
        arm(right, time, phase, moveW, sprintW, 0f, pl.getAttackAnim(pt));
        arm(left, time, phase + Mth.PI, moveW, sprintW, 0.22f, 0f);
    }

    /** поза одной руки (в «правой» системе); lag — задержка левой руки в осмотре */
    static void arm(Pose out, float time, float phase, float move, float sprint, float lag, float swing) {
        // дыхание и шаг
        out.copy(IDLE);
        float br = Mth.sin(time * 1.6f + lag * 3);
        out.y += 0.005f * br; out.pitch += 1.0f * br;
        float step = Mth.sin(phase);
        out.y += move * 0.012f * Math.abs(step) - move * 0.006f;
        out.yaw += move * 2.5f * step; out.pitch += move * 3f * step;
        // бег: руки работают — вперёд-вверх и назад-вниз, кулаки
        if (sprint > 0.001f) {
            tmp.copy(SPRINT);
            float s = Mth.sin(phase);
            tmp.pitch += 20 * s; tmp.y -= 0.02f * s; tmp.z -= 0.03f * s; tmp.yaw += 6 * s; tmp.roll += 15 * s;
            out.lerp(tmp, sprint);
        }
        // осмотр (F)
        if (inspectT >= 0) {
            float t = inspectT - lag;
            inspectPose(tmp2, Math.max(0, t), time);
            float env = smooth(t / 0.55f) * (1 - smooth((t - (INSPECT_LEN - 0.75f)) / 0.6f));
            out.lerp(tmp2, env);
        }
        // удар
        if (swing > 0) {
            float k = Mth.sin(swing * Mth.PI);
            out.z -= 0.08f * k; out.pitch += 12 * k; out.yaw += 10 * k; out.y -= 0.02f * k;
            out.grip += (1 - out.grip) * k; out.open *= 1 - k; out.relaxed *= 1 - k;
        }
    }

    /** ключевые кадры осмотра: поднять тыльной стороной → пошевелить пальцами → развернуть ладонями → сжать/разжать → опустить */
    static void inspectPose(Pose o, float t, float time) {
        if (t < 1.4f) {
            o.copy(RAISED);
            float w = Mth.clamp((t - 0.6f) / 0.8f, 0, 1);
            o.open = 0.6f + 0.4f * w; o.relaxed = 1 - o.open;
            o.roll += 6 * Mth.sin(time * 5) * w;                         // чуть покрутить, рассматривая
        } else if (t < 2.2f) {
            o.copy(RAISED).lerp(PALMS, smooth((t - 1.4f) / 0.8f));
        } else if (t < 3.1f) {
            float k = Mth.sin(Mth.clamp((t - 2.2f) / 0.9f, 0, 1) * Mth.PI);   // сжать и разжать
            o.copy(PALMS).lerp(FIST, k);
        } else {
            o.copy(PALMS).lerp(RAISED, smooth((t - 3.1f) / 0.6f));
        }
    }

    static float smooth(float x) { x = Mth.clamp(x, 0, 1); return x * x * (3 - 2 * x); }
}
