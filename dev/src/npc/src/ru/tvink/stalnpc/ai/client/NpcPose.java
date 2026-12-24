package ru.tvink.stalnpc.ai.client;

import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/**
 * Поза НПС: скелет с коленями и локтями, считается из состояния (что делает) и движения (куда и как быстро идёт).
 * Чистая математика без классов игры — поэтому её можно посмотреть картинкой (dev/src/npc/preview).
 *
 * Пространство — как у модели игрока: пиксели, y вниз, лицо к −z, x+ — левый бок. Шея в (0,0,0), пол на y = 24.
 *  • все состояния — плавные веса, поэтому любая поза перетекает в любую;
 *  • ноги: фаза шага = пройденный путь / длина шага (подошвы не скользят), таз опускается так, чтобы нижняя нога стояла на полу;
 *  • руки: оружие ставится в нужное место, кисти приезжают на рукоятку и цевьё (двухзвенный IK).
 */
public final class NpcPose {
    public static final int RELAX = 0, READY = 1, AIM = 2, RELOAD = 3, HEAL = 4, SURRENDER = 5, SIT = 6, PANIC = 7, THROW = 8, LOOT = 9;
    public static final int F_LIMP = 1, F_HUNCH = 2, F_LEAN_L = 4, F_LEAN_R = 8, F_BLIND = 16, F_LISTEN = 32, F_KNEEL = 64;

    // ---- вход ----
    public int state, flags;
    public boolean crouch, gun, pistol, item;
    public float headYaw, headPitch;            // радианы, относительно тела
    public float moveYaw, speed;                // куда идёт относительно тела (рад), блоков/тик
    public boolean longGun;                     // длинный ствол (снайперка, ружьё, пулемёт): в патруле опущен меньше, чтобы не скрёб землю
    public float support = 8;                   // сколько пикселей от рукоятки до цевья
    public float attack;                        // удар рукой 0..1
    public float reloadLen = 2.5f;
    public int seed;
    public boolean air;                         // в воздухе
    public float vy;                            // вертикальная скорость, блоков/тик

    // ---- размеры скелета: коробочная модель или человек (Body из stalface) ----
    private float tl = 12, sx = 5, sy = 2, lx = 1.9f, l1 = 6, l2 = 6;
    public float elbow = ELBOW, palm = HAND, knee = KNEE; private float foot = 1.7f;
    /** во сколько раз пушка меньше, чтобы к росту человека относилась как настоящая (модели пака — 29,3 точки на метр, человек — 17,7) */
    public float gs = 1;
    /** пропорции человека: ноги и руки длиннее, плечи у́же */
    public void human(boolean h) { if (h) { tl = 11.2f; sx = 4.9f; sy = 1.7f; lx = 1.95f; l1 = 7.4f; l2 = 7.2f; elbow = 4.9f; palm = 10.7f; knee = 7.4f; foot = 2.3f; gs = 0.604f; } else { tl = 12; sx = 5; sy = 2; lx = 1.9f; l1 = l2 = 6; elbow = ELBOW; palm = HAND; knee = KNEE; foot = 1.7f; gs = 1; } }
    public float turn;                          // на сколько корпус повернулся за кадр (рад): стоя — переступает, на бегу — кренится
    public boolean shells, pump, bolt;          // патроны по одному, помпа, ручной затвор
    public float dead = -1;                     // секунд с момента гибели (−1 — жив): колени подломились, обмяк
    public boolean idle;                        // жесты на посту — только НПС (игроку их не навязывать)
    public int force;                           // превью: показать жест № force

    // ---- выход: 0 голова, 1 тело, 2 правая рука, 3 левая, 4 правая нога, 5 левая ----
    public final float[][] bone = new float[6][6];      // x y z xRot yRot zRot
    public final float[] bend = new float[Man.EXT];     // сгиб локтя (вперёд) / колена (назад), рад; дальше — таз, стопы и кисти человека (Man)
    public boolean own;                                 // своё тело от первого лица: спокойная стойка, грудь прямо под глазами
    public float prone;                                 // лёжа 0…1 (человек)
    public Matrix4f lay;                                // если рисовальщик сам кладёт модель набок — чем это отменить (точки модели)
    public String gunId;                                // ид пушки пака — по нему хват (Holds)
    private final Man man = new Man(this);
    public final Matrix4f gunM = new Matrix4f();        // оружие: рукоятка в начале, ствол к −z
    public static final float KNEE = 6f, ELBOW = 4.5f, HAND = 9f;

    // ---- плавные веса ----
    float wAim, wReady, wCr, wHide, wReload, wHeal, wSur, wSit, wPanic, wThrow, wBlind, hunch, lean, limp, wGun, wListen, wLoot, wKneel;
    float feetYaw, stepW, stepPh, stillT, accF, bank, shT = 9;                    // ступни отстают от корпуса; разгон и крен; время с выстрела
    int gest; float gT, gLen, gWait = -1, gW;                           // жесты на посту: 1 осмотр оружия, 2 маска, 3 лямка, 4 шея, 5 часы; у костра 6 греет руки, 7 дремлет, 8 ест
    private java.util.Random rnd;
    private boolean stepping;
    float wAir, land, vyS; boolean wasAir;
    float spd, mvYaw, phase, kick, hurt, age, stT, hy, hp;
    private int prevState = -1;
    private boolean fresh = true;

    public void shot() { kick = Math.min(1.6f, kick + 1f); shT = 0; }
    public void hit() { hurt = 1f; }

    private static float clamp(float v, float a, float b) { return v < a ? a : Math.min(v, b); }
    private static float lerp(float a, float b, float t) { return a + (b - a) * t; }
    private static float smooth(float a, float b, float v) { float t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
    private static float sin(float a) { return (float) Math.sin(a); }
    private static float cos(float a) { return (float) Math.cos(a); }
    private static float rad(float d) { return (float) Math.toRadians(d); }
    private static float wrap(float a) { while (a > Math.PI) a -= 2 * (float) Math.PI; while (a < -Math.PI) a += 2 * (float) Math.PI; return a; }

    private float go(float cur, float to, float rate, float dt) { return fresh ? to : cur + (to - cur) * (1 - (float) Math.exp(-rate * dt)); }

    /** dt — секунд с прошлого кадра */
    public void update(float dt) {
        if (dt > 1) fresh = true;
        dt = clamp(dt, 0, 0.25f);
        age += dt;
        if (state != prevState) { stT = 0; prevState = state; } else stT += dt;
        boolean moving = speed > 0.02f;
        wGun = go(wGun, gun ? 1 : 0, 9, dt);
        wAim = go(wAim, state == AIM ? 1 : 0, 9, dt);
        wReady = go(wReady, state == READY || state == PANIC ? 1 : 0, 6, dt);
        wCr = go(wCr, crouch ? 1 : 0, 8, dt);
        wHide = go(wHide, crouch && state != AIM && !moving && (flags & (F_LISTEN | F_KNEEL)) == 0 && state != LOOT ? 1 : 0, 6, dt);
        wReload = go(wReload, state == RELOAD ? 1 : 0, 9, dt);
        wHeal = go(wHeal, state == HEAL ? 1 : 0, 6, dt);
        wSur = go(wSur, state == SURRENDER ? 1 : 0, 5, dt);
        wSit = go(wSit, state == SIT && !moving ? 1 : 0, 4, dt);
        wPanic = go(wPanic, state == PANIC ? 1 : 0, 6, dt);
        wThrow = go(wThrow, state == THROW ? 1 : 0, 12, dt);
        wBlind = go(wBlind, (flags & F_BLIND) != 0 ? 1 : 0, 10, dt);
        wLoot = go(wLoot, state == LOOT ? 1 : 0, 6, dt);
        wListen = go(wListen, (flags & F_LISTEN) != 0 ? 1 : 0, 5, dt);
        hunch = go(hunch, (flags & F_HUNCH) != 0 ? 1 : 0, 6, dt);
        lean = go(lean, (flags & F_LEAN_L) != 0 ? 1 : (flags & F_LEAN_R) != 0 ? -1 : 0, 7, dt);
        limp = go(limp, (flags & F_LIMP) != 0 ? 1 : 0, 4, dt);
        wAir = go(wAir, air ? 1 : 0, air ? 11 : 16, dt); if (wasAir && !air) land = clamp(-vyS * 2.4f, 0.12f, 1); wasAir = air; if (air) vyS = go(vyS, vy, 20, dt); land *= (float) Math.exp(-7.5f * dt);
        float back = Math.abs(wrap(moveYaw)) > 1.75f ? -1 : 1;                         // пятится — шаги в обратную сторону
        accF = go(accF, clamp(((moving ? speed : 0) - spd) / 0.16f, -1, 1) * back, 9, dt);  // рывок — наклон вперёд, торможение — откинулся
        spd = go(spd, moving ? speed : 0, 10, dt);
        bank = go(bank, moving && dt > 0 ? clamp(turn / dt / 4f, -1, 1) : 0, 6, dt);
        feet(moving, dt);
        gestures(moving, dt);
        shT += dt;
        float my = back < 0 ? wrap(moveYaw + (float) Math.PI) : wrap(moveYaw);
        mvYaw = go(mvYaw, moving ? clamp(my, -1f, 1f) : 0, 8, dt);
        hy = go(hy, headYaw, 25, dt); hp = go(hp, headPitch, 25, dt);
        float run = run();
        float stride = lerp(1.35f, 3.0f, run) * lerp(1, 0.68f, wCr);
        phase += back * spd * 20 * dt / stride * (1 - 0.8f * wAir);
        phase -= (float) Math.floor(phase);
        kick *= (float) Math.exp(-13 * dt); hurt *= (float) Math.exp(-7 * dt);
        fresh = false;
        if (gs < 1) man.update(dt, moving); else { bend[6] = 0; solve(); }
    }

    /** стоит и поворачивается: ступни на месте, пока корпус не довернётся на 35°, потом переступает */
    private void feet(boolean moving, float dt) {
        if (moving) { feetYaw = go(feetYaw, 0, 9, dt); stepping = false; stillT = 0; }
        else {
            stillT = Math.abs(turn) > 0.004f ? 0 : stillT + dt;
            feetYaw = clamp(feetYaw - turn, -1.1f, 1.1f);
            if (Math.abs(feetYaw) > 0.6f || (Math.abs(feetYaw) > 0.14f && stillT > 0.7f)) stepping = true;
            if (stepping) {
                feetYaw -= Math.signum(feetYaw) * Math.min(Math.abs(feetYaw), (2.6f + Math.abs(feetYaw) * 3) * dt);
                if (Math.abs(feetYaw) < 0.03f) stepping = false;
            }
        }
        turn = 0;
        stepW = go(stepW, stepping ? 1 : 0, 12, dt);
        stepPh = stepW < 0.03f ? 0 : stepPh + dt * 2.1f;
    }

    /** спокоен — время от времени делает что-то человеческое */
    private void gestures(boolean moving, float dt) {
        boolean calm = idle && !moving && gun && ((state == RELAX && !crouch && stepW < 0.1f) || state == SIT);
        if (rnd == null) { rnd = new java.util.Random(seed * 31L + 7); gWait = 1.5f + rnd.nextFloat() * 6; }
        if (force > 0) { gest = force; gLen = 99; gT += dt; gW = go(gW, 1, 6, dt); return; }
        if (!calm || (gest > 5) != (state == SIT)) { gW = go(gW, 0, 9, dt); gT += dt; if (gW < 0.02f) { gest = 0; gW = 0; } if (calm) return; gWait = Math.max(gWait, 1.5f); return; }
        if (gest == 0) {
            if ((gWait -= dt) > 0) return;
            gest = state == SIT ? 6 + rnd.nextInt(3) : pistol ? 2 + rnd.nextInt(4) : 1 + rnd.nextInt(5);
            gT = 0; gLen = gest == 6 ? 4 + rnd.nextFloat() * 4 : gest == 7 ? 6 + rnd.nextFloat() * 5 : gest == 8 ? 5 : gest == 1 ? 3.6f : gest == 5 ? 3 : 2.3f;
        }
        gT += dt;
        gW = go(gW, gT < gLen - 0.35f ? 1 : 0, gT < gLen - 0.35f ? 6 : 8, dt);
        if (gT > gLen + 0.4f) { gest = 0; gW = 0; gWait = (state == SIT ? 2 : 5) + rnd.nextFloat() * 9; }
    }
    float gest(int g) { return ge(g); }
    private float ge(int g) { return gest == g ? gW * gW * (3 - 2 * gW) : 0; }

    private float run() { return smooth(0.15f, 0.25f, spd) * (1 - wCr * 0.8f); }

    private final Matrix4f head = new Matrix4f(), body = new Matrix4f(), tmp = new Matrix4f();

    private void solve() {
        float walk = clamp(spd / 0.05f, 0, 1), still = 1 - walk, run = run(), idle = age * 1.3f + seed % 7;
        float tau = 2 * (float) Math.PI;
        float rifle = wGun * (pistol ? 0 : 1);
        // ================================================================== ноги
        float[] th = new float[2], kn = new float[2], sp = new float[2];
        float ext = 0;
        for (int i = 0; i < 2; i++) {                                            // 0 — правая, 1 — левая
            float u = phase + i * 0.5f, s = cos(tau * u), sw = Math.max(0, -sin(tau * u));
            float a = i == 0 ? 1 - 0.55f * limp : 1;
            float wth = 25 * s * a + 3, wkn = 7 + 46 * sw * a, rth = 38 * s * a + 13, rkn = 20 + 84 * sw * a;
            float sth = lerp(i == 0 ? 1 : -2, i == 0 ? -11 : 15, wAim), skn = lerp(4, i == 0 ? 9 : 17, wAim);
            float t = lerp(sth, lerp(wth, rth, run), walk), k = lerp(skn, lerp(wkn, rkn, run), walk);
            // присел: на колене (целится) / на корточках за укрытием / идёт пригнувшись
            float kt = i == 0 ? 6 : 84, kk = i == 0 ? 96 : 86, qt = i == 0 ? 74 : 112, qk = i == 0 ? 142 : 138;
            float ct = lerp(lerp(kt, qt, wHide), 47 + 19 * s * a, walk), ck = lerp(lerp(kk, qk, wHide), 76 + 30 * sw * a, walk);
            float su = stepW * still * Math.max(0, sin(tau * (stepPh + i * 0.5f)));          // переступает на месте
            t += 20 * su; k += 42 * su;
            t = lerp(t, ct, wCr); k = lerp(k, ck, wCr);
            if (dead >= 0) {                                                             // подкосились, потом вытянулся, одна нога согнута
                boolean bent = (seed + i & 1) == 0;
                float dw = smooth(0, 0.22f, dead), lie = smooth(0.4f, 0.8f, dead);
                t = lerp(t, lerp(52, bent ? 30 : 6, lie), dw); k = lerp(k, lerp(96, bent ? 52 : 9, lie), dw);
            }
            t = lerp(t, i == 0 ? 108 : 122, wSit); k = lerp(k, i == 0 ? 96 : 118, wSit);
            // прыжок: одна нога подобрана, другая тянется вниз; приземление — пружинит в коленях
            float up = clamp(0.5f + vyS * 1.6f, 0, 1); t = lerp(t, i == 0 ? lerp(12, 44, up) : lerp(2, -10, up), wAir); k = lerp(k, i == 0 ? lerp(22, 70, up) : lerp(12, 32, up), wAir); t += 34 * land * (1 - wCr); k += 62 * land * (1 - wCr);
            th[i] = rad(t); kn[i] = rad(k);
            sp[i] = rad(lerp(lerp(2.5f, 5, wAim), lerp(5, 13, wHide), wCr) * lerp(1, 0.4f, walk) + 9 * wSit);
            float sh = kn[i] - th[i], c1 = l1 * cos(th[i]);
            ext = Math.max(ext, Math.max(c1 + (foot + .3f) * smooth(55, 90, k), c1 + l2 * cos(sh) + foot * Math.abs(sin(sh))));
        }
        float bob = run * 0.9f * Math.abs(sin(tau * phase)) - limp * walk * 0.8f * Math.max(0, cos(tau * phase));
        ext = Math.max(ext, 2.2f) + bob;
        float hipX = lean * 1.6f * (1 - walk) + 0.25f * sin(idle * 0.35f) * still * (1 - wCr), hipZ = 2.2f * wCr * still + 2.5f * wSit;
        // ================================================================== корпус
        float gait = cos(tau * phase) * walk;
        float pitch = 2 + 2.5f * walk + 11 * run + 13 * hunch * (0.4f + 0.6f * walk) + 5 * wAim + 9 * wPanic
                + wCr * lerp(lerp(9, 24, wHide), 20, walk) + 6 * wSit + 10 * wHeal + 0.9f * sin(idle) + 5 * wListen + 8 * accF * (1 - wSit) + 16 * wLoot + 5 * ge(7) + 3 * ge(6) - 6 * wSur - hurt * 9 + 16 * land + 6 * wAir;
        float ty = 6 * gait * lerp(1, 1.7f, run) + wAim * (rifle * 27 + 4) + 7 * wReady * rifle * still + 10 * hurt * ((seed & 1) == 0 ? 1 : -1);
        float dw = dead < 0 ? 0 : smooth(0, 0.3f, dead), lie = dead < 0 ? 0 : smooth(0.4f, 0.8f, dead);
        pitch = lerp(pitch, lerp(14, -3, lie), dw);
        float thr = wThrow * throwYaw();
        ty += thr;
        float yaw = rad(ty) + hy * lerp(0.3f, 0.55f, wAim) * (1 - 0.4f * walk);
        float roll = rad(lean * -15 + 1.2f * sin(idle * 0.35f) * still + limp * walk * 5 * cos(tau * phase) - 2 * gait * (1 - run) + 9 * bank * walk * (0.4f + 0.6f * run) + 5 * ge(3) * sin(gT * 7) * 0.5f);
        body.identity().translate(hipX, 24 - ext, hipZ).rotateY(yaw).rotateZ(roll).rotateX(rad(pitch)).translate(0, -tl, 0);
        put(1, body);
        // ================================================================== голова
        Vector3f neck = body.transformPosition(new Vector3f(0, 0, 0));
        float cheek = wAim * rifle;
        float hx = 20 * ge(1) + 17 * ge(5) + 12 * wLoot + ge(7) * (20 + 5 * sin(gT * 1.1f)) + 6 * ge(2) + 5 * ge(8), hyw = -11 * ge(1) - 6 * ge(5) + ge(4) * 22 * sin(gT * 3.2f), hr = ge(4) * 16 * cos(gT * 3.2f);   // жесты
        tmp.identity().translate(neck).rotateY(hy + rad(-3 * cheek + hyw)).rotateX(hp + rad(hx + 4 * cheek + 7 * wPanic + 14 * wHeal + 8 * wHide * 0 + hurt * 10)).rotateZ(roll * 0.4f + rad(-9 * cheek + hr));
        head.set(tmp);
        if (dw > 0) tmp.rotateZ(rad(((seed & 2) == 0 ? 22 : -22) * dw)).rotateX(rad(lerp(16, -8, lie) * dw)).rotateY(rad(((seed & 4) == 0 ? 25 : -20) * lie));
        put(0, tmp);
        // ================================================================== ноги: на место
        float hipYaw = mvYaw * walk + (yaw * 0.35f + feetYaw) * still;
        for (int i = 0; i < 2; i++) {
            float sg = i == 0 ? -1 : 1;
            Vector3f h = new Vector3f(sg * lx, 0, 0).rotateY(hipYaw * 0.6f).add(hipX, 24 - ext, hipZ);
            tmp.identity().translate(h).rotateY(hipYaw + rad(-sg * lerp(5, 12, wHide * wCr)) ).rotateZ(-sg * sp[i] * 1f).rotateX(-th[i]);
            put(4 + i, tmp);
            bend[4 + i] = kn[i];
        }
        arms(walk, run, still, gait, neck, idle);
    }

    // =================================================================== смерть
    /** падение и лежащее тело: t — секунд с момента смерти, r — номер существа (как упадёт). Пол — y = 24. */
    public void die(float t, int r) {
        float[] q = new float[12]; int h = r * 31 + 17; for (int i = 0; i < q.length; i++) { h = h * 1103515245 + 12345; q[i] = (h >>> 16 & 1023) / 1023f; }
        int kind = q[0] < 0.42f ? 0 : q[0] < 0.74f ? 1 : 2;                              // 0 навзничь, 1 ничком, 2 на бок
        float side = q[1] < 0.5f ? -1 : 1, leg = l1 + l2, slow = kind == 1 ? 1.15f : 1, u = t / slow;
        float buckle = smooth(0, 0.28f, u) * (1 - smooth(0.42f, 0.8f, u)), f = clamp((u - 0.14f) / 0.62f, 0, 1); f = f * f * (1.6f - 0.6f * f);
        float th = rad(90 * f - 7 * sin((float) Math.PI * clamp((u - 0.78f) / 0.22f, 0, 1)) * (kind == 2 ? 0.5f : 1)), done = smooth(0.35f, 1.0f, u), loose = smooth(0, 0.35f, u);
        float down = Math.max(2.3f, leg * cos(th * 0.92f) * (1 - (kind == 1 ? 0.42f : 0.28f) * buckle)), out = leg * 0.55f * sin(th);
        Matrix4f p = new Matrix4f().rotateY((q[2] - 0.5f) * 0.9f * done).translate(kind == 2 ? side * out : 0, 24 - down, kind == 0 ? out : kind == 1 ? -out * 0.7f : 0);
        if (kind == 0) p.rotateX(-th); else if (kind == 1) p.rotateX(th); else p.rotateZ(side * th).rotateY(side * rad(lerp(0, 25 + 25 * q[3], done)));
        body.set(p).rotateX(rad((kind == 1 ? 24 : -8) * buckle)).rotateZ(rad((q[4] - 0.5f) * 14 * done)).translate(0, -tl, 0);
        put(1, body); Vector3f neck = body.transformPosition(new Vector3f(0, 0, 0)); Quaternionf bq0 = body.getUnnormalizedRotation(new Quaternionf());
        tmp.identity().translate(neck).rotate(bq0).rotateY(rad(kind == 1 ? side * (55 + 25 * q[5]) : (q[5] - 0.5f) * 110) * done).rotateX(rad(kind == 1 ? -14 : 8) * done + rad(22 * sin((float) Math.PI * clamp(u / 0.8f, 0, 1)) * (kind == 1 ? 1 : -1)));
        put(0, tmp);
        for (int i = 0; i < 2; i++) {
            float sg = i == 0 ? -1 : 1, a = q[6 + i], b = q[8 + i], fl = sin((float) Math.PI * clamp(u / 0.9f, 0, 1));
            tmp.set(p).translate(sg * lx, 0, 0).rotateX(rad(-(kind == 1 ? 10 : 34) * buckle)).rotateZ(-sg * rad(lerp(3, 4 + 20 * b, done))).rotateY(-sg * rad(lerp(5, 40 + 30 * a, done))); put(4 + i, tmp); bend[4 + i] = rad(lerp(4, (i == 0) == (q[10] < 0.5f) ? 20 + 75 * a : 8 + 14 * b, done) + 78 * buckle);
            tmp.set(body).translate(sg * sx, sy, 0).rotateX(rad(-(kind == 1 ? 70 : 45) * fl * (1 - done * 0.6f)) * loose).rotateZ(-sg * rad(lerp(5, 22 + 95 * a, done))).rotateY(sg * rad(lerp(0, kind == 1 ? 80 : -80, done))); put(2 + i, tmp); bend[2 + i] = rad(lerp(25, 12 + 70 * b, done));
        }
        rest(rad(lerp(5, kind == 1 ? 48 : 26, done)), .22f, null);
        // оружие выпадает из рук и ложится на бок рядом
        float g = clamp(u / 0.6f, 0, 1); gp.set(-1.6f, 7f, -5.4f).lerp(new Vector3f(-7.5f - 5 * q[10], 23.5f, (kind == 0 ? 6 : -5) * q[11] - 1), g); gp.y = 7 + 16.5f * g * g;
        gq.identity().rotateY(rad(-20)).rotateX(rad(30)).slerp(new Quaternionf().rotateY((q[11] - 0.5f) * 5).rotateZ((float) Math.PI / 2), smooth(0, 1, g)); gunM.identity().translate(gp).rotate(gq).scale(gs);
    }

    static final int EXT = Man.EXT;
    /** поза задана костями и сгибами (падение, ползком) — дополнить её: таз с грудью, стопы вытянуты на foot рад, кисти свободны и сжаты на curl; out — куда ещё записать */
    void rest(float foot, float curl, float[] out) {
        bend[6] = 1; System.arraycopy(bone[1], 0, bend, 7, 6); for (int i = 13; i < EXT; i++) bend[i] = 0; bend[13] = bend[14] = foot; for (int i = 0; i < 2; i++) man.free(i, curl); if (out != null) System.arraycopy(bend, 6, out, 6, EXT - 6);
    }
    /** кисть i — по предплечью, без оружия */
    void restHand(int i, float curl, float[] out) { man.free(i, curl); for (int k = 17 + i * 7; k < 24 + i * 7; k++) out[k] = bend[k]; for (int k : new int[]{31, 33, 35, 37}) out[k + i] = bend[k + i]; }

    private float throwYaw() { return stT < 0.4f ? -30 * smooth(0, 0.3f, stT) : lerp(-30, 32, smooth(0.4f, 0.55f, stT)) * (1 - smooth(0.6f, 0.8f, stT)); }

    // ---- оружие: положение, пиксели, и поворот (рыскание, наклон ствола вниз, крен), градусы ----
    private final Vector3f gp = new Vector3f();
    private final Quaternionf gq = new Quaternionf(), q2 = new Quaternionf(), bq = new Quaternionf();
    private void mix(float w, Matrix4f f, float x, float y, float z, float yaw, float down, float roll) {
        if (w < 0.001f) return;
        Vector3f p = f.transformPosition(new Vector3f(x, y, z));
        f.getUnnormalizedRotation(bq);
        q2.set(bq).rotateY(rad(yaw)).rotateX(rad(down)).rotateZ(rad(roll));
        gp.lerp(p, w); gq.slerp(q2, w);
    }

    private void arms(float walk, float run, float still, float gait, Vector3f neck, float idle) {
        Vector3f sr = body.transformPosition(new Vector3f(-sx, sy, 0)), sl = body.transformPosition(new Vector3f(sx, sy, 0));
        float sway = gait * 1.1f;
        // ---- без оружия: руки в противоход ногам
        float amp = lerp(24, 48, run) * walk;
        float el = rad(lerp(12, 78, run) + 6 * walk);
        Matrix4f fr = new Matrix4f(body).translate(-sx, sy, 0).rotateZ(rad(4 + 16 * wAir)).rotateX(rad(amp * cos((float) Math.PI * 2 * phase) + 2 * sin(idle)) - (run * 0.3f));
        Matrix4f fl = new Matrix4f(body).translate(sx, sy, 0).rotateZ(rad(-4 - 16 * wAir)).rotateX(rad(-amp * cos((float) Math.PI * 2 * phase) - 2 * sin(idle)) - (run * 0.3f));
        if (attack > 0) { float a = sin(attack * (float) Math.PI); fr.rotateX(-rad(80) * a).rotateZ(rad(-15) * a); }
        if (item && !gun) { fr.rotateX(rad(-22)); }
        Vector3f hr0 = hand(fr, el), hl0 = hand(fl, el);

        // ---- с оружием
        boolean wg = wGun > 0.01f;
        Vector3f tr = new Vector3f(hr0), tl = new Vector3f(hl0);
        gunM.identity();
        if (wg) {
            Matrix4f B = body;
            Matrix4f A = new Matrix4f().translate(neck).rotateY(hy).rotateX(hp);
            gp.set(0); gq.identity();
            float pi = pistol ? 1 : 0;
            // патруль: ствол вниз-влево перед собой, приклад у плеча
            if (pistol) mix(1, B, -0.8f + sway * 0.3f, 8.2f, -4.6f, -14, 58, 0);
            else mix(1, B, -0.7f + sway * 0.35f, 6.4f + 0.25f * sin(idle), -4.7f, longGun ? -38 + sway * 2 : -30 + sway * 2, longGun ? 31 : 46, 8);
            // настороже: ствол чуть опущен, готов вскинуть
            if (pistol) mix(wReady, B, -0.6f, 5.6f, -6.2f, -6, 32, 0);
            else mix(wReady, B, -1.4f + sway * 0.3f, 4.0f, -5.4f, -13, 25, 5);
            // бег: оружие наискось у груди
            float wr = run * (1 - wAim * 0.65f) * (1 - wReload) * (1 - wThrow);
            if (pistol) mix(wr, B, -1.6f + sway, 5.6f, -5.6f, -30, 12, 0);
            else mix(wr, B, -1.3f + sway, 6.4f - Math.abs(gait) * 0.5f, -4.8f, -56, -20 + sway * 2, 14);
            // за укрытием: оружие у груди стволом вверх
            mix(wHide * wCr, B, pistol ? -0.6f : -1.9f, 5.4f, -4.9f, -8, -52, 0);
            // сидит у костра: оружие на коленях
            mix(wSit, B, -1.5f, 8.6f, -5.6f, -74, 6, 0);
            // осматривает оружие; обыскивает тело — оружие в опущенной правой руке
            mix(ge(1), B, -2.4f, 4.4f, -6.2f, -64, -6 + 4 * sin(gT * 2), 26 + 22 * sin(gT * 1.7f));
            mix(wLoot, B, -3.6f, 7.4f, -4.4f, -58, -26, 10);
            // целится: приклад в плече, глаз на линии прицела
            float aw = wAim;
            if (pistol) mix(aw, A, -0.5f, -0.9f, -7.6f, 0, 0, 0);
            else mix(aw, A, -1.9f, -0.7f, -5.3f, 0, 0, 0);
            // очередь не глядя: оружие над головой
            mix(wBlind * aw, A, -1.5f, -7.5f, -5f, 0, 6, 12);
            mix(wReload, B, -2.3f, 3.6f, -5.6f, -14, -14, 24 * (1 - pi));
            mix(wThrow, B, -2.6f, 5.2f, -5.0f, -16, 18, 8);
            mix(wHeal, B, -2.8f, 6.8f, -5.2f, -62, -22, 30);
            mix(wSur, B, -8.2f, -5.6f, -1.5f, 0, -78, 0);
            if (dead >= 0) mix(smooth(0.05f, 0.45f, dead), B, -8.2f, 8.4f, 1.2f, 0, 86, 84);          // выронил: лежит у правой руки
            // отдача
            Vector3f bk = new Vector3f(0, -0.15f, 0.9f * kick).rotate(gq);
            gp.add(bk); gq.rotateX(rad(-2.6f * kick));
            gunM.identity().translate(gp).rotate(gq).scale(gs);
            tr.lerp(pistol ? gunM.transformPosition(new Vector3f(0, 1.3f, 1.7f)) : gp, wGun);   // пистолет торчит из кулака, а не тонет в перчатке
            // левая кисть — на цевьё, но не дальше, чем достаёт рука
            float s = pistol ? 0.4f : support;
            Vector3f g = new Vector3f();
            for (int k = 0; k < 14; k++) { grip(g, s); if (g.distance(sl) < palm + 1.7f || s < 1.2f) break; s -= 0.5f; }
            tl.lerp(g, wGun);
            if (pump) { float d = smooth(0.16f, 0.3f, shT) * (1 - smooth(0.36f, 0.52f, shT)); if (d > 0) tl.lerp(gunM.transformPosition(new Vector3f(0.5f, -0.1f, -s + 2.6f)), d * wGun); }   // передёрнул помпу
            if (bolt && shT < 1.3f) {                                                       // правая — на затвор: поднял, назад, вперёд
                float w = smooth(0.2f, 0.38f, shT) * (1 - smooth(1.0f, 1.2f, shT)), bk0 = smooth(0.42f, 0.58f, shT) * (1 - smooth(0.68f, 0.86f, shT));
                tr.lerp(gunM.transformPosition(new Vector3f(-1.5f, -1.2f, -0.6f + 2.8f * bk0)), w * wGun);
            }
            // левая рука: маска, лямка, часы; у костра — к огню, ко рту
            if (gW > 0.01f && gest > 1 && gest != 4 && gest != 7) {
                float r = sin(gT * 9), c = gT * 1.3f % 1, hs = gs < 1 ? 0.62f : 1;           // у человека голова меньше коробки
                Vector3f o = switch (gest) {
                    case 2 -> head.transformPosition(new Vector3f((1.9f + 0.4f * r) * hs, -1.6f + 0.5f * r, -5.4f * hs));
                    case 3 -> B.transformPosition(new Vector3f(-1.8f, 3.0f + 0.7f * r, -3.6f));
                    case 5 -> B.transformPosition(new Vector3f(0.8f, 3.4f, -6.8f));
                    case 6 -> B.transformPosition(new Vector3f(3.0f + 0.5f * sin(gT * 2.3f), 4.6f, -8.6f + 0.4f * sin(gT * 3.1f)));
                    default -> B.transformPosition(new Vector3f(2.4f, 7f, -5.5f)).lerp(head.transformPosition(new Vector3f(0.8f, -1.2f, -5.6f * hs)), smooth(0.1f, 0.4f, c) * (1 - smooth(0.6f, 0.9f, c)));
                };
                tl.lerp(o, ge(gest));
            }
            if (wLoot > 0.01f) tl.lerp(new Vector3f(1.5f + 2.2f * cos(age * 3.1f), 21.5f + 1.3f * sin(age * 5.3f), -8.5f + 1.6f * sin(age * 2.3f)), wLoot);
            // перезарядка: левая — к магазину, в разгрузку, обратно, к затвору
            if (wReload > 0.01f) {
                Vector3f mag = gunM.transformPosition(new Vector3f(0.4f, pistol ? 2.6f : 2.9f, pistol ? 0.4f : -2.6f)), pouch = B.transformPosition(new Vector3f(4.2f, 10.5f, -3.6f)),
                        bolt = gunM.transformPosition(new Vector3f(0.6f, -1.3f, -1.2f));
                if (shells) {                                                               // по одному: из подсумка в приёмник
                    float c = stT / 0.62f % 1;
                    tl.lerp(new Vector3f(pouch).lerp(gunM.transformPosition(new Vector3f(0.4f, 1.2f, -3.0f)), smooth(0.05f, 0.42f, c) * (1 - smooth(0.6f, 0.95f, c))), wReload);
                } else tl.lerp(path(clamp(stT / reloadLen, 0, 1), g, mag, pouch, bolt), wReload);
            }
            // перевязка: наматывает бинт на правое предплечье
            if (wHeal > 0.01f) {
                float c = age * 7;
                Vector3f mid = new Vector3f(sr).lerp(gp, 0.72f).add(2.0f * cos(c), 1.7f * sin(c), -1.2f);
                tl.lerp(mid, wHeal);
            }
            if (wThrow > 0.01f) {
                Vector3f up = B.transformPosition(new Vector3f(8.2f, -5.5f, 3.2f)), fw = B.transformPosition(new Vector3f(3.5f, -2.5f, -9.5f)), t;
                if (stT < 0.4f) t = new Vector3f(g).lerp(up, smooth(0, 0.3f, stT)); else t = new Vector3f(up).lerp(fw, smooth(0.4f, 0.52f, stT)).lerp(g, smooth(0.6f, 0.85f, stT));
                tl.lerp(t, wThrow);
            }
        }
        if (dead >= 0) { float l = smooth(0.02f, 0.4f, dead); tl.lerp(body.transformPosition(new Vector3f(9.5f, (seed & 1) == 0 ? 7.5f : 2.5f, 0.8f)), l); tr.lerp(body.transformPosition(new Vector3f(-8.4f, 7.6f, 0.9f)), l); }
        if (wSur > 0.01f) { tl.lerp(body.transformPosition(new Vector3f(8.4f, -5.4f, -1.5f)), wSur); if (!gun) tr.lerp(body.transformPosition(new Vector3f(-8.4f, -5.4f, -1.5f)), wSur); }
        if (wHeal > 0.01f && !gun) { tr.lerp(body.transformPosition(new Vector3f(-2f, 7f, -6f)), wHeal); tl.lerp(body.transformPosition(new Vector3f(0.5f + 1.5f * cos(age * 7), 6f + 1.5f * sin(age * 7), -6.5f)), wHeal); }

        float free = 1 - Math.max(dead >= 0 ? 1 : wGun, Math.max(wSur, wHeal));
        if (free > 0.99f) { put(2, fr); bend[2] = el; put(3, fl); bend[3] = el; return; }
        // локти: вниз и наружу; при прицеливании правый — вниз, левый — под оружие
        Vector3f pr = body.transformDirection(new Vector3f(-0.75f + 0.25f * wAim, 1, 0.45f)), pl = body.transformDirection(new Vector3f(0.55f - 0.3f * wAim, 1, 0.25f));
        if (wSur > 0.5f) { pr = body.transformDirection(new Vector3f(-1, 0.6f, 0.1f)); pl = body.transformDirection(new Vector3f(1, 0.6f, 0.1f)); }
        if (wThrow > 0.5f) pl = body.transformDirection(new Vector3f(1, 0.1f, 0.4f));
        ik(2, sr, tr, pr); ik(3, sl, tl, pl);
    }

    private void grip(Vector3f out, float s) { gunM.transformPosition(out.set(0.5f, pistol ? 1.6f : -0.3f, pistol ? 1.3f - s : -s)); }

    private Vector3f path(float t, Vector3f g, Vector3f mag, Vector3f pouch, Vector3f bolt) {
        Vector3f[] p = { g, mag, mag, pouch, pouch, mag, mag, bolt, bolt, g };
        float[] k = { 0, 0.14f, 0.2f, 0.36f, 0.42f, 0.6f, 0.68f, 0.78f, 0.86f, 1f };
        for (int i = 1; i < k.length; i++) if (t <= k[i]) return new Vector3f(p[i - 1]).lerp(p[i], smooth(k[i - 1], k[i], t));
        return new Vector3f(g);
    }

    private Vector3f hand(Matrix4f arm, float el) { return new Matrix4f(arm).translate(0, elbow, 0).rotateX(-el).transformPosition(new Vector3f(0, palm - elbow, 0)); }

    /** плечо S, кисть T, куда смотрит локоть — в поворот плеча и сгиб локтя */
    private void ik(int b, Vector3f s0, Vector3f t, Vector3f pole) {
        Vector3f s = new Vector3f(s0), d = new Vector3f(t).sub(s);
        float len = d.length();
        if (len < 1e-3f) return;
        d.div(len);
        if (len > palm - 0.25f) { float add = Math.min(len - (palm - 0.25f), 1.8f); s.fma(add, d); len -= add; }   // плечо подаётся вперёд
        len = clamp(len, 1.2f, palm - 0.05f);
        float l1 = elbow, l2 = palm - elbow;
        float a = (float) Math.acos(clamp((l1 * l1 + len * len - l2 * l2) / (2 * l1 * len), -1, 1));
        float be = (float) Math.PI - (float) Math.acos(clamp((l1 * l1 + l2 * l2 - len * len) / (2 * l1 * l2), -1, 1));
        Vector3f p = new Vector3f(pole).fma(-pole.dot(d), d);
        if (p.lengthSquared() < 1e-4f) p.set(0, 0, 1).fma(-d.z, d);
        p.normalize();
        Vector3f y = new Vector3f(d).mul(cos(a)).fma(sin(a), p).normalize();
        Vector3f f = new Vector3f(d).mul(sin(a)).fma(-cos(a), p);              // куда гнётся предплечье, поперёк плеча
        f.fma(-f.dot(y), y).normalize();
        Vector3f z = new Vector3f(f).negate(), x = new Vector3f(y).cross(z).normalize();
        Matrix3f m = new Matrix3f(x, y, z);
        Vector3f e = m.getEulerAnglesZYX(new Vector3f());
        set(b, s, e); bend[b] = be;
    }

    private void put(int b, Matrix4f m) {
        Vector3f p = m.getTranslation(new Vector3f()), e = m.get3x3(new Matrix3f()).getEulerAnglesZYX(new Vector3f());
        set(b, p, e);
    }
    static void put(float[] o, Matrix4f m) { set(o, m.getTranslation(new Vector3f()), m.get3x3(new Matrix3f()).getEulerAnglesZYX(new Vector3f())); }
    static void set(float[] o, Vector3f p, Vector3f e) { o[0] = p.x; o[1] = p.y; o[2] = p.z; o[3] = e.x; o[4] = e.y; o[5] = e.z; }
    private void set(int b, Vector3f p, Vector3f e) { float[] o = bone[b]; o[0] = p.x; o[1] = p.y; o[2] = p.z; o[3] = e.x; o[4] = e.y; o[5] = e.z; }

    /** матрица кости, пиксели (как ModelPart.translateAndRotate) */
    public Matrix4f matrix(int b) { float[] o = bone[b]; return new Matrix4f().translate(o[0], o[1], o[2]).rotate(new Quaternionf().rotationZYX(o[5], o[4], o[3])); }
    /** матрица кисти, пиксели: ось y — вдоль предплечья, начало — у локтя */
    public Matrix4f forearm(int b) { return matrix(b).translate(0, elbow, 0).rotateX(-bend[b]); }

    // =================================================================== сгиб сетки
    private static final float BAND = 1.3f;
    /** согнуть точку и нормаль конечности (локальные координаты кости, пиксели; v: x y z nx ny nz): b — 2,3 рука; 4,5 нога */
    public static void bendPoint(int b, float bend, float[] v, int o) {
        boolean arm = b < 4;
        float j = arm ? ELBOW : KNEE, w = clamp((v[o + 1] - j + BAND) / (2 * BAND), 0, 1);
        if (w <= 0) return;
        float a = (arm ? -bend : bend) * w, c = cos(a), s = sin(a);
        float yy = v[o + 1] - j, zz = v[o + 2];
        v[o + 1] = j + yy * c - zz * s; v[o + 2] = yy * s + zz * c;
        float ny = v[o + 4], nz = v[o + 5];
        v[o + 4] = ny * c - nz * s; v[o + 5] = ny * s + nz * c;
    }

    /**
     * Нарезать четырёхугольники конечности по высоте у сустава (иначе грань от бедра до стопы сгибается «мылом»).
     * q — по 8 чисел на вершину (x y z в блоках, нормаль, u v), 4 вершины на грань (треугольник — четвёртая повторяет третью).
     */
    public static float[] split(int b, float[] q) {
        float j = b < 4 ? ELBOW : KNEE;
        java.util.ArrayList<float[]> cur = new java.util.ArrayList<>();
        for (int i = 0; i + 32 <= q.length; i += 32) { float[] f = new float[32]; System.arraycopy(q, i, f, 0, 32); cur.add(f); }
        for (float y : new float[] { j - BAND, j - BAND * 0.4f, j + BAND * 0.4f, j + BAND }) {
            java.util.ArrayList<float[]> next = new java.util.ArrayList<>();
            for (float[] f : cur) cut(f, y / 16f, next);
            cur = next;
        }
        float[] r = new float[cur.size() * 32];
        for (int i = 0; i < cur.size(); i++) System.arraycopy(cur.get(i), 0, r, i * 32, 32);
        return r;
    }
    private static void cut(float[] f, float y, java.util.List<float[]> out) {
        boolean up = false, dn = false;
        for (int i = 0; i < 4; i++) { if (f[i * 8 + 1] < y - 1e-4f) up = true; if (f[i * 8 + 1] > y + 1e-4f) dn = true; }
        if (!up || !dn) { out.add(f); return; }
        for (int side = 0; side < 2; side++) {
            java.util.ArrayList<float[]> p = new java.util.ArrayList<>();
            for (int i = 0; i < 4; i++) {
                float[] a = java.util.Arrays.copyOfRange(f, i * 8, i * 8 + 8), c = java.util.Arrays.copyOfRange(f, (i + 1) % 4 * 8, (i + 1) % 4 * 8 + 8);
                boolean ia = side == 0 ? a[1] <= y : a[1] >= y, ic = side == 0 ? c[1] <= y : c[1] >= y;
                if (ia) p.add(a);
                if (ia != ic) { float t = (y - a[1]) / (c[1] - a[1]); float[] m = new float[8]; for (int k = 0; k < 8; k++) m[k] = a[k] + (c[k] - a[k]) * t; p.add(m); }
            }
            for (int i = 1; i + 1 < p.size(); i += 2) {
                float[] r = new float[32], l = i + 2 < p.size() ? p.get(i + 2) : p.get(i + 1);
                System.arraycopy(p.get(0), 0, r, 0, 8); System.arraycopy(p.get(i), 0, r, 8, 8); System.arraycopy(p.get(i + 1), 0, r, 16, 8); System.arraycopy(l, 0, r, 24, 8);
                out.add(r);
            }
        }
    }
}
