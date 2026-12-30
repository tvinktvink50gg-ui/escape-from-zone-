package ru.tvink.stalnpc.ai.client;

import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import static ru.tvink.stalnpc.ai.client.NpcPose.*;

/**
 * Поза человека (stalface): таз и грудь отдельно, голеностоп и носок, плечи подаются за рукой, кисти лежат на оружии по хватам пака (Holds).
 * Чистая математика; веса состояний и вход — из NpcPose. Точки модели: y вниз, лицо к −z, x+ — левый бок, шея в покое (0,0,0), пол y = 24.
 *
 * Ноги считаются от стопы: в опоре стопа едет назад ровно со скоростью тела (не скользит), перекатывается с пятки на носок, в переносе летит по дуге;
 * колено и бедро находятся сами, таз опускается ровно настолько, насколько достают ноги.
 *
 * Дополнение к bend (EXT чисел): 6 — есть ли, 7…12 — таз (место, повороты), 13…14 — стопы, 15…16 — носки, 17…23 и 24…30 — кисти (запястье, кватернион; левая — в отражённом мире),
 * 31…32 — пальцы по хвату оружия 0…1, 33…34 — сжатие свободной кисти 0…1, 35…36 — скрутка предплечий, 37…38 — скрутка плеч, 39 — спуск нажат.
 */
final class Man {
    static final int EXT = 40;
    static final float UA = 4.9f, FA = 4.6f, TH = 7.4f, SH = 5.75f, AN = 1.45f, HX = 1.95f, HY = 11.2f, SX = 4.9f, SY = 1.7f, LUM = 7.6f, HEEL = 1.0f, BALL = 2.3f, PXB = 16.57f, M = 17.72f, PI = (float) Math.PI, TAU = 2 * PI;

    private final NpcPose p; Man(NpcPose p) { this.p = p; }
    float walk, runW, sw, sw1; private float cph, cw, phase, walkW, sprint, hipYaw, vSm; private int side;
    /** коробочная модель: те же ноги и корпус в масштабе K, торс цельный (поясница — в тазу), стопа жёстко с голенью */
    private boolean box; private float K = 1, pxb = PXB, hxU = HX;
    private final Vector3f[] ank = {new Vector3f(), new Vector3f()}; private final float[] fp = new float[2], fy = new float[2], toe = new float[2];
    private final Matrix4f pelvis = new Matrix4f(), chest = new Matrix4f(), head = new Matrix4f(), tmp = new Matrix4f();
    private final Quaternionf cq = new Quaternionf(), gq = new Quaternionf(), q2 = new Quaternionf(); private final Vector3f gp = new Vector3f();
    private Holds.Gun g;

    // ------------------------------------------------------------ мелочи
    private static float cl(float v, float a, float b) { return v < a ? a : Math.min(v, b); }
    private static float mix(float a, float b, float t) { return a + (b - a) * t; }
    private static float ss(float a, float b, float v) { float t = cl((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
    private static float sin(float a) { return (float) Math.sin(a); }
    private static float cos(float a) { return (float) Math.cos(a); }
    private static float rad(float d) { return (float) Math.toRadians(d); }
    private static float wrap(float a) { while (a > PI) a -= TAU; while (a < -PI) a += TAU; return a; }
    private static float frac(float v) { return v - (float) Math.floor(v); }
    private static Vector3f v(float x, float y, float z) { return new Vector3f(x, y, z); }
    /** плавная кривая по точкам {t, v, t, v…} */
    private static float curve(float t, float... k) {
        int n = k.length / 2; if (t <= k[0]) return k[1]; for (int i = 1; i < n; i++) if (t <= k[i * 2]) {
            float t0 = k[i * 2 - 2], t1 = k[i * 2], a = k[i * 2 - 1], b = k[i * 2 + 1], h = t1 - t0, x = (t - t0) / h, m0 = i > 1 ? (b - k[i * 2 - 3]) / (t1 - k[i * 2 - 4]) : 0, m1 = i < n - 1 ? (k[i * 2 + 3] - a) / (k[i * 2 + 2] - t0) : 0;
            float x2 = x * x, x3 = x2 * x; return (2 * x3 - 3 * x2 + 1) * a + (x3 - 2 * x2 + x) * h * m0 + (-2 * x3 + 3 * x2) * b + (x3 - x2) * h * m1; }
        return k[n * 2 - 1];
    }
    /** предел с мягким упором: вверх −a, вниз b */
    private static float soft(float v, float a, float b) { float l = v < 0 ? a : b, k = Math.abs(v) / l; return Math.signum(v) * l * (k < .7f ? k : .7f + .3f * (float) Math.tanh((k - .7f) / .3f)); }
    private static final float NK = 2.1f;
    private static float herm(float x, float a, float ma, float b, float mb) { float x2 = x * x, x3 = x2 * x; return (2 * x3 - 3 * x2 + 1) * a + (x3 - 2 * x2 + x) * ma + (-2 * x3 + 3 * x2) * b + (x3 - x2) * mb; }

    // ------------------------------------------------------------ кадр
    void update(float dt, boolean moving) {
        box = p.box; K = box ? 12 / 14.6f : 1; pxb = box ? 17.07f / K : PXB; hxU = box ? 1.9f / K : HX;
        vSm = p.spd * 20; float w = ss(.12f, .95f, vSm), cr = p.wCr;
        if (walkW < .04f && w > 0) { phase = .30f + .5f * (side ^= 1); }                                                        // трогается с места: одна нога уже в опоре под телом, другая начинает шаг
        walkW = p.sp(32, walkW, w, 9, dt); walk = cl(walkW, 0, 1) * (1 - ss(0, .5f, p.prone)); cw += (w * p.prone - cw) * (1 - (float) Math.exp(-7 * dt)); cph = frac(cph + (p.dZ < -.3f ? -1 : 1) * vSm * dt / 1.35f);
        runW = cl(p.sp(33, runW, ss(2.5f, 3.7f, vSm) * (1 - .85f * cr) * (1 - .4f * p.limp), 7, dt), 0, 1); sprint = cl(p.sp(34, sprint, ss(4.6f, 5.5f, vSm) * (1 - cr), 6, dt), 0, 1);
        float stride = mix(.72f + .36f * vSm, box ? 1.45f + .38f * vSm : 1.32f + .355f * vSm, runW) * mix(1, .80f, cr) * (box ? .92f * (1 - .30f * Math.abs(p.dX) * (1 - .5f * runW)) : (1 - .30f * Math.abs(p.dX)) * (1 - .18f * Math.max(0, -p.dZ))); phase = frac(phase + vSm * dt / Math.max(.6f, stride) * (1 - .8f * p.wAir));
        solve(stride);
    }

    /** стопа i при фазе u: место голеностопа вдоль хода от таза, высота, наклон (носок вверх +, рад), сгиб носка */
    private final float[] F = new float[4];
    private void gait(float u, float stride, float cr, float limp) {
        float px = stride * pxb, Lm = mix(14.4f, 15.6f, runW) * mix(1, .82f, cr), be = Math.min(.63f, Lm / px), L = be * px, a = L * mix(.47f, .37f, runW), s, y, P;
        float strike = mix(17, mix(7, -6, sprint), runW) * (1 - .5f * cr), off = mix(-36, -50, runW) * (1 - .35f * cr);
        if (u < be) { float t = u / be; P = curve(t, 0, strike, .14f, 0, mix(.52f, .42f, runW), 0, .8f, off * .42f, 1, off); s = a - L * t; contact(s, P); F[3] = Math.max(0, -P); return; }
        float t = (u - be) / (1 - be); contact(a - L, off); float s0 = F[0], y0 = F[1]; contact(a, strike); float s1 = F[0], y1 = F[1], m = L / be * (1 - be);
        s = herm(t, s0, -m * mix(.30f, .34f, runW), s1, -m * mix(.12f, .22f, runW));
        y = mix(y0, y1, ss(0, 1, t)) + mix(mix(1.5f, 1.2f, cr), mix(4.6f, 7.2f, sprint), runW) * (1 - .4f * limp) * (box ? 1 : 1 - .45f * Math.max(Math.abs(p.dX), Math.max(0, -p.dZ)) * runW) * (float) Math.pow(Math.max(0, Math.sin(PI * Math.pow(t, .72))), 1.25);
        P = runW > .5f ? curve(t, 0, off, .22f, off - 12, .55f, -22, .85f, 4, 1, strike) : curve(t, 0, off, .2f, off - 9, .55f, -6, .82f, 12, 1, strike);
        F[0] = s; F[1] = y; F[2] = P; F[3] = Math.max(0, -off) * (1 - ss(0, .3f, t));
    }
    /** плоская стопа в s → голеностоп после поворота вокруг пятки (P > 0) или подушечки (P < 0) */
    private void contact(float s, float P) {
        float r = rad(P), c = cos(r), n = sin(r), d = P > 0 ? -HEEL : BALL; // точка опоры относительно голеностопа вдоль хода
        F[0] = s + d + (-d) * c - AN * n; F[1] = (-d) * n + AN * c; F[2] = P;
    }

    private void solve(float stride) {
        float cr = p.wCr, still = 1 - walk, u = p.prone, pw = box ? u : ss(0, .24f, u), ln = box ? 0 : p.lean * (1 - pw), sit = p.wSit, aim = p.wAim, idle = p.age * 1.25f + p.seed % 7, rifle = p.wGun * (p.pistol ? 0 : 1), kneel = cr * still, hide = p.wHide * kneel, air = p.wAir;
        if (!box) { g = p.gun ? Holds.of(p.gunId) : null; if (p.gun && g == null) g = Holds.of(p.pistol ? "usp" : "akm"); }
        // куда идёт: cd — вперёд, sd — вправо (вблизи остановки оба малы, поэтому смена направления непрерывна); dirY — насколько таз и стопы довёрнуты в сторону хода
        float cd = p.dZ, sd = p.dX, ac = Math.abs(cd), dirY = (float) Math.atan2(sd, ac + 1e-4f) * Math.min(1, (float) Math.hypot(sd, cd)) * mix(1, -1, ss(-.05f, -.55f, cd));
        // ================================================================== таз: повороты
        float g1 = cos(TAU * phase), be = Math.min(.63f, mix(14.4f, 15.6f, runW) * mix(1, .82f, cr) / (stride * pxb)), mid = cos(TAU * (phase - be / 2)), mid2 = cos(2 * TAU * (phase - be / 2));
        float shift = sin(idle * .31f) + .5f * sin(idle * .17f + 2), stance = still * (1 - kneel) * (1 - sit) * (1 - air);
        float stY = mix(mix(2, 10, p.wReady * p.wGun), 20, aim * p.wGun) * (p.pistol ? .3f : 1);
        hipYaw = rad(stY * stance + 14 * kneel * (1 - hide) - mix(5, 7, runW) * g1 * walk * cd) + dirY * mix(.45f, .62f, runW) * walk + p.feetYaw * .62f * still;
        float hipRoll = rad(mix(3.2f, 4.2f, runW) * mid * walk + 2.0f * shift * stance * (1 - aim) + 7 * p.bank * walk * (.3f + .7f * runW) + p.limp * walk * 4 * g1);
        float hipPitch = rad(2 * walk + 5 * runW + 5 * sprint + 9 * cr * walk + 8 * kneel * (1 - hide) - 10 * sit + 6 * hide + 4 * p.accF + 4 * p.wReady * p.wGun * still * (1 - cr));
        // ================================================================== стопы: стоит — на местах, идёт — по шагам
        float wide = mix(1.25f, .62f, runW) + .5f * cr;
        for (int i = 0; i < 2; i++) {
            float sg = i == 0 ? -1 : 1, limp = i == 0 ? p.limp : 0;
            // стоит; в стойку встаёт шагами: сначала правая, потом левая
            float am = i == 0 ? ss(0, .55f, aim) : ss(.45f, 1, aim), rd = i == 0 ? ss(0, .6f, p.wReady) : ss(.4f, 1, p.wReady), gu = p.wGun, up1 = 4 * Math.max(am * (1 - am), rd * (1 - rd)) * still * (1 - cr);
            float x = sg * mix(mix(2.25f, 2.55f, rd), 2.75f, am), z = i == 0 ? mix(mix(.7f, 2.0f, rd * gu), 3.3f, am * gu) : mix(mix(-.8f, -2.0f, rd * gu), -3.4f, am * gu), y = AN + .9f * up1, yaw = i == 0 ? rad(mix(12, 32, am)) : rad(mix(-9, 4, am)), P = -9 * up1, T = 0;
            // с колена: правое колено на земле; за укрытием сидит на пятке
            float kz = i == 0 ? mix(5.6f, 2.2f, hide) : mix(-5.4f, -5.9f, hide), ky = i == 0 ? mix(2.35f, 2.6f, hide) : AN, kP = i == 0 ? -72 : 0;
            float kl = 4 * kneel * (1 - kneel) * (1 - sit); x = mix(x, i == 0 ? -2.3f : 2.7f, kneel); z = mix(z, kz, kneel); y = mix(y, ky, kneel) + (i == 0 ? 1.5f : .8f) * kl; P = mix(P, kP, kneel); T = mix(T, i == 0 ? 62 : 0, kneel); yaw = mix(yaw, i == 0 ? .05f : -.1f, kneel);
            x = mix(x, i == 0 ? -2.6f : 3.0f, sit); z = mix(z, i == 0 ? -6.6f : -8.4f, sit); y = mix(y, AN, sit) + 4 * sit * (1 - sit) * 1.1f; P = mix(P, i == 0 ? 0 : 6, sit); yaw = mix(yaw, i == 0 ? .25f : -.35f, sit);
            // переступает на месте вслед за корпусом
            float su = p.stepW * still * Math.max(0, sin(TAU * (p.stepPh + i * .5f))); float cf = cos(p.feetYaw), sf = sin(p.feetYaw), X = x * cf + z * sf, Z = -x * sf + z * cf; x = X; z = Z; yaw += p.feetYaw; y += 1.7f * su * (1 - sit); P -= 16 * su;
            // идёт
            if (walk > .001f) {
                gait(frac(phase + (i == 0 ? 0 : .5f)), stride, cr, limp); float s = F[0] * (1 - .35f * limp), lift = 4 * walk * still, side = sg * mix(wide, 1.9f, 1 - ac) ;
                float wx = -sd * s + side, wz = -cd * s - sg * wide * sd * .5f; float k = walk; x = mix(x, wx, k); z = mix(z, wz, k); y = mix(y, F[1], k) + .5f * lift * (i == 0 ? ss(.2f, .8f, frac(phase)) : 1 - ss(.2f, .8f, frac(phase))); P = mix(P, F[2] * (cd > 0 ? .35f + .65f * cd : .35f + .85f * cd), k); T = mix(T, F[3], k); yaw = mix(yaw, dirY * mix(.55f, .72f, runW) - sg * rad(5) * (1 - runW), k);
            }
            // в воздухе: одна подобрана, другая тянется вниз
            float up = cl(.5f + p.vyS * 1.6f, 0, 1); x = mix(x, sg * 2.0f, air); z = mix(z, i == 0 ? mix(-1.2f, -3.4f, up) : mix(-.4f, 3.2f, up), air); y = mix(y, i == 0 ? mix(2.6f, 5.6f, up) : mix(1.9f, 3.4f, up), air); P = mix(P, i == 0 ? mix(4, -14, up) : mix(-8, -46, up), air); yaw = mix(yaw, 0, air);
            if (box && p.dead >= 0) { boolean bent = (p.seed + i & 1) == 0; float dw = ss(0, .25f, p.dead), lie = ss(.35f, .8f, p.dead); x = mix(x, sg * mix(2.2f, 2.9f, lie), dw); z = mix(z, mix(-1.5f, bent ? -3.4f : 0, lie), dw); y = mix(y, mix(AN, bent ? 3.6f : 1.6f, lie), dw); P = mix(P, 0, dw); yaw = mix(yaw, -sg * .2f, dw); }
            if (ln != 0) { float k = Math.max(0, sg * ln) * still; x += sg * 1.9f * k * (1 - kneel * .7f); yaw -= sg * .22f * k; }   // выглядывает: опорная нога шагнула в сторону
            // лестница: ступни по очереди на перекладинах
            float lc = p.wClimb, st = rung(i); x = mix(x, sg * 1.75f, lc); z = mix(z, -2.5f, lc); y = mix(y, .6f + 4.4f * st, lc); P = mix(P, 4, lc); T = mix(T, 0, lc); yaw = mix(yaw, -sg * .10f, lc);
            // лёжа: ноги вытянуты назад, ползком — колено подтягивается сбоку
            if (pw > 0) {
                float dr = draw(i), t = i == 0 ? u : u - .02f, rise = Math.max(0, sin(PI * cl(i == 0 ? (u - .03f) / .17f : (u - .24f) / .20f, 0, 1))) * (i == 0 ? 1.1f : 1.9f) + .7f * sin(PI * cl((u - .5f) / .4f, 0, 1));
                float px = sg * mix(2.3f, 2.3f + 1.1f * aim + 1.5f * dr, ss(.6f, 1, u)), pz = i == 0 ? curve(t, 0, 3.4f, .20f, 5.6f, .46f, 6.0f, .74f, 12.6f, 1, 17.9f) : curve(t, 0, -3.6f, .22f, -4.9f, .46f, 5.4f, .74f, 12.2f, 1, 17.9f), py = i == 0 ? mix(2.35f, 1.5f, ss(.4f, .9f, u)) : curve(t, 0, AN, .22f, AN, .44f, 2.3f, 1, 1.5f), back = i == 0 ? 1 : ss(.28f, .42f, u);
                x = mix(x, px, pw); z = mix(z, pz - 4.6f * dr, pw); y = mix(y, py + rise, pw); P = mix(P, -72 * back, pw); T = mix(T, 62 * back * (1 - ss(.62f, .9f, u)), pw); yaw = mix(yaw, 0, pw);
            }
            ank[i].set(x, y, z); fp[i] = rad(P); toe[i] = rad(T); fy[i] = yaw;
        }
        // ================================================================== высота таза: сколько достают ноги
        float up2 = box ? .42f : 0, h = mix(mix(14.28f, 13.95f, p.wReady * p.wGun), 13.45f, aim) + up2 * .6f; h = mix(h, mix(8.35f, 5.4f, hide), kneel); h = mix(h, mix(13.95f + up2 * 1.4f, (box ? 13.5f : 13.35f) + up2, runW) - 3.1f * cr + mix(.36f, -(box ? mix(.62f, .85f, sprint) : mix(.46f, .58f, sprint)), runW) * mid2, walk); h = mix(h, 2.7f, sit); h = mix(h, 14.2f, air); h -= 4.2f * p.land * (1 - cr); h -= .9f * p.accF * p.accF * walk * runW; h += .10f * sin(idle) * stance;
        h = mix(h, box ? 2.45f : curve(u, 0, 9.0f, .22f, 8.4f, .46f, 7.1f, .74f, 4.5f, .93f, 2.35f, 1, 2.45f), pw); if (box && p.dead >= 0) h = mix(h, mix(10.2f, 14.4f, ss(.35f, .8f, p.dead)), ss(0, .25f, p.dead));
        float hz = .55f * kneel + 1.7f * hide + 2.4f * sit - .25f * walk, hx = -mix(.55f, .22f, runW) * mid * walk + .55f * shift * stance * (1 - aim) + (box ? p.lean * 1.3f * still : ln * mix(1.0f, mix(3.3f, 1.7f, kneel), still)) - p.limp * .5f * walk * g1;
        h = mix(h, 14.0f, p.wClimb); hz = mix(hz, -.1f, p.wClimb); hx = mix(hx, .5f * sin(TAU * p.climbPh), p.wClimb);
        hz = mix(hz, box ? 5.2f : curve(u, 0, .5f, .22f, .7f, .46f, .3f, .74f, 2.9f, 1, 5.2f), pw); hx = mix(hx, .35f * sin(TAU * cph) * cw, pw);
        for (int pass = 0; pass < 2; pass++) for (int i = 0; i < 2; i++) { float sg = i == 0 ? -1 : 1; Vector3f s = v(sg * hxU, 0, 0).rotateZ(hipRoll).rotateY(hipYaw); float dx = ank[i].x - hx - s.x, dz = ank[i].z - hz - s.z, r2 = (TH + SH - .07f) * (TH + SH - .07f) - dx * dx - dz * dz, mx = (float) Math.sqrt(Math.max(4, r2)) + ank[i].y + s.y, e = h - mx; if (e > -.25f) h -= e < .25f ? (e + .25f) * (e + .25f) : e; }
        hipPitch = mix(hipPitch, rad(box ? 90 : curve(u, 0, 10, .22f, 20, .46f, 66, .74f, 85, 1, 90)), pw); hipRoll = mix(hipRoll, rad(4) * sin(TAU * cph) * cw, pw); hipYaw = mix(hipYaw, rad(5) * sin(TAU * cph) * cw, pw);
        pelvis.identity().translate(hx * K, 24 - h * K, hz * K).rotateY(hipYaw).rotateZ(hipRoll).rotateX(hipPitch).translate(0, box ? -12 : -HY, 0);
        // ================================================================== грудь
        float throwY = p.wThrow * (p.thT < .36f ? -26 * ss(0, .36f, p.thT) : mix(-26, 30, ss(.36f, .58f, p.thT)) * (1 - ss(.6f, 1.0f, p.thT)));
        float pitch = 1.5f + 1.5f * walk + 5.5f * runW + 8 * sprint + 10 * p.hunch * (.4f + .6f * walk) + 6 * p.wReady * p.wGun + 8 * aim * (p.pistol ? .5f : 1) + 8 * p.wPanic + cr * mix(mix(6, 20, p.wHide), 17, walk) + 15 * sit + 9 * p.wHeal + .8f * sin(idle) + 5 * p.wListen + 9 * p.accF * (1 - sit) + 17 * p.wLoot + 6 * ge(7) + 3 * ge(6) - 5 * p.wSur - 8 * p.hurt + 13 * p.land + 5 * air * (1 - p.wClimb) + 1.5f * runW * mid2 + 3 * p.wClimb - 3 * ge(9) - 4 * ge(10) + 4 * ge(11);
        float yaw = rad(mix(5.5f, mix(11, 14, sprint), runW) * g1 * walk * cd * (1 - .62f * p.wGun) + (stY + (box ? NpcPose.STANCE[1] : 8) * p.wReady + (box ? NpcPose.STANCE[0] : 10) * aim) * p.wGun * (p.pistol ? .25f : 1) * mix(1, .8f, walk) + throwY + 9 * p.hurt * ((p.seed & 1) == 0 ? 1 : -1) + 4 * p.wReload) + p.hy * mix(.34f, 1, aim) * (1 - .3f * walk) + dirY * .10f * walk * (1 - aim);
        float roll = rad(p.lean * (box ? 17 : mix(13, 25, still)) * (1 - pw) - mix(1.4f, 2.2f, runW) * mid * walk - 1.3f * shift * stance * (1 - aim) + 9 * p.bank * walk * (.35f + .65f * runW) + p.limp * walk * 4 * g1 + 4 * ge(3) * sin(p.gT * 7) * .5f + 5 * p.accS + 4 * p.wClimb * sin(TAU * p.climbPh) + 2.5f * ge(9) * sin(p.gT * .9f));
        float flat = (p.gun ? 62 : 64) + 1.2f * sin(idle) + 9 * cw + 10 * p.wReload; pitch = mix(pitch, box ? flat : curve(u, 0, 24, .22f, 38, .46f, 82, .74f, 77, 1, flat), pw); yaw = mix(yaw, p.hy * .45f * aim - rad(8) * sin(TAU * cph) * cw, pw); roll = mix(roll, rad(6) * cos(TAU * cph) * cw, pw);
        // шея гнётся не дальше, чем у человека: остальное — поясница
        float over = 0; if (!box && !p.own) { float d = p.hp - rad(pitch), dn = rad(22), up = rad(mix(42, 60, pw)); over = d > dn ? .80f * (d - dn) : d < -up ? .42f * (d + up) : 0; over *= 1 - pw; pitch += (float) Math.toDegrees(over); }
        if (p.own) { pitch = 1.5f + cl((pitch - 1.5f) * .22f, -2, 4); yaw = hipYaw * .25f; float k = rad(p.lean * mix(13, 25, still)); roll = (roll - k) * .25f + k; }
        if (box) { pitch = mix(pitch, Math.min(pitch, 3), .85f * p.wWall); hipPitch *= 1 - .7f * p.wWall; pitch += hipPitch * 12; if (p.dead >= 0) { float dw = ss(0, .3f, p.dead); pitch = mix(pitch, mix(14, -3, ss(.35f, .8f, p.dead)), dw); yaw = mix(yaw, 0, dw); roll = mix(roll, 0, dw); } }
        float LU = box ? 12 : LUM; Vector3f lum = pelvis.transformPosition(v(0, LU, 0)); if (ln != 0) roll += rad(pitch) * sin(yaw) * Math.abs(ln); chest.identity().translate(lum).rotateY(yaw).rotateZ(roll).rotateX(rad(pitch) + cl(p.hp, -.6f, .6f) * (box ? .30f * (1 - p.prone) : 0) * aim).translate(0, -LU, 0); chest.getUnnormalizedRotation(cq);
        // ================================================================== голова
        Vector3f neck = chest.transformPosition(v(0, 0, 0)); float weld = aim * rifle * (1 - p.wBlind);
        sw = g1 * walk * cd; sw1 = cos(TAU * phase) * cd;
        if (box) { boxHead(neck, roll, aim * rifle); return; }
        float hxr = 20 * ge(1) + 17 * ge(5) + 14 * p.wLoot + ge(7) * (20 + 5 * sin(p.gT * 1.1f)) + 6 * ge(2) + 5 * ge(8) + 8 * p.wReload, hyw = -11 * ge(1) - 6 * ge(5) + ge(4) * 22 * sin(p.gT * 3.2f) + (ge(9) + ge(10)) * look(p.gT), hr = ge(4) * 16 * cos(p.gT * 3.2f) + 9 * ge(11); hxr += 13 * ge(11) + 8 * p.wEat * -1;
        // шея: половина поворота внизу, у ворота, половина у затылка; голова не съезжает с плеч
        float want = p.hp + rad(hxr + 3 * weld + 6 * p.wPanic + 13 * p.wHeal + 9 * p.hurt), cp = rad(pitch), rel = soft(want - cp, rad(mix(46, 62, pw)), rad(30)); Quaternionf qh = new Quaternionf().rotateY(p.hy + rad(hyw - 2 * weld)).rotateX(cp + rel).rotateZ(roll * .42f + rad(-7 * weld + hr)), qn = new Quaternionf(cq).slerp(qh, .5f);
        neck.add(v(-.35f, .15f, -.30f).rotateY(p.hy).mul(weld)).add(v(0, .05f, -.12f - .25f * p.wPanic).rotateY(yaw)).add(v(0, -NK, 0).rotate(qn)).add(v(0, NK, 0).rotate(qh)); head.identity().translate(neck).rotate(qh); NpcPose.put(p.bone[0], head);
        NpcPose.put(p.bone[1], chest); float[] X = p.bend; X[6] = 1; float[] b = new float[6]; NpcPose.put(b, pelvis); System.arraycopy(b, 0, X, 7, 6);
        legs(); arms(neck, yaw, pitch, idle, stance, g1); if (p.lay != null) relay(new Matrix4f(p.lay).translate(0, -.45f * p.prone, 0));
    }
    /** голова, ноги коробочной модели; руки и оружие считает NpcPose.arms */
    private void boxHead(Vector3f neck, float roll, float cheek) {
        float hxr = 20 * ge(1) + 17 * ge(5) + 12 * p.wLoot + ge(7) * (20 + 5 * sin(p.gT * 1.1f)) + 6 * ge(2) + 5 * ge(8) + 8 * p.wReload, hyw = -11 * ge(1) - 6 * ge(5) + ge(4) * 22 * sin(p.gT * 3.2f), hr = ge(4) * 16 * cos(p.gT * 3.2f);
        head.identity().translate(neck).translate(v(NpcPose.STANCE[2] * cheek, 0, 0).rotateY(p.hy)).rotateY(p.hy + rad(hyw - 3 * cheek)).rotateX(p.hp + rad(hxr + 4 * cheek + 7 * p.wPanic + 14 * p.wHeal + 9 * p.hurt)).rotateZ(roll * .4f + rad(NpcPose.STANCE[3] * cheek + hr)); p.head.set(head);
        if (p.dead >= 0) { float dw = ss(0, .3f, p.dead), lie = ss(.4f, .8f, p.dead); head.rotateZ(rad(((p.seed & 2) == 0 ? 22 : -22) * dw)).rotateX(rad(mix(16, -8, lie) * dw)).rotateY(rad(((p.seed & 4) == 0 ? 25 : -20) * lie)); }
        NpcPose.put(p.bone[0], head); NpcPose.put(p.bone[1], chest); p.body.set(chest); legs();
    }
    /** вес пути «лечь/встать» */
    private float pw() { return box ? p.prone : ss(0, .24f, p.prone); }
    /** подтянутое колено при ползании */
    private float draw(int i) { return Math.max(0, sin(TAU * (cph + i * .5f))) * cw; }
    /** перенести готовую позу: модель уже положена рисовальщиком */
    private void relay(Matrix4f K) {
        for (int i = 0; i < 6; i++) NpcPose.put(p.bone[i], new Matrix4f(K).mul(p.matrix(i))); float[] X = p.bend, b = new float[6]; NpcPose.put(b, new Matrix4f(K).mul(pelvis)); System.arraycopy(b, 0, X, 7, 6); p.gunM.mulLocal(K); Quaternionf k = K.getNormalizedRotation(new Quaternionf());
        for (int i = 0; i < 2; i++) { int o = 17 + i * 7; Vector3f w = K.transformPosition(v(X[o], X[o + 1], X[o + 2])); Quaternionf q = new Quaternionf(k).mul(new Quaternionf(X[o + 3], X[o + 4], X[o + 5], X[o + 6])); X[o] = w.x; X[o + 1] = w.y; X[o + 2] = w.z; X[o + 3] = q.x; X[o + 4] = q.y; X[o + 5] = q.z; X[o + 6] = q.w; }
    }
    private float ge(int k) { return p.gest(k); }

    // ------------------------------------------------------------ ноги
    private void legs() {
        for (int i = 0; i < 2; i++) {
            float sg = i == 0 ? -1 : 1; Vector3f S = pelvis.transformPosition(v(sg * (box ? 1.9f : HX), box ? 12 : HY, 0)), A = v(ank[i].x * K, 24 - ank[i].y * K, ank[i].z * K), pole = v(0, 0, -1).rotateY(fy[i] + (i == 0 ? .06f : -.06f)); pole.add(0, -.15f, 0);
            if (p.wSit > .01f) pole.lerp(v(sg * .35f, -1, -.5f), p.wSit); if (p.wCr > .01f) pole.lerp(v(sg * .12f, i == 0 ? .2f : -.35f, -1), p.wCr * (1 - walk));
            if (pw() > .01f) { pole.lerp(v(sg * .12f, i == 0 || p.prone > .26f ? .35f : -.35f, -1), pw()); pole.lerp(v(sg * (.25f + 1.6f * draw(i)), 1, -.4f * draw(i)), ss(.45f, .85f, p.prone)); }
            if (box) { // подошва жёстко с голенью: поднять ногу, чтобы нижний край сапога не ушёл в пол
                limb(4 + i, S, A, pole, 6, 4.8f, false); Vector3f d = matrix(4 + i).translate(0, 6, 0).rotateX(p.bend[4 + i]).transformDirection(v(0, 1, 0)); float low = A.y + 1.2f * d.y + 2 * (float) Math.sqrt(Math.max(0, 1 - d.y * d.y)) - 24.35f;
                if (low > 0 && p.dead < 0) { A.y -= .6f * low; limb(4 + i, S, A, pole, 6, 4.8f, false); }
                continue;
            }
            limb(4 + i, S, A, pole, TH, SH, false);
            // стопа: наклон голени в плоскости ноги + нужный наклон стопы
            Matrix4f L = matrix(4 + i).rotateX(0); Vector3f knee = L.transformPosition(v(0, TH, 0)), f = v(0, 0, -1).rotateY(fy[i]), d = new Vector3f(A).sub(knee).normalize(); float sig = (float) Math.atan2(-d.dot(f), Math.max(.05f, d.y));
            p.bend[13 + i] = -cl(fp[i] + sig, rad(-52), rad(36)); p.bend[13 + i] = mix(p.bend[13 + i], .95f, ss(.62f, .95f, p.prone)); p.bend[15 + i] = toe[i];
        }
    }
    private Matrix4f matrix(int b) { return p.matrix(b); }

    /** две кости: S → T, pole — куда торчит сустав; arm — сгиб к −z (локоть) или к +z (колено). Пишет кость и сгиб. */
    private float limb(int b, Vector3f S, Vector3f T, Vector3f pole, float l1, float l2, boolean arm) {
        Vector3f d = new Vector3f(T).sub(S); float len = d.length(); if (len < 1e-3f) { d.set(0, 1, 0); len = 1; } d.div(len); len = cl(len, Math.abs(l1 - l2) + .8f, l1 + l2 - .04f);
        float a = (float) Math.acos(cl((l1 * l1 + len * len - l2 * l2) / (2 * l1 * len), -1, 1)), be = PI - (float) Math.acos(cl((l1 * l1 + l2 * l2 - len * len) / (2 * l1 * l2), -1, 1));
        Vector3f q = new Vector3f(pole).fma(-pole.dot(d), d); if (q.lengthSquared() < 1e-4f) q.set(0, 0, arm ? 1 : -1).fma(arm ? -d.z : d.z, d); q.normalize();
        Vector3f y = new Vector3f(d).mul(cos(a)).fma(sin(a), q).normalize(), f = new Vector3f(d).mul(sin(a)).fma(-cos(a), q); f.fma(-f.dot(y), y).normalize(); Vector3f z = arm ? new Vector3f(f).negate() : new Vector3f(f), x = new Vector3f(y).cross(z).normalize();
        Vector3f e = new Matrix3f(x, y, z).getEulerAnglesZYX(new Vector3f()); NpcPose.set(p.bone[b], S, e); p.bend[b] = be; return be;
    }

    // ------------------------------------------------------------ кисти
    /** кисть: запястье, поворот осей кисти, хват оружия, сжатие. Левая — в отражённом мире. */
    private static final class Hand { final Vector3f w = new Vector3f(); final Quaternionf q = new Quaternionf(); float on, curl = .3f; Hand set(Hand o) { w.set(o.w); q.set(o.q); on = o.on; curl = o.curl; return this; } Hand to(Hand o, float t) { if (t <= 0) return this; w.lerp(o.w, t); q.slerp(o.q, t); on += (o.on - on) * t; curl += (o.curl - curl) * t; return this; } }
    private final Hand R = new Hand(), L = new Hand();
    private static Matrix3f basis(Vector3f x, Vector3f y) { Vector3f a = new Vector3f(x).normalize(), b = new Vector3f(y); b.fma(-b.dot(a), a).normalize(); return new Matrix3f(a, b, new Vector3f(a).cross(b)); }
    private static final Matrix3f HB = basis(Holds.H0, Holds.PN0).transpose();
    /** ладонь в точке c, пальцы вдоль h, ладонь смотрит в n (всё в обычном мире) */
    private static Hand at(boolean left, Vector3f c, Vector3f h, Vector3f n, float curl) {
        Hand o = new Hand(); h = new Vector3f(h); n = new Vector3f(n); c = new Vector3f(c); if (left) { h.x = -h.x; n.x = -n.x; c.x = -c.x; } if (Math.abs(new Vector3f(h).normalize().dot(new Vector3f(n).normalize())) > .97f) n.add(.3f, .1f, .2f);
        Matrix3f m = basis(h, n).mul(HB); m.getNormalizedRotation(o.q); o.w.set(c).sub(new Vector3f(h).normalize().mul(.080f * M)).sub(new Vector3f(n).normalize().mul(.018f * M)); o.curl = curl; return o;
    }
    private static Vector3f real(Hand h, boolean left) { return new Vector3f(left ? -h.w.x : h.w.x, h.w.y, h.w.z); }
    private Vector3f onGun(float x, float y, float z) { return p.gunM.transformPosition(v(x, y, z)); }
    private Vector3f gunDir(float x, float y, float z) { return p.gunM.transformDirection(v(x, y, z)).normalize(); }

    /** оружие: место рукоятки и поворот (рыскание, ствол вниз, крен) в осях f */
    private void put(float w, Matrix4f f, float x, float y, float z, float yaw, float down, float roll) { if (w < .001f) return; f.getUnnormalizedRotation(q2).rotateY(rad(yaw)).rotateX(rad(down)).rotateZ(rad(roll)); gp.lerp(f.transformPosition(v(x, y, z)), w); gq.slerp(q2, w); }
    /** то же, но задан затыльник приклада: он упирается в плечо у любой пушки */
    private void butt(float w, float x, float y, float z, float yaw, float down, float roll) { if (w < .001f) return; q2.set(cq).rotateY(rad(yaw)).rotateX(rad(down)).rotateZ(rad(roll)); Vector3f t = chest.transformPosition(v(x, y, z)).sub(v(0, g.buttY() * p.gs, g.buttZ() * p.gs).rotate(q2)); gp.lerp(t, w); gq.slerp(q2, w); }

    private void arms(Vector3f neck, float yaw, float pitch, float idle, float stance, float g1) {
        float cd = p.dZ;
        float aim = p.wAim, still = 1 - walk; boolean gun = p.wGun > .01f && g != null;
        // ---- свободные руки: в противоход ногам; на бегу локоть согнут, кисти у груди, кулаки не сжаты
        Hand[] free = new Hand[2]; Vector3f[] pole = new Vector3f[2]; float br = sin(idle) * .5f + .5f;
        for (int i = 0; i < 2; i++) {
            float sg = i == 0 ? -1 : 1, c = (i == 0 ? -1 : 1) * cos(TAU * (phase - .02f)) * cd, fwd = Math.max(0, c); // правая вперёд, когда впереди левая нога
            float swing = mix(mix(13, 21, ss(.8f, 2.2f, vSm)) * c + 3, mix(33, 45, sprint) * c - mix(4, 8, sprint), runW) * walk + (1.5f * sin(idle + i) + 3) * still + 20 * p.wAir;
            float el = mix(mix(11, 15 + 15 * fwd, walk), mix(82, 90, sprint) + 16 * c, runW) + 22 * p.wAir + 20 * p.wCr; if (p.item && i == 0) { swing = mix(swing, 14 + swing * .35f, .8f); el = Math.max(el, 68); }
            float out = mix(5.5f, 7, walk) + 6 * runW + 15 * p.wAir + 3 * p.wCr, in = mix(4, mix(14, 24, fwd), runW) * (i == 0 ? 1 : 1);
            if (p.attack > 0 && i == 0) { float a = sin(p.attack * PI); swing += 74 * a; el = mix(el, 25, a); }
            Matrix4f m = new Matrix4f(chest).translate(sg * SX, SY + .10f * br, 0).rotateZ(rad(-sg * out)).rotateX(-rad(swing) - rad(pitch) * .55f).rotateY(sg * rad(in));
            Vector3f e = m.transformPosition(v(0, UA, 0)); Matrix4f f = new Matrix4f(m).translate(0, UA, 0).rotateX(rad(-el)); Vector3f dir = f.transformDirection(v(0, 1, 0)), side = f.transformDirection(v(-sg, 0, -.18f)), w = f.transformPosition(v(0, FA, 0)); Vector3f bk = f.transformDirection(v(0, 0, 1));
            Vector3f hd = new Vector3f(dir).fma(mix(-.10f, .10f, runW), bk).normalize(); free[i] = at(i == 1, new Vector3f(w).fma(.080f * M, hd).fma(.018f * M, side), hd, side, p.item && i == 0 ? .9f : mix(.32f, .68f, runW)); pole[i] = chest.transformDirection(v(sg * .35f, .25f, 1)).lerp(m.transformDirection(v(0, 0, 1)), .8f);
        }
        if (p.prone > .01f) for (int i = 0; i < 2; i++) { // лёжа: предплечья на земле, ползком — руки по очереди вперёд
            float u = p.prone, sg = i == 0 ? -1 : 1, c = -cos(TAU * (cph + (i == 0 ? 0 : .5f))), up = Math.max(0, sin(TAU * (cph + (i == 0 ? .0f : .5f)))) * cw, d = i == 0 ? .04f : 0, w = ss(.02f + d, .42f + d, u), e = ss(.62f, 1, u);
            free[i].to(at(i == 1, v(sg * mix(3.7f, 2.9f + .5f * cw, e), 23.4f - 1.1f * up, mix(-9.7f, neck.z - 4.6f, e) - 2.3f * c * cw), v(-sg * mix(.08f, .38f, e), .12f - .3f * up, -1), v(-sg * .1f, 1, 0), mix(.05f, .12f, e)), w); pole[i].normalize().lerp(v(sg, mix(.1f, .55f, e), .6f).normalize(), w); }
        if (p.wClimb > .01f) for (int i = 0; i < 2; i++) { float sg = i == 0 ? -1 : 1; free[i].to(at(i == 1, chest.transformPosition(v(sg * 2.9f, -.6f - 6.0f * rung(1 - i), -4.6f)), v(-sg * .1f, -.9f, -.45f), v(0, .1f, -1), .9f), p.wClimb); pole[i].normalize().lerp(v(sg * .9f, .8f, .5f).normalize(), p.wClimb); }
        if (!gun && p.gW > .01f) bareWork(free, pole);
        if (p.wEat > .01f) free[0].to(at(false, head.transformPosition(v(-1.1f, -.7f + .25f * sin(p.age * 11), -3.9f)), head.transformDirection(v(.75f, -.45f, -.25f)), head.transformDirection(v(.2f, .1f, 1)), .8f), p.wEat);
        R.set(free[0]); L.set(free[1]); Vector3f pr = pole[0], pl = pole[1]; p.gunM.identity();
        if (gun) {
            Matrix4f C = chest; float run = runW * (1 - aim) * (1 - p.wReload) * (1 - p.wThrow), port = run * mix(.15f, 1, Math.max(sprint, runW * (1 - p.wReady))), step = sin(2 * TAU * phase) * walk, sw = g1 * walk;
            gp.set(0); gq.identity(); boolean lng = p.longGun, sh = g.buttZ() < 5.5f; float cant = lng ? 0 : 1;
            if (p.pistol) {
                put(1, C, -.6f + .3f * sw, 8.4f, -4.7f, -8, 62, 0); put(p.wReady, C, -.35f + .2f * sw, 5.6f + .12f * step, -6.6f, -3, 34, 0); put(port, C, -1.2f + .7f * sw, 4.6f + .3f * step, -5.4f, -16, -34, 0); put(p.wHide * p.wCr, C, -.4f, 4.4f, -5.2f, -4, -46, 0); put(p.wSit, C, -1.4f, 8.2f, -5.4f, -34, 40, 0);
            } else {
                // спокоен: приклад у плеча, ствол вниз-влево; настороже: готов вскинуть; бежит: наискось у груди
                butt(1, -2.7f + .15f * sw, 2.7f + .10f * step, -2.75f, -33 + 2.2f * sw, lng ? 36 : 49, 8); butt(p.wReady, -2.75f + .12f * sw, 2.05f + .12f * step, -2.85f, -17 + 2.4f * sw, 27 + 1.3f * step, 6);
                put(port, C, -2.2f + .55f * sw, 5.9f + .30f * step, -4.6f - .2f * step, -50 + 3 * sw, -27 + 2 * step, 16);
                put(p.wHide * p.wCr, C, -2.0f, 5.2f, -4.9f, -10, -56, 4); put(p.wSit, new Matrix4f(), -4.3f, 15.5f, -5.6f, -88, 2, 76);
                put(ge(1), C, -2.4f, 4.6f, -6.0f, -62, -6 + 4 * sin(p.gT * 2), 26 + 22 * sin(p.gT * 1.7f)); put(p.wLoot, C, -4.4f, 8.6f, -2.8f, -14, 34, 10);
            }
            if (p.prone > .001f) { Matrix4f N = new Matrix4f().translate(neck).rotateY(p.hy * .6f); float c = sin(TAU * cph) * cw; float u = p.prone, e = ss(.55f, .95f, u); put(ss(.05f, .40f, u) * (1 - e), new Matrix4f(), -3.3f, 21.9f, -8.6f, -10, 2, 10); put(e, N, p.pistol ? -.4f : -1.7f, (p.pistol ? 3.0f : 2.5f) + .2f * c, (p.pistol ? -7.6f : -5.6f) + .9f * c, -9 + 5 * c, 5, 3 + 4 * c); }
            // целится: линия прицела проходит через правый глаз, приклад упёрт в плечо
            if (aim > .001f) {
                Vector3f D = v(0, 0, -1).rotateX(p.hp).rotateY(p.hy), eye = head.transformPosition(v(-.86f, -3.19f, -1.9f)); q2.identity().rotateY(p.hy).rotateX(p.hp); if (!p.pistol) q2.rotateZ(rad(-2));
                Vector3f o = v(g.sight().x, g.sight().y, 0).mul(p.gs).rotate(q2), t = new Vector3f(eye).sub(o); float k;
                if (p.pistol) k = 7.6f; else { Vector3f pocket = chest.transformPosition(v(-2.6f, 1.5f, -2.5f)); k = new Vector3f(pocket).sub(t).sub(v(0, 0, g.buttZ() * p.gs).rotate(q2)).dot(D); k = Math.max(k, sh ? 4.6f : 3.6f); }
                gp.lerp(t.fma(k, D), aim); gq.slerp(q2, aim);
                if (p.wBlind > .001f) put(p.wBlind * aim, new Matrix4f().translate(neck).rotateY(p.hy).rotateX(p.hp), -1.6f, -7.2f, -4.2f, 0, 8, 14);
            }
            if (p.pistol) put(p.wReload, C, -1.0f, 3.4f, -5.6f, -8, -18, 16); else { float t = cl(p.reT / p.reL, 0, 1), d = sin(PI * t); if (p.prone < .5f) butt(p.wReload, -2.9f, 2.6f, -2.7f, -14, 8 - 14 * d, 10 + 16 * d); else gq.rotateZ(rad(24 * d * p.wReload)); }
            put(p.wThrow, C, -2.9f, 5.8f, -4.6f, -12, 24, 8); put(p.wHeal, C, -3.4f, 7.8f, -4.6f, -58, -8, 30); put(p.wSur, C, -7.6f, -4.6f, -1.6f, 4, -76, 0);
            float bob = still * .06f * sin(idle); gp.y += bob; gp.add(v(0, -.12f * p.kick, (p.pistol ? 1.0f : .75f) * p.kick).rotate(gq)); gq.rotateX(rad((p.pistol ? -7 : -1.8f) * p.kick)); p.swing(gp, gq, chest.transformPosition(v(0, 3, 0))); p.gunM.identity().translate(gp).rotate(gq).scale(p.gs);
            // кисти на пушке
            Hand gr = new Hand(), gl = new Hand(); gr.w.set(onGun(g.wr().x, g.wr().y, g.wr().z)); gr.q.set(gq).mul(g.qr()); gr.on = 1; gr.curl = .8f;
            Vector3f wl = onGun(-g.wl().x, g.wl().y, g.wl().z), sl = shoulder(1, wl); float far = wl.distance(sl), max = UA + FA - .35f;
            if (!p.pistol && far > max) { Vector3f bk = gunDir(0, 0, 1); wl.fma(NpcPose.slide(wl, bk, sl, max, 2.6f), bk); } // не достаёт — берётся ближе
            gl.w.set(-wl.x, wl.y, wl.z); gl.q.set(-gq.x, gq.y, gq.z, -gq.w).mul(g.ql()); gl.on = 1; gl.curl = .8f;
            R.to(gr, p.wGun); L.to(gl, p.wGun); pr = mixDir(pr, C, -.62f, 1, .30f, p.wGun); pl = mixDir(pl, C, .42f, 1, .12f, p.wGun); pr = mixDir(pr, C, -.72f, 1, .12f, aim); pl = mixDir(pl, C, .30f, 1, -.05f, aim); if (port > .01f) { pr = mixDir(pr, C, -.8f, .8f, .75f, port); pl = mixDir(pl, C, .85f, 1, .25f, port); }
            if (p.prone > .01f) { float u = p.prone, w = ss(.1f, .4f, u), k = ss(.10f, .36f, u) * (1 - ss(.60f, .88f, u)); pr.normalize().lerp(v(-.75f, 1, .15f).normalize(), w); pl.normalize().lerp(v(.55f, 1, .05f).normalize(), w); L.to(at(true, v(3.9f, 23.4f, -9.0f), v(-.05f, .1f, -1), v(-.1f, 1, 0), .05f), k * p.wGun); pl.lerp(v(1, .2f, .5f).normalize(), k); }
            leftWork(gl, idle);
            if (p.bolt && p.shT < 1.3f) { float w = ss(.16f, .4f, p.shT) * (1 - ss(.95f, 1.22f, p.shT)), d = ss(.42f, .58f, p.shT) * (1 - ss(.68f, .86f, p.shT)); R.to(at(false, onGun(-1.7f, -1.0f, .2f + 2.6f * d), gunDir(.5f, -.35f, -.8f), gunDir(1, .25f, 0), .75f), w * p.wGun); }
        }
        if (p.wSur > .01f) { L.to(at(true, chest.transformPosition(v(6.6f, -6.0f, -1.6f)), chest.transformDirection(v(-.1f, -1, 0)), chest.transformDirection(v(0, 0, -1)), .05f), p.wSur); if (!p.gun) R.to(at(false, chest.transformPosition(v(-6.6f, -6.0f, -1.6f)), chest.transformDirection(v(.1f, -1, 0)), chest.transformDirection(v(0, 0, -1)), .05f), p.wSur); pr = mixDir(pr, chest, -1, .7f, .1f, p.wSur); pl = mixDir(pl, chest, 1, .7f, .1f, p.wSur); }
        if (p.wHeal > .01f && !p.gun) { R.to(at(false, chest.transformPosition(v(-1.2f, 6.6f, -5.6f)), chest.transformDirection(v(.8f, -.1f, -.5f)), chest.transformDirection(v(.2f, -1, 0)), .6f), p.wHeal); L.to(wrapHand(real(R, false)), p.wHeal); }
        finish(0, R, pr); finish(1, L, pl);
        p.bend[39] = p.kick > .35f && p.wGun > .5f ? 1 : 0;
    }
    private static Vector3f mixDir(Vector3f a, Matrix4f C, float x, float y, float z, float w) { return new Vector3f(a).normalize().lerp(C.transformDirection(v(x, y, z)).normalize(), w); }
    private Hand wrapHand(Vector3f wrist) { float c = p.age * 6.5f; return at(true, v(wrist.x + .4f + 1.5f * cos(c), wrist.y - .4f + 1.5f * sin(c), wrist.z + 1.0f), chest.transformDirection(v(-.9f, .25f * sin(c), -.2f)), chest.transformDirection(v(-.2f, cos(c), sin(c))), .75f); }

    /** перекладина под рукой или ногой i: плавно вверх, потом стоит, пока тело поднимается */
    private float rung(int i) { float t = frac(p.climbPh + i * .5f); return t < .5f ? 1 - 2 * t : ss(.5f, 1, t); }
    /** оглядывается: взгляд держится на месте и переходит к следующему */
    private static float look(float t) { float k = t * .55f; int n = (int) Math.floor(k); float a = 26 * sin(n * 2.4f + 1), b = 26 * sin((n + 1) * 2.4f + 1); return mix(a, b, ss(.62f, 1, k - n)); }
    /** жесты с пустыми руками */
    private void bareWork(Hand[] f, Vector3f[] pole) {
        Matrix4f C = chest; int k = p.gest; float w = ge(k), gt = p.gT, r = sin(gt * 9);
        switch (k) {
            case 2 -> f[0].to(at(false, head.transformPosition(v(-.7f + .8f * r, -2.6f + .3f * r, -3.7f)), head.transformDirection(v(.9f, -.35f, -.1f)), head.transformDirection(v(.1f, 0, 1)), .4f), w);
            case 5 -> f[1].to(at(true, C.transformPosition(v(.4f, 3.9f, -6.2f)), C.transformDirection(v(-1, -.1f, 0)), C.transformDirection(v(0, .85f, .5f)), .45f), w);
            case 9 -> { f[1].to(at(true, C.transformPosition(v(-2.7f, 4.5f + .1f * r, -4.3f)), C.transformDirection(v(-1, -.12f, .22f)), C.transformDirection(v(-.1f, 0, 1)), .35f), w); f[0].to(at(false, C.transformPosition(v(2.9f, 5.5f, -4.9f)), C.transformDirection(v(1, -.15f, .20f)), C.transformDirection(v(.1f, 0, 1)), .35f), w); for (int i = 0; i < 2; i++) pole[i].normalize().lerp(C.transformDirection(v(i == 0 ? -.8f : .8f, 1, .2f)).normalize(), w); }
            case 10 -> { for (int i = 0; i < 2; i++) { float sg = i == 0 ? -1 : 1; f[i].to(at(i == 1, C.transformPosition(v(sg * 4.1f, 10.4f, -1.9f)), C.transformDirection(v(-sg * .55f, .55f, -.55f)), C.transformDirection(v(-sg * .8f, 0, .5f)), .35f), w); pole[i].normalize().lerp(C.transformDirection(v(sg, .1f, .8f)).normalize(), w); } }
            case 11 -> { f[0].to(at(false, head.transformPosition(v(-1.5f + .3f * r, -4.0f + .4f * r, 2.3f)), head.transformDirection(v(.55f, -.7f, .35f)), head.transformDirection(v(.3f, .2f, -1)), .5f), w); pole[0].normalize().lerp(C.transformDirection(v(-1, -.2f, .3f)).normalize(), w); }
            default -> { }
        }
    }
    /** чем занята левая рука, пока правая держит оружие */
    private void leftWork(Hand gl, float idle) {
        Matrix4f C = chest;
        if (p.pump) { float d = ss(.16f, .3f, p.shT) * (1 - ss(.36f, .52f, p.shT)); if (d > 0) { Vector3f k = gunDir(0, 0, 1).mul(2.4f * d * p.gs * p.wGun); L.w.add(-k.x, k.y, k.z); } }
        float gt = p.gT;
        if (p.gW > .01f && p.gest > 1 && p.gest != 4 && p.gest != 7) {
            float r = sin(gt * 9), c = gt * 1.3f % 1; Hand h = switch (p.gest) {
                case 2 -> at(true, head.transformPosition(v(.95f + .2f * r, -.55f + .3f * r, -3.5f)), head.transformDirection(v(-.75f, -.6f, -.1f)), head.transformDirection(v(-.2f, 0, 1)), .35f);
                case 3 -> at(true, C.transformPosition(v(-2.2f, 2.6f + .5f * r, -3.4f)), C.transformDirection(v(-.85f, -.45f, -.1f)), C.transformDirection(v(0, 0, 1)), .7f);
                case 5 -> at(true, C.transformPosition(v(.4f, 3.6f, -6.4f)), C.transformDirection(v(-1, -.1f, 0)), C.transformDirection(v(0, .85f, .5f)), .45f);
                case 6 -> at(true, C.transformPosition(v(2.6f + .4f * sin(gt * 2.3f), 5.2f, -8.4f + .3f * sin(gt * 3.1f))), C.transformDirection(v(-.1f, -.25f, -1)), C.transformDirection(v(-.1f, .9f, -.4f)), .08f);
                default -> at(true, C.transformPosition(v(2.2f, 7f, -5.2f)), C.transformDirection(v(-.7f, .1f, -.7f)), C.transformDirection(v(-.2f, -1, 0)), .7f).to(at(true, head.transformPosition(v(.5f, -.6f, -3.5f)), head.transformDirection(v(-.8f, -.45f, .1f)), head.transformDirection(v(-.1f, -.3f, 1)), .7f), ss(.1f, .4f, c) * (1 - ss(.6f, .9f, c)));
            }; L.to(h, ge(p.gest));
        }
        if (p.wLoot > .01f) L.to(at(true, v(1.8f + 2.0f * cos(p.age * 3.1f), 21.6f + 1.1f * sin(p.age * 5.3f), -8.0f + 1.4f * sin(p.age * 2.3f)), v(-.15f, .75f, -.65f), v(-.2f, .5f, .8f), .3f + .3f * sin(p.age * 5)), p.wLoot);
        if (p.wReload > .01f) {
            boolean ps = p.pistol; Vector3f m = g.mag().lengthSquared() < .01f ? v(0, 2.8f, -2.6f) : new Vector3f(g.mag()); float low = Math.max(m.y + .4f, g.low() - (ps ? .1f : 1.0f));
            Hand mag = at(true, onGun(m.x + .35f, low + (ps ? .5f : 0), m.z + .2f), gunDir(-.35f, -.55f, -.75f), gunDir(-.85f, -.45f, .1f), .82f), out = at(true, onGun(m.x + .6f, low + 3.2f, m.z + .8f), gunDir(-.3f, -.35f, -.85f), gunDir(-.8f, -.55f, .1f), .82f), pouch = at(true, C.transformPosition(v(2.6f, 8.0f, -3.5f)), C.transformDirection(v(-.55f, .8f, -.05f)), C.transformDirection(v(-.1f, .1f, 1)), .6f),
                 bolt = ps ? at(true, onGun(0, -1.2f, .6f), gunDir(-1, 0, -.1f), gunDir(0, 1, 0), .8f) : at(true, onGun(g.bolt().x * .8f, g.bolt().y - .4f, g.bolt().z), gunDir(-.95f, .15f, -.25f), gunDir(.1f, .8f, .55f), .7f);
            if (p.shells) { float c = p.reT / .62f % 1; Hand port = at(true, onGun(.3f, 1.5f, -3.0f), gunDir(-.45f, -.6f, -.6f), gunDir(-.5f, -.8f, 0), .7f); L.to(new Hand().set(pouch).to(port, ss(.05f, .42f, c) * (1 - ss(.6f, .95f, c))), p.wReload); }
            else { Hand[] k = {gl, mag, mag, out, pouch, pouch, out, mag, mag, bolt, bolt, gl}; float[] t = {0, .12f, .17f, .24f, .35f, .42f, .55f, .63f, .69f, .79f, .86f, 1}; float s = cl(p.reT / p.reL, 0, 1); Hand o = new Hand().set(gl); for (int i = 1; i < t.length; i++) if (s <= t[i]) { o.set(k[i - 1]).to(k[i], ss(t[i - 1], t[i], s)); break; } L.to(o, p.wReload); }
        }
        if (p.wHeal > .01f) L.to(wrapHand(new Vector3f(shoulder(0, real(R, false))).lerp(real(R, false), .78f)), p.wHeal);
        if (p.wThrow > .01f) {
            Hand up = at(true, C.transformPosition(v(6.6f, -4.6f, 3.4f)), C.transformDirection(v(-.1f, -.8f, .6f)), C.transformDirection(v(-.3f, -.6f, -.7f)), .85f), fw = at(true, C.transformPosition(v(2.6f, -1.5f, -9.2f)), C.transformDirection(v(-.2f, .3f, -1)), C.transformDirection(v(-.1f, 1, -.2f)), .1f);
            Hand o = new Hand().set(gl); if (p.thT < .36f) { float k = ss(0, .36f, p.thT); Hand via = at(true, C.transformPosition(v(9.6f, .6f, -3.4f)), C.transformDirection(v(.5f, -.6f, -.4f)), C.transformDirection(v(-.4f, 0, -1)), .85f); o.to(via, k).to(new Hand().set(via).to(up, k), k); } else o.set(up).to(fw, ss(.36f, .56f, p.thT)).to(gl, ss(.58f, .95f, p.thT)); L.to(o, p.wThrow);
        }
    }

    /** плечо подаётся за рукой: вперёд, вверх и внутрь (ключица и лопатка) */
    private Vector3f shoulder(int i, Vector3f wrist) {
        float sg = i == 0 ? -1 : 1; Vector3f S = chest.transformPosition(v(sg * SX, SY, 0)), d = new Matrix4f(chest).invert().transformDirection(new Vector3f(wrist).sub(S)); float len = Math.max(.1f, d.length()), far = ss(5.5f, 9.6f, len), f = cl(-d.z / len, -.6f, 1), u = cl(-d.y / len, -.4f, 1), in = cl(-sg * d.x / len, 0, 1);
        return chest.transformPosition(v(sg * SX - sg * (.9f * in * Math.max(0, f) + .35f * Math.max(0, f) * far), SY - 1.0f * Math.max(0, u + .35f) - .25f * Math.max(0, f), -(1.5f * Math.max(0, f) * (.35f + .65f * far)) - .5f * Math.min(0, f)));
    }
    /** лежащее тело: рука или нога, ушедшая под пол, ложится на него */
    void onFloor(int i) { if (i > 1) legFloor(i + 2); else armFloor(i); }
    private void legFloor(int b) {
        Matrix4f A = matrix(b), f = new Matrix4f(A).translate(0, TH, 0).rotateX(p.bend[b]); Vector3f S = A.transformPosition(v(0, 0, 0)), E = f.transformPosition(v(0, 0, 0)), H = f.transformPosition(v(0, SH, 0)); float fl = 22.9f; if (H.y <= fl && E.y <= fl) return;
        H.y = Math.min(H.y, fl); Vector3f k = new Vector3f(E).sub(S).fma(-.5f, new Vector3f(H).sub(S)); k.y = Math.min(k.y, 0) - .15f * Math.max(0, E.y - fl); limb(b, S, H, k, TH, SH, false);
    }
    private void armFloor(int i) {
        Matrix4f A = matrix(2 + i), f = new Matrix4f(A).translate(0, UA, 0).rotateX(-p.bend[2 + i]); Vector3f S = A.transformPosition(v(0, 0, 0)), E = f.transformPosition(v(0, 0, 0)), H = f.transformPosition(v(0, FA, 0)); float fl = 23.1f, deep = Math.max(H.y, E.y) - fl; if (deep <= 0) return;
        H.y = Math.min(H.y, fl); Vector3f d = new Vector3f(H).sub(S); d.y = 0; float room = 5.5f - d.length(); if (room > 0) { Vector3f q = matrix(1).transformDirection(v(0, .3f, -1)); q.y = 0; if (q.lengthSquared() < .01f) q.set(0, 0, -1); H.fma(Math.min(deep, room), q.normalize()); }
        limb(2 + i, S, H, v(E.x - S.x, -2.5f, E.z - S.z), UA, FA, true);
    }
    /** свободная кисть продолжает предплечье (кости руки уже стоят) */
    void free(int i, float curl) {
        float sg = i == 0 ? -1 : 1; Matrix4f A = matrix(2 + i), f = new Matrix4f(A).translate(0, UA, 0).rotateX(-p.bend[2 + i]); Vector3f w = f.transformPosition(v(0, FA, 0)), d = f.transformDirection(v(0, 1, .08f)).normalize(), n = f.transformDirection(v(-sg, 0, -.15f)).normalize(); Hand h = at(i == 1, new Vector3f(w).fma(.080f * M, d).fma(.018f * M, n), d, n, curl);
        matrix(1).getUnnormalizedRotation(cq); store(i, h, A, f);
    }
    private void finish(int i, Hand h, Vector3f pole) {
        boolean left = i == 1; Vector3f w = real(h, left), S = shoulder(i, w); if (p.wThrow > .01f && left) pole = new Vector3f(pole).normalize().lerp(chest.transformDirection(v(1.3f, .2f, .4f)), cl(p.wThrow * 2.5f, 0, 1));
        limb(2 + i, S, w, pole, UA, FA, true); Matrix4f A = matrix(2 + i); store(i, h, A, new Matrix4f(A).translate(0, UA, 0).rotateX(-p.bend[2 + i]));
    }
    private void store(int i, Hand h, Matrix4f A, Matrix4f f) {
        boolean left = i == 1; float[] X = p.bend; Vector3f W = f.transformPosition(v(0, FA, 0)); int o = 17 + i * 7; X[o] = left ? -W.x : W.x; X[o + 1] = W.y; X[o + 2] = W.z; X[o + 3] = h.q.x; X[o + 4] = h.q.y; X[o + 5] = h.q.z; X[o + 6] = h.q.w; X[31 + i] = h.on; X[33 + i] = h.curl;
        // скрутка предплечья: куда смотрит ладонь
        Vector3f n = new Vector3f(Holds.PN0).rotate(h.q); if (left) n.x = -n.x; Vector3f l = new Matrix4f(f).invert().transformDirection(n); X[35 + i] = cl(left ? (float) Math.atan2(l.z, -l.x) : (float) Math.atan2(-l.z, l.x), -2.3f, 2.3f);
        // скрутка плеча относительно груди: у плечевого шва её нет, к локтю — вся
        Quaternionf r = new Quaternionf(cq).conjugate().mul(A.getUnnormalizedRotation(new Quaternionf())); if (r.w < 0) r.set(-r.x, -r.y, -r.z, -r.w); X[37 + i] = wrap(2 * (float) Math.atan2(r.y, r.w));
    }
}
