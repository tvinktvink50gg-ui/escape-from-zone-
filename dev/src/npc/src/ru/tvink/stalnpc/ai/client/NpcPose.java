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
    public float gs = .85f;
    public boolean box = true;                          // коробочная модель (не человек stalface)
    /** пропорции человека: ноги и руки длиннее, плечи у́же */
    public void human(boolean h) { if (h) { tl = 11.2f; sx = 4.9f; sy = 1.7f; lx = 1.95f; l1 = 7.4f; l2 = 7.2f; elbow = 4.9f; palm = 10.7f; knee = 7.4f; foot = 2.3f; gs = 0.604f; box = false; } else { tl = 12; sx = 5; sy = 2; lx = 1.9f; l1 = l2 = 6; elbow = ELBOW; palm = HAND; knee = KNEE; foot = 1.7f; gs = .85f; box = true; } }
    public float turn;                          // на сколько корпус повернулся за кадр (рад): стоя — переступает, на бегу — кренится
    public boolean shells, pump, bolt;          // патроны по одному, помпа, ручной затвор
    public float dead = -1;                     // секунд с момента гибели (−1 — жив): колени подломились, обмяк
    public float wall; public boolean wallDown;          // ствол упёрся бы в блок (0…1): поднять к плечу или, если низкий потолок, опустить
    public float squeeze;                       // стреляет, а ствол задевает угол (0…1): прижать оружие к себе
    public final Matrix4f freeM = new Matrix4f();        // где было бы оружие без стен (NpcAnim проверяет лучами)
    public boolean idle;                        // жесты: НПС на посту, игрок — если давно стоит и ничего не делает
    public boolean climb, eat;                  // лезет по лестнице; ест или пьёт (предмет у рта)
    public int force;                           // превью: показать жест № force

    // ---- выход: 0 голова, 1 тело, 2 правая рука, 3 левая, 4 правая нога, 5 левая ----
    public final float[][] bone = new float[6][6];      // x y z xRot yRot zRot
    public final float[] bend = new float[Man.EXT];     // сгиб локтя (вперёд) / колена (назад), рад; дальше — таз, стопы и кисти человека (Man)
    public boolean own;                                 // своё тело от первого лица: спокойная стойка, грудь прямо под глазами
    public float leanIn;                                // игрок выглядывает: −1 вправо … 1 влево (ход считает мод stallean)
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
    private boolean stepping, leanWas;
    float wWall, wClimb, wEat, climbPh; private float wDown, wSq;
    float wAir, land, vyS; boolean wasAir;
    float spd, kick, hurt, age, stT, hy, hp;
    float vX, vZ, dX, dZ, accS, tRate, lagY, hurtT = 9, landA, landT = 9, reT = 9, reL = 2.5f, thT = 9; private boolean inRe, inTh;   // ход: вправо и вперёд; рывок вбок; отставание оружия; часы движений
    private int prevState = -1;
    private boolean fresh = true;

    public void shot() { kick = Math.min(1.6f, kick + 1f); shT = 0; }
    public void hit() { hurtT = 0; }

    private static float clamp(float v, float a, float b) { return v < a ? a : Math.min(v, b); }
    private static float lerp(float a, float b, float t) { return a + (b - a) * t; }
    private static float smooth(float a, float b, float v) { float t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
    private static float sin(float a) { return (float) Math.sin(a); }
    private static float cos(float a) { return (float) Math.cos(a); }
    private static float rad(float d) { return (float) Math.toRadians(d); }
    private static float wrap(float a) { while (a > Math.PI) a -= 2 * (float) Math.PI; while (a < -Math.PI) a += 2 * (float) Math.PI; return a; }

    /** критически затухающая пружина: разгоняется и тормозит плавно (простое «приближение» трогалось с места мгновенно — отсюда рывки). Скорости — vel[id] */
    private final float[] vel = new float[44];
    float sp(int id, float cur, float to, float rate, float dt) {
        if (fresh) { vel[id] = 0; return to; }
        float w = rate * 1.9f, x = cur - to, k = (vel[id] + w * x) * dt, e = (float) Math.exp(-w * dt);
        vel[id] = (vel[id] - w * k) * e; return to + (x + k) * e;
    }
    /** толчок: плавно нарастает и гаснет, t — секунд с начала, k — резкость */
    private static float bump(float t, float k) { return t < 0 ? 0 : k * t * (float) Math.exp(1 - k * t); }
    private float go(float cur, float to, float rate, float dt) { return fresh ? to : cur + (to - cur) * (1 - (float) Math.exp(-rate * dt)); }

    /** dt — секунд с прошлого кадра */
    public void update(float dt) {
        if (dt > 1) fresh = true;
        dt = clamp(dt, 0, 0.25f); dtc = dt;
        age += dt;
        if (state != prevState) { stT = 0; prevState = state; } else stT += dt;
        boolean moving = speed > 0.02f;
        wGun = sp(1, wGun, gun ? 1 : 0, 9, dt);
        wAim = sp(2, wAim, state == AIM ? 1 : 0, 9, dt);
        wReady = sp(3, wReady, state == READY || state == PANIC ? 1 : 0, 6, dt);
        wCr = sp(4, wCr, crouch ? 1 : 0, 8, dt);
        wHide = sp(5, wHide, crouch && state != AIM && !moving && (flags & (F_LISTEN | F_KNEEL)) == 0 && state != LOOT ? 1 : 0, 6, dt);
        wReload = sp(6, wReload, state == RELOAD ? 1 : 0, 9, dt);
        wHeal = sp(7, wHeal, state == HEAL ? 1 : 0, 6, dt);
        wSur = sp(8, wSur, state == SURRENDER ? 1 : 0, 5, dt);
        wSit = sp(9, wSit, state == SIT && !moving ? 1 : 0, 4, dt);
        wPanic = sp(10, wPanic, state == PANIC ? 1 : 0, 6, dt);
        wThrow = sp(11, wThrow, state == THROW ? 1 : 0, 10, dt);
        wBlind = sp(12, wBlind, (flags & F_BLIND) != 0 ? 1 : 0, 10, dt);
        wLoot = sp(13, wLoot, state == LOOT ? 1 : 0, 6, dt);
        wListen = sp(14, wListen, (flags & F_LISTEN) != 0 ? 1 : 0, 5, dt);
        hunch = sp(15, hunch, (flags & F_HUNCH) != 0 ? 1 : 0, 6, dt);
        lean = sp(16, lean, (flags & F_LEAN_L) != 0 ? 1 : (flags & F_LEAN_R) != 0 ? -1 : 0, 7, dt); if (leanIn != 0 || leanWas) { lean = leanIn; leanWas = leanIn != 0; vel[16] = 0; }
        wWall = sp(38, wWall, wall, wall > wWall ? 13 : 5, dt); wDown = sp(39, wDown, wallDown ? 1 : 0, 6, dt); wSq = sp(40, wSq, squeeze, 9, dt);
        wClimb = sp(41, wClimb, climb ? 1 : 0, 9, dt); wEat = sp(42, wEat, eat ? 1 : 0, 8, dt); if (climb) { climbPh += vy * 20 * dt / 1.25f; climbPh -= (float) Math.floor(climbPh); }
        limp = sp(17, limp, (flags & F_LIMP) != 0 ? 1 : 0, 4, dt);
        wAir = sp(18, wAir, air ? 1 : 0, box ? air ? 11 : 16 : air ? 9 : 10, dt); if (wasAir && !air) { landA = clamp(-vyS * 2.4f, 0.12f, 1); landT = 0; } wasAir = air; if (air) vyS = sp(19, vyS, vy, 14, dt); landT += dt; land = landA * bump(landT, box ? 13 : 9);
        // скорость сглаживается вектором: при смене направления ноги проходят через «почти стоит», а не перескакивают
        float V = moving ? speed : 0; vX = sp(20, vX, V * sin(moveYaw), 9, dt); vZ = sp(21, vZ, V * cos(moveYaw), 9, dt); if (own) { vX = V * sin(moveYaw); vZ = V * cos(moveYaw); }
        float was = spd; spd = (float) Math.sqrt(vX * vX + vZ * vZ); float dm = Math.max(spd, 0.035f); dX = vX / dm; dZ = vZ / dm;
        accF = sp(22, accF, dt > 0 ? clamp((V * cos(moveYaw) - vZ) / 0.13f, -1, 1) : 0, 7, dt);  // рывок — наклон вперёд, торможение — откинулся
        accS = sp(23, accS, dt > 0 ? clamp((V * sin(moveYaw) - vX) / 0.13f, -1, 1) : 0, 7, dt);  // то же вбок
        float rate = dt > 0 ? clamp(turn / dt, -9, 9) : 0; tRate = sp(24, tRate, rate, 9, dt);
        bank = sp(25, bank, moving ? clamp(rate / 4f, -1, 1) : 0, 6, dt);
        lagY = sp(26, lagY, clamp(-tRate * 0.045f, -0.24f, 0.24f) * (1 - 0.6f * wAim), 7, dt);   // оружие и руки чуть отстают от корпуса
        feet(moving, dt);
        gestures(moving, dt);
        shT += dt;
        // время броска, перезарядки идёт дальше и после смены состояния — рука доделывает движение, а не прыгает в начало
        if (state == RELOAD && !inRe) reT = 0; else reT += dt; inRe = state == RELOAD; if (inRe) reL = Math.max(0.3f, reloadLen);
        if (state == THROW && !inTh) thT = 0; else thT += dt; inTh = state == THROW;
        hy = sp(27, hy, headYaw, own ? 40 : 15, dt); hp = sp(28, hp, headPitch, own ? 40 : 15, dt);
        kick *= (float) Math.exp(-13 * dt); hurtT += dt; hurt = bump(hurtT, 13);
        boolean f0 = fresh; fresh = false;
        man.update(dt, moving);
        if (box) { fresh = f0; bend[6] = 0; arms(man.walk, man.runW, 1 - man.walk, man.sw, bone0(), age * 1.3f + seed % 7); fresh = false; }
    }

    /** стоит и поворачивается: ступни на месте, пока корпус не довернётся на 35°, потом переступает */
    private void feet(boolean moving, float dt) {
        if (moving) { feetYaw = sp(30, feetYaw, 0, 7, dt); stepping = false; stillT = 0; }
        else {
            stillT = Math.abs(turn) > 0.004f ? 0 : stillT + dt;
            feetYaw = clamp(feetYaw - turn, -1.1f, 1.1f);
            if (Math.abs(feetYaw) > 0.6f || (Math.abs(feetYaw) > 0.14f && stillT > 0.7f)) stepping = true;
            if (stepping) {
                feetYaw -= Math.signum(feetYaw) * Math.min(Math.abs(feetYaw), (2.6f + Math.abs(feetYaw) * 3) * dt * stepW);
                if (Math.abs(feetYaw) < 0.03f) stepping = false;
            }
        }
        turn = 0;
        stepW = sp(29, stepW, stepping ? 1 : 0, 9, dt);
        stepPh = stepW < 0.03f ? 0 : stepPh + dt * 2.1f;
    }

    /** спокоен — время от времени делает что-то человеческое */
    private static final int[] BARE = {2, 4, 5, 9, 9, 10, 10, 11};   // пустые руки: утереть лицо, размять шею, часы, скрестить руки, руки на поясе, почесать затылок
    private void gestures(boolean moving, float dt) {
        boolean bare = !gun && !box, calm = idle && !moving && !air && !climb && !eat && prone < .01f && attack <= 0 && (gun || bare && !item && state != SIT) && ((state == RELAX && !crouch && stepW < 0.1f) || state == SIT);
        if (rnd == null) { rnd = new java.util.Random(seed * 31L + 7); gWait = 1.5f + rnd.nextFloat() * 6; }
        if (force > 0) { gest = force; gLen = 99; gT += dt; gW = sp(31, gW, 1, 5, dt); return; }
        if (!calm || (gest > 5 && gest < 9) != (state == SIT)) { gW = sp(31, gW, 0, 7, dt); gT += dt; if (gW < 0.02f) { gest = 0; gW = 0; } if (calm) return; gWait = Math.max(gWait, 1.5f); return; }
        if (gest == 0) {
            if ((gWait -= dt) > 0) return;
            gest = state == SIT ? 6 + rnd.nextInt(3) : bare ? BARE[rnd.nextInt(BARE.length)] : pistol ? 2 + rnd.nextInt(4) : 1 + rnd.nextInt(5);
            gT = 0; gLen = gest == 6 ? 4 + rnd.nextFloat() * 4 : gest == 7 ? 6 + rnd.nextFloat() * 5 : gest == 8 ? 5 : gest == 9 || gest == 10 ? 7 + rnd.nextFloat() * 8 : gest == 11 ? 3.2f : gest == 1 ? 3.6f : gest == 5 ? 3 : 2.3f;
        }
        gT += dt;
        gW = sp(31, gW, gT < gLen - 0.45f ? 1 : 0, gT < gLen - 0.45f ? 5 : 7, dt);
        if (gT > gLen + 0.5f) { gest = 0; gW = 0; vel[31] = 0; gWait = (state == SIT ? 2 : 5) + rnd.nextFloat() * 9; }
    }
    float gest(int g) { return ge(g); }
    private float ge(int g) { return gest == g ? gW * gW * (3 - 2 * gW) : 0; }

    final Matrix4f head = new Matrix4f(), body = new Matrix4f(), tmp = new Matrix4f();
    private Vector3f bone0() { return body.transformPosition(new Vector3f(0, 0, 0)); }

    // =================================================================== смерть
    /** падение и лежащее тело: t — секунд с момента смерти, r — номер существа (как упадёт). Пол — y = 24. */
    public void die(float t, int r) {
        if (dieT < 0 || t < dieT) { snap = !fresh; if (snap) { for (int i = 0; i < 6; i++) System.arraycopy(bone[i], 0, from[i], 0, 6); System.arraycopy(bend, 0, fromB, 0, EXT); fromG.set(gunM); snap = bend[6] > 0 && t < .3f; } } dieT = t;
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
        if (!box) for (int i = 0; i < 4; i++) man.onFloor(i);
        rest(rad(lerp(5, kind == 1 ? 48 : 26, done)), .22f, null);
        // оружие выпадает из рук и ложится на бок рядом
        float g = clamp(u / 0.6f, 0, 1); gp.set(-1.6f, 7f, -5.4f).lerp(new Vector3f(-7.5f - 5 * q[10], 23.5f, (kind == 0 ? 6 : -5) * q[11] - 1), g); gp.y = 7 + 16.5f * g * g;
        gq.identity().rotateY(rad(-20)).rotateX(rad(30)).slerp(new Quaternionf().rotateY((q[11] - 0.5f) * 5).rotateZ((float) Math.PI / 2), smooth(0, 1, g)); gunM.identity().translate(gp).rotate(gq).scale(gs);
        if (snap) blendFrom(smooth(0, 0.34f, t));
    }
    private boolean snap; private float dieT = -1; private final float[][] from = new float[6][6]; private final float[] fromB = new float[Man.EXT]; private final Matrix4f fromG = new Matrix4f();
    private static Quaternionf q(float[] o, int i) { return new Quaternionf().rotationZYX(o[i + 2], o[i + 1], o[i]); }
    private static void e(Quaternionf q, float[] o, int i) { Vector3f v = q.normalize().get(new Matrix3f()).getEulerAnglesZYX(new Vector3f()); o[i] = v.x; o[i + 1] = v.y; o[i + 2] = v.z; }
    /** поза = смесь запомненной (0) и нынешней (1) */
    private void blendFrom(float w) {
        if (w >= 1) return;
        for (int i = 0; i < 6; i++) { for (int k = 0; k < 3; k++) bone[i][k] = lerp(from[i][k], bone[i][k], w); e(q(from[i], 3).slerp(q(bone[i], 3), w), bone[i], 3); }
        Quaternionf pel = q(fromB, 10).slerp(q(bend, 10), w); float[] h = new float[8];
        for (int i = 0; i < 2; i++) { int o = 20 + i * 7; Quaternionf a = new Quaternionf(fromB[o], fromB[o + 1], fromB[o + 2], fromB[o + 3]).slerp(new Quaternionf(bend[o], bend[o + 1], bend[o + 2], bend[o + 3]), w).normalize(); h[i * 4] = a.x; h[i * 4 + 1] = a.y; h[i * 4 + 2] = a.z; h[i * 4 + 3] = a.w; }
        for (int i = 0; i < EXT; i++) if (i != 6) bend[i] = lerp(fromB[i], bend[i], w);
        e(pel, bend, 10); for (int i = 0; i < 2; i++) System.arraycopy(h, i * 4, bend, 20 + i * 7, 4);
        // кисть — на конце предплечья
        for (int i = 0; i < 2; i++) { Vector3f p = forearm(2 + i).transformPosition(new Vector3f(0, Man.FA, 0)); int o = 17 + i * 7; bend[o] = i == 1 ? -p.x : p.x; bend[o + 1] = p.y; bend[o + 2] = p.z; }
        Vector3f ga = fromG.getTranslation(new Vector3f()), gb = gunM.getTranslation(new Vector3f()); Quaternionf qa = fromG.getNormalizedRotation(new Quaternionf()).slerp(gunM.getNormalizedRotation(new Quaternionf()), w); gunM.identity().translate(ga.lerp(gb, w)).rotate(qa).scale(gs);
    }

    static final int EXT = Man.EXT;
    /** поза задана костями и сгибами (падение, ползком) — дополнить её: таз с грудью, стопы вытянуты на foot рад, кисти свободны и сжаты на curl; out — куда ещё записать */
    void rest(float foot, float curl, float[] out) {
        bend[6] = 1; System.arraycopy(bone[1], 0, bend, 7, 6); for (int i = 13; i < EXT; i++) bend[i] = 0; bend[13] = bend[14] = foot; for (int i = 0; i < 2; i++) man.free(i, curl); if (out != null) System.arraycopy(bend, 6, out, 6, EXT - 6);
    }
    /** кисть i — по предплечью, без оружия */
    void restHand(int i, float curl, float[] out) { man.free(i, curl); for (int k = 17 + i * 7; k < 24 + i * 7; k++) out[k] = bend[k]; for (int k : new int[]{31, 33, 35, 37}) out[k + i] = bend[k + i]; }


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

    /** где держит оружие: x y z рукоятки (от груди, при прицеливании — от шеи), рыскание, наклон ствола вниз, крен. Подобраны preview/Fit.java: оружие не заходит в тело, обе кисти достают. Стрельбу (3 настороже, 12–14) и стойку STANCE не подбирать: пользователь вернул прежние, «вынесено в сторону — неправдоподобно» */
    static final float[][] HOLD = {
        {-4.3f, 4.9f, -6.0f, -30, 46, 7}, {-3.0f, 6.3f, -7.2f, -42, 31, 8}, {-0.8f, 8.2f, -8.1f, -14, 58, 0},        // 0 патруль: автомат, длинное, пистолет
        {-1.4f, 4.0f, -5.4f, -13, 25, 5}, {-0.6f, 5.6f, -8.2f, -6, 32, 0},                                           // 3 настороже
        {-1.3f, 6.4f, -8.0f, -56, -20, 14}, {-1.6f, 5.6f, -8.1f, -30, 12, 0},                                        // 5 бег
        {-4.8f, 6.0f, -5.5f, -19, -52, 0}, {-0.6f, 5.4f, -6.7f, -8, -52, 0},                                         // 7 за укрытием
        {-5.0f, 5.5f, -6.4f, -74, -21, 0}, {-2.5f, 4.4f, -7.4f, -64, -6, 26}, {-3.9f, 7.4f, -5.8f, -58, -26, 10},      // 9 сидит, 10 осматривает, 11 обыск
        {-1.9f, -0.7f, -5.3f, 0, 0, 0}, {-0.5f, -0.9f, -7.6f, 0, 0, 0}, {-1.5f, -7.5f, -5.6f, 0, 6, 12},                // 12 целится, 13 пистолет, 14 не глядя
        {-5.7f, 5.6f, -6.5f, -14, -14, 23}, {-5.6f, 2.2f, -6.2f, -16, 21, 10}, {-2.8f, 6.8f, -7.1f, -62, -22, 30}, {-8.6f, -5.2f, -2.5f, 0, -78, 0},  // 15 перезарядка, 16 бросок, 17 лечение, 18 сдача
        {-4.9f, 5.6f, -4.6f, 0, -86, 0}, {-2.5f, 4.6f, -5.4f, 0, -80, 0}, {-3.4f, 5.4f, -5.2f, -30, 78, 6}};  // у стены: 19 стволом вверх, 20 пистолет, 21 вниз
    /** коробочная модель, стойка: разворот груди при прицеливании и настороже, сдвиг и наклон головы к прикладу, куда смотрит правый локоть (x, z) */
    static final float[] STANCE = {10, 8, 0, -9, -.5f, .45f};
    private void at(float w, Matrix4f f, int i, float x, float y, float yaw, float down, float roll) { float[] h = HOLD[i]; mix(w, f, h[0] + x, h[1] + y, h[2], h[3] + yaw, h[4] + down, h[5] + roll); }

    private void arms(float walk, float run, float still, float gait, Vector3f neck, float idle) {
        Vector3f sr = body.transformPosition(new Vector3f(-sx, sy, 0)), sl = body.transformPosition(new Vector3f(sx, sy, 0));
        float sway = gait * 1.1f;
        // ---- без оружия: руки в противоход ногам
        float amp = lerp(24, 48, run) * walk;
        float el = rad(lerp(12, 78, run) + 6 * walk);
        Matrix4f fr = new Matrix4f(body).translate(-sx, sy, 0).rotateZ(rad(4 + 16 * wAir)).rotateX(rad(amp * man.sw1 + 2 * sin(idle)) - (run * 0.3f));
        Matrix4f fl = new Matrix4f(body).translate(sx, sy, 0).rotateZ(rad(-4 - 16 * wAir)).rotateX(rad(-amp * man.sw1 - 2 * sin(idle)) - (run * 0.3f));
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
            at(1, B, pistol ? 2 : longGun ? 1 : 0, sway * 0.35f, pistol ? 0 : 0.25f * sin(idle), pistol ? 0 : sway * 2, 0, 0);
            // настороже: ствол чуть опущен, готов вскинуть
            at(wReady, B, pistol ? 4 : 3, sway * 0.3f, 0, 0, 0, 0);
            // бег: оружие наискось у груди
            float wr = run * (1 - wAim * 0.65f) * (1 - wReload) * (1 - wThrow);
            at(wr, B, pistol ? 6 : 5, sway, -Math.abs(gait) * 0.5f, 0, sway * 2, 0);
            // за укрытием: оружие у груди стволом вверх
            at(wHide * wCr, B, pistol ? 8 : 7, 0, 0, 0, 0, 0);
            // сидит у костра: оружие на коленях
            at(wSit, B, 9, 0, 0, 0, 0, 0);
            // осматривает оружие; обыскивает тело — оружие в опущенной правой руке
            at(ge(1), B, 10, 0, 0, 0, 4 * sin(gT * 2), 22 * sin(gT * 1.7f));
            at(wLoot, B, 11, 0, 0, 0, 0, 0);
            // целится: приклад в плече, глаз на линии прицела
            float aw = wAim;
            at(aw, A, pistol ? 13 : 12, 0, 0, 0, 0, 0);
            // очередь не глядя: оружие над головой
            at(wBlind * aw, A, 14, 0, 0, 0, 0, 0);
            at(wReload, B, 15, 0, 0, 0, 0, -HOLD[15][5] * pi);
            at(wThrow, B, 16, 0, 0, 0, 0, 0);
            at(wHeal, B, 17, 0, 0, 0, 0, 0);
            at(wSur, B, 18, 0, 0, 0, 0, 0); { float m = 4 * wSur * (1 - wSur); gp.add(body.transformDirection(cp.set(-2.5f, 0, -3.5f)).mul(m)); }      // руки вверх — в обход головы
            freeM.identity().translate(gp).rotate(gq).scale(gs);
            if (wSq > .001f) gp.add(gq.transform(cp.set(1.6f, .6f, 3.2f)).mul(wSq * aw));                // угол рядом — локти к себе
            float ww = wWall * (1 - wSur) * (1 - wSit) * (1 - wLoot) * (dead >= 0 ? 0 : 1); Matrix4f U = new Matrix4f().translate(neck).rotateY((float) Math.atan2(-B.m20(), B.m22()) * -1);        // у стены — прямо, как бы ни наклонился корпус
            at(ww * (1 - wDown), U, pistol ? 20 : 19, 0, 0, 0, 0, 0); at(ww * wDown, U, 21, 0, 0, 0, 0, 0);
            if (dead >= 0) mix(smooth(0.05f, 0.45f, dead), B, -8.2f, 8.4f, 1.2f, 0, 86, 84);          // выронил: лежит у правой руки
            // отдача
            Vector3f bk = new Vector3f(0, -0.15f, 0.9f * kick).rotate(gq);
            gp.add(bk); gq.rotateX(rad(-2.6f * kick)); swing(gp, gq, body.transformPosition(new Vector3f(0, 4, 0))); clear();
            gunM.identity().translate(gp).rotate(gq).scale(gs);
            tr.lerp(pistol ? gunM.transformPosition(new Vector3f(0, 1.3f, 1.7f)) : gp, wGun);   // пистолет торчит из кулака, а не тонет в перчатке
            // левая кисть — на цевьё, но не дальше, чем достаёт рука
            float s = pistol ? 0.4f : support;
            Vector3f g = new Vector3f();
            grip(g, s); if (!pistol) { s -= slide(g, gunM.transformDirection(new Vector3f(0, 0, 1)).normalize(), sl, palm + 1.6f, s - 1.2f); grip(g, s); }
            tl.lerp(g, wGun);
            if (pump) { float d = smooth(0.16f, 0.3f, shT) * (1 - smooth(0.36f, 0.52f, shT)); if (d > 0) tl.lerp(gunM.transformPosition(new Vector3f(0.5f, -0.1f, -s + 2.6f)), d * wGun); }   // передёрнул помпу
            if (bolt && shT < 1.3f) {                                                       // правая — на затвор: поднял, назад, вперёд
                float w = smooth(0.16f, 0.4f, shT) * (1 - smooth(0.95f, 1.22f, shT)), bk0 = smooth(0.42f, 0.58f, shT) * (1 - smooth(0.68f, 0.86f, shT));
                tr.lerp(gunM.transformPosition(new Vector3f(-1.5f, -1.2f, -0.6f + 2.8f * bk0)), w * wGun);
            }
            // левая рука: маска, лямка, часы; у костра — к огню, ко рту
            if (gW > 0.01f && gest > 1 && gest != 4 && gest != 7) {
                float r = sin(gT * 9), c = gT * 1.3f % 1, hs = box ? 1 : 0.62f;           // у человека голова меньше коробки
                Vector3f o = switch (gest) {
                    case 2 -> head.transformPosition(new Vector3f((1.9f + 0.4f * r) * hs, -1.6f + 0.5f * r, -5.4f * hs));
                    case 3 -> B.transformPosition(new Vector3f(-1.0f, 3.0f + 0.7f * r, -6.0f));
                    case 5 -> B.transformPosition(new Vector3f(0.8f, 3.4f, -6.8f));
                    case 6 -> B.transformPosition(new Vector3f(3.0f + 0.5f * sin(gT * 2.3f), 4.6f, -8.6f + 0.4f * sin(gT * 3.1f)));
                    default -> B.transformPosition(new Vector3f(2.4f, 7f, -5.5f)).lerp(head.transformPosition(new Vector3f(0.8f, -1.2f, -5.6f * hs)), smooth(0.1f, 0.4f, c) * (1 - smooth(0.6f, 0.9f, c)));
                };
                tl.lerp(o, ge(gest));
            }
            if (wLoot > 0.01f) tl.lerp(new Vector3f(1.5f + 2.2f * cos(age * 3.1f), 21.5f + 1.3f * sin(age * 5.3f), -8.5f + 1.6f * sin(age * 2.3f)), wLoot);
            // перезарядка: левая — к магазину, в разгрузку, обратно, к затвору
            if (wReload > 0.01f) {
                Vector3f mag = gunM.transformPosition(new Vector3f(0.4f, pistol ? 2.6f : 2.9f, pistol ? 0.4f : -2.6f)), pouch = B.transformPosition(new Vector3f(4.6f, 10.2f, -5.8f)),
                        bolt = gunM.transformPosition(new Vector3f(0.6f, -1.3f, -1.2f));
                if (shells) {                                                               // по одному: из подсумка в приёмник
                    float c = reT / 0.62f % 1;
                    tl.lerp(new Vector3f(pouch).lerp(gunM.transformPosition(new Vector3f(0.4f, 1.2f, -3.0f)), smooth(0.05f, 0.42f, c) * (1 - smooth(0.6f, 0.95f, c))), wReload);
                } else tl.lerp(path(clamp(reT / reL, 0, 1), g, mag, pouch, bolt), wReload);
            }
            // перевязка: наматывает бинт на правое предплечье
            if (wHeal > 0.01f) {
                float c = age * 7;
                Vector3f mid = new Vector3f(sr).lerp(gp, 0.72f).add(2.0f * cos(c), 1.7f * sin(c), -1.2f);
                tl.lerp(mid, wHeal);
            }
            if (wThrow > 0.01f) {
                Vector3f up = B.transformPosition(new Vector3f(8.2f, -5.5f, 3.2f)), fw = B.transformPosition(new Vector3f(3.5f, -2.5f, -9.5f)), t;
                if (thT < 0.36f) t = bez(g, B.transformPosition(new Vector3f(10.2f, 0.5f, -3.6f)), up, smooth(0, 0.36f, thT)); else t = new Vector3f(up).lerp(fw, smooth(0.36f, 0.56f, thT)).lerp(g, smooth(0.58f, 0.95f, thT));
                tl.lerp(t, wThrow);
            }
        }
        if (dead >= 0) { float l = smooth(0.02f, 0.4f, dead); tl.lerp(body.transformPosition(new Vector3f(9.5f, (seed & 1) == 0 ? 7.5f : 2.5f, 0.8f)), l); tr.lerp(body.transformPosition(new Vector3f(-8.4f, 7.6f, 0.9f)), l); }
        if (wSur > 0.01f) { tl.lerp(body.transformPosition(new Vector3f(8.8f, -5.0f, -2.2f)), wSur).add(body.transformDirection(new Vector3f(3, 0, -4)).mul(4 * wSur * (1 - wSur))); if (!gun) tr.lerp(body.transformPosition(new Vector3f(-8.4f, -5.4f, -1.5f)), wSur); }
        if (wHeal > 0.01f && !gun) { tr.lerp(body.transformPosition(new Vector3f(-2f, 7f, -6f)), wHeal); tl.lerp(body.transformPosition(new Vector3f(0.5f + 1.5f * cos(age * 7), 6f + 1.5f * sin(age * 7), -6.5f)), wHeal); }

        float free = 1 - Math.max(dead >= 0 ? 1 : wGun, Math.max(wSur, wHeal));
        if (free > 0.99f) { put(2, fr); bend[2] = el; put(3, fl); bend[3] = el; return; }
        // локти: вниз и наружу; при прицеливании правый — вниз, левый — под оружие
        Vector3f pr = body.transformDirection(new Vector3f(lerp(-0.75f, STANCE[4], wAim), 1, lerp(0.45f, STANCE[5], wAim))), pl = body.transformDirection(new Vector3f(0.55f - 0.3f * wAim, 1, 0.25f));
        if (wSur > 0.01f) { pr.lerp(body.transformDirection(new Vector3f(-1.4f, 0.8f, 0.1f)), wSur); pl.lerp(body.transformDirection(new Vector3f(1.4f, 0.8f, 0.1f)), wSur); }
        if (wThrow > 0.01f) pl.lerp(body.transformDirection(new Vector3f(1.4f, 0.1f, 0.5f)), clamp(wThrow * 2.5f, 0, 1));
        if (dead >= 0) { float l = smooth(0, 0.3f, dead); pr.lerp(body.transformDirection(new Vector3f(-1.2f, 0.2f, 0.6f)), l); pl.lerp(body.transformDirection(new Vector3f(1.2f, 0.2f, 0.6f)), l); }
        ik(2, sr, tr, pr); ik(3, sl, tl, pl);
    }

    /** рука не достаёт: на сколько сдвинуть точку w вдоль d, чтобы до s стало не дальше max (не больше cap); непрерывно */
    static float slide(Vector3f w, Vector3f d, Vector3f s, float max, float cap) {
        Vector3f v = new Vector3f(w).sub(s); float b = v.dot(d), c = v.lengthSquared() - max * max; if (c <= 0) return 0;
        float D = b * b - c, q = D > 0 ? -b - (float) Math.sqrt(D) : -b; return clamp(q, 0, Math.max(0, cap));
    }
    private final Vector3f push = new Vector3f(), want = new Vector3f(); private final Matrix4f inv = new Matrix4f(); private float dtc;
    /** оружие не входит в голову, грудь, ноги и пол: насколько вошло — настолько отодвинуть (плавно, пружиной) */
    private void clear() {
        GunShape g = GunShape.of(gunId, pistol, longGun); want.zero(); gunM.identity().translate(gp).rotate(gq).scale(gs);
        part(g, body, GunShape.CHEST, 1); part(g, head, GunShape.HEAD, 0);
        for (int i = 4; i < 6; i++) { tmp.set(matrix(i)); part(g, tmp, GunShape.THIGH, 2); tmp.translate(0, knee, 0).rotateX(bend[i]); part(g, tmp, GunShape.SHIN, 2); }
        want.mul(1 - Math.max(wAim, wReady * (1 - clamp(speed * 20 / 4, 0, 1)) * (1 - wHide * wCr)) * (1 - wReload));                                      // целится — приклад у щеки, как у настоящего стрелка: не отталкивать (решение пользователя)
        float low = 0; for (Vector3f q : g.pts) low = Math.max(low, gunM.transformPosition(cp.set(q)).y - 23.7f); want.y -= Math.max(0, low + want.y);
        push.set(sp(35, push.x, want.x, 17, dtc), sp(36, push.y, want.y, 17, dtc), sp(37, push.z, want.z, 17, dtc)); gp.add(push);
    }
    private final Vector3f cp = new Vector3f(), cd = new Vector3f();
    private void part(GunShape g, Matrix4f m, float[] b, int kind) {
        inv.set(m).invert(); cd.zero(); float best = .05f;
        for (Vector3f q : g.pts) {
            inv.transformPosition(gunM.transformPosition(cp.set(q)).add(want)); float d = GunShape.depth(b, cp); if (d <= 0) continue;
            float front = cp.z - b[4], right = cp.x - b[0], down = b[3] - cp.y;                 // куда ближе выйти: вперёд, вправо, у головы ещё вниз
            float e = kind == 2 ? front : kind == 1 ? Math.min(front, right) : Math.min(Math.min(front, right), down); if (e <= best || kind == 2 && d < .3f) continue; best = e;
            if (kind == 2 || e == front) cd.set(0, 0, -e); else if (e == right) cd.set(-e, 0, 0); else cd.set(0, e, 0);
        }
        if (kind == 2) best = Math.min(best, 3); if (cd.lengthSquared() > 0) want.add(m.transformDirection(cd.normalize(best)));
    }
    /** инерция: оружие отстаёт на повороте корпуса вокруг точки c */
    void swing(Vector3f g, Quaternionf q, Vector3f c) { if (Math.abs(lagY) < 1e-3f) return; Quaternionf l = new Quaternionf().rotationY(lagY); g.sub(c).rotate(l).add(c); q.premul(l); }

    private static Vector3f bez(Vector3f a, Vector3f b, Vector3f c, float t) { return new Vector3f(a).lerp(b, t).lerp(new Vector3f(b).lerp(c, t), t); }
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
