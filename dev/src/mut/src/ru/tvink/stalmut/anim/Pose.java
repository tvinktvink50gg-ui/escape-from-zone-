package ru.tvink.stalmut.anim;

import org.joml.*;
import org.joml.Math;

/** Поза мутанта: чистая математика, без Minecraft. Туловище — повороты, ноги — обратная кинематика по следам на земле */
public final class Pose {
    public static final int NONE = 0, BITE = 1, CLAW_L = 2, CLAW_R = 3, RAM = 4, STOMP = 5, SPIT = 6, PSI = 7, HOWL = 8, LEAP = 9, CROUCH = 10, ROAR = 11, STUN = 12, EAT = 13, DRINK = 14, BOTH = 15;
    /** сколько тиков длится действие; отрицательное — держится, пока сервер не сменит */
    public static final int[] DUR = {0, 14, 16, 16, -8, 26, 26, -14, 46, -5, -6, 34, -10, -20, -10, 20};
    public enum Style { DOG, CAT, DEER, PIG, HOP, CRAWL, MAN, GIANT }
    public static final class In { public Style style = Style.DOG; public float phase, speed, time, yaw, pitch, act, air, dead, hurt, turn, seed; public int action; public float mix = 1; /** speed: 0 стоит, 1 шаг, 2 бег; act: тики с начала действия */ }

    final Rig r; final int n; public final Matrix4f[] m; final Quaternionf[] q; final Vector3f[] off; final Vector3f A = new Vector3f(), B = new Vector3f(), C = new Vector3f(), D = new Vector3f(), E = new Vector3f(); final Quaternionf Q = new Quaternionf(), W = new Quaternionf();
    final int pel, spi, che, nec, hea, jaw; final int[] tail; final float z0, z1, hy, hy2; final int nec2, hea2;                    // z0/z1 — где в среднем стоят задние и передние ступни
    public Pose(Rig r) { this.r = r; n = r.name.length; m = new Matrix4f[n]; q = new Quaternionf[n]; off = new Vector3f[n]; for (int i = 0; i < n; i++) { m[i] = new Matrix4f(); q[i] = new Quaternionf(); off[i] = new Vector3f(); } pel = r.i("pelvis"); spi = r.i("spine"); che = r.i("chest"); nec = r.i("neck"); hea = r.i("head"); jaw = r.i("jaw"); int k = 0; while (r.i("tail" + k) >= 0) k++; tail = new int[k]; for (int i = 0; i < k; i++) tail[i] = r.i("tail" + i); float a = 0, b = 0; int na = 0, nb = 0; for (Rig.Limb l : r.legs) if (l.front) { b += l.foot.z; nb++; } else { a += l.foot.z; na++; } z0 = na > 0 ? a / na : 0; z1 = nb > 0 ? b / nb : 0; nec2 = r.i("neck2"); hea2 = r.i("head2"); hy = yaw(hea); hy2 = yaw(hea2); }
    float yaw(int i) { if (i < 0) return 0; float x = r.tail[i].x - r.head[i].x, z = r.tail[i].z - r.head[i].z; return Math.abs(x) + Math.abs(z) < .25f * r.head[i].distance(r.tail[i]) ? 0 : (float) java.lang.Math.atan2(x, z); }

    static float ease(float t) { t = Math.clamp(0, 1, t); return t * t * (3 - 2 * t); }
    /** 0 → 1 за a, держится до b, → 0 к c */
    static float env(float t, float a, float b, float c) { return t < a ? ease(t / a) : t < b ? 1 : t < c ? 1 - ease((t - b) / (c - b)) : 0; }
    static float lerp(float t, float a, float b) { return a + (b - a) * t; }
    static float sin(float x) { return (float) java.lang.Math.sin(x); }
    static float cos(float x) { return (float) java.lang.Math.cos(x); }
    void rot(int b, float x, float y, float z) { if (b >= 0) q[b].rotateYXZ(y, x, z); }
    void rot(String b, float x, float y, float z) { rot(r.i(b), x, y, z); }
    void fk(int i) { Matrix4f p = r.parent[i] < 0 ? null : m[r.parent[i]]; Vector3f h = r.head[i]; m[i].identity(); if (p != null) m[i].set(p); m[i].translate(h.x + off[i].x, h.y + off[i].y, h.z + off[i].z).rotate(q[i]).translate(-h.x, -h.y, -h.z); }

    /** доля опоры в шаге и длина шага, в длинах ноги */
    public static float duty(Style s, float v) { return s == Style.HOP ? .42f : lerp(ease(v - 1), s == Style.GIANT ? .66f : .62f, s == Style.MAN ? .46f : s == Style.GIANT ? .58f : .40f); }
    public static float stride(Style s, float v) { float a = s == Style.PIG ? .8f : s == Style.GIANT ? .55f : s == Style.DEER ? .62f : .78f, b = s == Style.PIG ? 1.35f : s == Style.GIANT ? .75f : s == Style.HOP ? 1.7f : s == Style.MAN ? 1.05f : s == Style.DEER ? 1.05f : 1.35f; return lerp(ease(v - 1), a * (.45f + .55f * Math.min(1, v)), b); }
    /** насколько сдвинуть фазу за пройденное расстояние (в блоках) */
    public static float advance(Rig r, Style s, float v, float dist) { return dist * duty(s, v) / Math.max(.05f, stride(s, v) * r.leg); }

    public void set(In in) {
        for (int i = 0; i < n; i++) { q[i].identity(); off[i].zero(); } Style s = in.style; float t = in.time, mv = Math.min(1, in.speed), run = ease(in.speed - 1), H = r.height, L = r.leg, ph = in.phase * 6.2831855f, sd = in.seed; float dead = in.dead, live = 1 - ease(dead * 1.6f); boolean four = s != Style.HOP && s != Style.MAN; float br = sin(t * .085f + sd) * live;
        // ---------------------------------------------------------- дыхание, шаг
        float bob = four ? lerp(run, sin(ph * 2) * .018f, sin(ph + .6f) * .085f) : s == Style.HOP ? Math.abs(sin(ph * .5f)) * .0f : lerp(run, cos(ph * 2) * -.018f, cos(ph * 2) * -.045f); off[pel].y += L * (bob * mv - .03f * mv + br * .006f);
        if (four) { float gal = run * mv; rot(pel, gal * .13f * sin(ph + 1.2f), mv * (1 - run) * .05f * sin(ph), mv * (1 - run) * .04f * cos(ph)); rot(spi, gal * -.22f * sin(ph + .2f), mv * (1 - run) * -.06f * sin(ph), 0); rot(che, gal * .1f * sin(ph - .6f) + br * .012f, mv * (1 - run) * -.04f * sin(ph), 0); rot(nec, mv * .05f * sin(ph * 2) * (1 - run) + gal * (.12f * sin(ph + 2.2f) + (s == Style.DEER ? .15f : -.02f)), 0, 0); rot(hea, -gal * .1f * sin(ph + 2.2f), 0, 0); }
        else if (s == Style.HOP) { float h = mv; rot(pel, -.12f * h * run + h * .28f * sin(ph + 1.9f), 0, 0); rot(spi, h * -.2f * sin(ph + 1.4f), 0, 0); rot(nec, h * -.12f * sin(ph + 1.9f), 0, 0); off[pel].y += L * h * (.10f + .38f * Math.max(0, sin(ph - 1.0f))) * (.5f + .5f * run); for (String e : new String[]{"earL", "earR"}) rot(e, -.55f * run * mv + .16f * h * sin(ph + 3) + .05f * sin(t * .11f + (e.equals("earL") ? 0 : 2)), 0, 0); }
        else { float sw = s == Style.GIANT ? .10f : .07f; rot(pel, 0, mv * sw * sin(ph), mv * sw * .6f * cos(ph)); rot(spi, .02f + run * mv * (s == Style.GIANT ? .12f : .2f) + br * .012f, -mv * sw * 1.1f * sin(ph), -mv * sw * .6f * cos(ph)); rot(che, run * mv * .1f + br * .02f, -mv * sw * .7f * sin(ph), 0); rot(nec, -run * mv * .2f, mv * sw * .5f * sin(ph), 0); if (s == Style.GIANT) off[pel].x += mv * L * .07f * cos(ph); }
        // взгляд, хвост, челюсть
        float ly = Math.clamp(-1.1f, 1.1f, in.yaw) * live, lp = Math.clamp(-.7f, .7f, in.pitch) * live; rot(che, 0, ly * .12f, 0); rot(nec, lp * .4f, ly * .42f, -ly * .08f); rot(hea, lp * .6f, ly * .46f, 0); rot(spi, 0, in.turn * .25f * live, in.turn * -.12f * run); if (r.i("sac") >= 0) { rot("sac", .12f * mv * sin(ph * 2 + 1) + .05f * sin(t * .13f), 0, .1f * mv * cos(ph)); }
        for (int k = 0; k < tail.length; k++) { float a = .5f + k * .5f; rot(tail[k], (.05f * sin(t * .06f - k * .7f + sd) + run * mv * (k == 0 ? .75f : .10f + .12f * sin(ph - k)) + mv * .05f * sin(ph * 2 - k)) * live, (.10f * a * sin(t * .07f - k * .9f + sd) * (1 - mv * .5f) + mv * .10f * sin(ph - k * .8f) - in.turn * .3f) * live, 0); }
        float open = (.05f + .04f * sin(t * .1f + sd) + .16f * run * mv) * live;
        // ---------------------------------------------------------- действие
        float at = in.act, x = in.mix; int ac = in.action; float fwd = 0, lift = 0, sq = 0, armL = 0, armR = 0, armUp = 0, stL = 0;       // armL/R — замах передней лапы (−1 назад … 1 вперёд)
        switch (ac) {
            case BITE -> { float a = env(at, 4, 5, 8), b = env(at - 5, 2.5f, 4, 9); if (four || s == Style.HOP) { fwd = L * (-.16f * a + .42f * b); sq = L * .10f * (a + b * .3f); rot(nec, -.35f * a + .25f * b, 0, 0); rot(hea, -.3f * a + .15f * b, 0, .25f * b); } else { fwd = L * (-.08f * a + .2f * b); rot(spi, -.15f * a + .3f * b, 0, 0); rot(nec, -.2f * a + .35f * b, 0, 0); } open += .75f * env(at, 4, 7.5f, 9); }
            case CLAW_L, CLAW_R -> { float a = env(at, 5, 6, 9), b = env(at - 6, 2.5f, 4, 10); float w = ac == CLAW_L ? 1 : -1; fwd = L * (-.08f * a + .3f * b); rot(spi, .05f * b, w * (-.3f * a + .45f * b), w * .05f * a); rot(che, 0, w * (-.3f * a + .4f * b), 0); rot(nec, 0, w * (.3f * a - .4f * b), 0); if (w > 0) armL = -a + 1.5f * b; else armR = -a + 1.5f * b; open += .5f * Math.max(a, b); }
            case BOTH -> { float a = env(at, 7, 8, 11), b = env(at - 8, 3, 5, 12); fwd = L * (-.1f * a + .3f * b); rot(spi, -.3f * a + .4f * b, 0, 0); rot(nec, -.15f * a, 0, 0); armL = armR = -a + 1.5f * b; armUp = a; open += .7f * Math.max(a, b); }
            case RAM -> { float a = ease(at / 8) * x; rot(che, .16f * a, 0, 0); rot(nec, .62f * a, 0, 0); rot(hea, .42f * a, 0, 0); sq = L * .06f * a; }
            case STOMP -> { float a = env(at, 10, 13, 16), b = env(at - 14, 2, 5, 12); if (!four && s != Style.HOP) { stL = a; rot(pel, -.10f * a + .06f * b, 0, -.16f * a); rot(spi, -.12f * a + .22f * b, 0, .1f * a); off[pel].x += -L * .22f * a; sq = L * .12f * b; } else { rot(pel, -.55f * a + .12f * b, 0, 0); lift = L * .1f * a; armL = armR = a * .8f; sq = L * .14f * b; } open += .6f * a + .3f * b; }
            case SPIT -> { float a = env(at, 12, 14, 16), b = env(at - 14, 2, 4, 12); rot(nec, -.55f * a + .3f * b, 0, 0); rot(hea, -.35f * a + .1f * b, 0, 0); rot("sac", -.3f * a + .4f * b, 0, 0); fwd = L * (-.12f * a + .14f * b); open += .25f * a + .85f * b; }
            case PSI -> { float a = ease(at / 10) * x, k = sin(t * 1.7f) * .03f * a; if (r.arms.isEmpty()) { rot(nec, -.5f * a + k, 0, 0); rot(hea, .2f * a, 0, k); open += .5f * a; } else { armUp = a; rot(spi, -.10f * a, 0, k * .4f); rot(che, -.08f * a, 0, 0); rot(nec, .14f * a, k, 0); rot(hea, .20f * a, 0, k * 2); open += .18f * a; } }
            case HOWL -> { float a = env(at, 9, 36, 46), k = sin(at * .9f) * .03f * a; rot(che, -.10f * a, 0, 0); rot(nec, -.75f * a + k, 0, 0); rot(hea, -.55f * a, 0, 0); open += .6f * a; sq = -L * .03f * a; }
            case ROAR -> { float a = env(at, 7, 24, 34), k = sin(at * 2.4f) * .025f * a; rot(che, .05f * a, 0, 0); rot(nec, .12f * a, k * 2, 0); rot(hea, -.28f * a, k, k); open += .95f * a; sq = L * .10f * a; fwd = L * .06f * a; if (!four && s != Style.HOP) { armL = armR = -.5f * a; armUp = .3f * a; } }
            case LEAP -> { float a = ease(at / 4) * x; rot(pel, -.22f * a, 0, 0); rot(spi, -.1f * a, 0, 0); rot(nec, -.12f * a, 0, 0); armL = armR = 1.1f * a; open += .8f * a; }
            case CROUCH -> { float a = ease(at / 5) * x; sq = L * .30f * a; rot(nec, .12f * a, 0, 0); rot(hea, -.18f * a, 0, 0); rot(che, .10f * a, 0, 0); fwd = -L * .1f * a; off[pel].x += sin(t * .9f) * .012f * L * a; }
            case STUN -> { float a = ease(at / 5) * x; rot(nec, .5f * a, .3f * a * sin(t * .22f), 0); rot(hea, .2f * a, .25f * a * sin(t * .22f - .5f), .2f * a * cos(t * .22f)); rot(pel, 0, 0, .06f * a * sin(t * .16f)); sq = L * .10f * a; open += .3f * a; }
            case EAT -> { float a = ease(at / 14) * x; rot(che, .24f * a, 0, 0); rot(nec, .62f * a + .05f * a * sin(t * .35f), 0, .08f * a * sin(t * .2f)); rot(hea, .45f * a, 0, 0); open += .2f * a * (1 + sin(t * .5f)); sq = L * .08f * a; }
            case DRINK -> { float a = ease(at / 6) * x; armL = armR = .95f * a; armUp = .35f * a; rot(spi, .25f * a, 0, 0); rot(nec, .3f * a, 0, 0); rot(hea, .1f * a + .06f * a * sin(t * .8f), 0, 0); open += .6f * a; }
            default -> { }
        }
        if (in.hurt > 0) { rot(che, -.12f * in.hurt, .10f * in.hurt * (sd % 2 > 1 ? 1 : -1), 0); rot(nec, -.2f * in.hurt, 0, .15f * in.hurt); open += .4f * in.hurt; }
        off[pel].y -= sq; off[pel].z += fwd; off[pel].y += lift;
        // головы в модели чуть повёрнуты — ставим прямо; снорк в движении поднимает колени с земли
        rot(nec, 0, -hy * .5f, 0); rot(hea, 0, -hy * .42f, 0); if (nec2 >= 0) { rot(nec2, .10f * sin(t * .09f + 1) - lp * .1f, -hy2 * .5f + ly * .25f + .12f * sin(t * .037f), 0); rot(hea2, .12f * sin(t * .07f) + lp * .5f - (ac == BITE ? .3f * env(at, 3, 7, 12) : 0), -hy2 * .42f + ly * .3f + .15f * sin(t * .031f + 2), .08f * sin(t * .05f)); }
        float crawl = 0; if (s == Style.CRAWL) { crawl = Math.max(ease(in.speed * 1.4f), ac == CROUCH || ac == LEAP || ac == BITE || ac == ROAR ? 1 : .25f) * live; off[pel].y += crawl * L * .16f; rot(nec, -.12f * crawl, 0, 0); }
        // ---------------------------------------------------------- смерть: валится на бок
        float fall = ease(dead * 1.15f), limp = ease(dead * 1.5f - .3f); if (dead > 0) { float w = sd % 2 > 1 ? 1 : -1; boolean up = !four && s != Style.HOP; if (up) { rot(pel, -1.5f * fall, 0, .12f * w * fall); off[pel].y -= fall * (r.head[pel].y - H * (s == Style.GIANT ? .24f : .085f)); off[pel].z -= fall * H * .08f; } else { q[pel].premul(Q.identity().rotateZ(1.5f * w * fall)); off[pel].y -= fall * (r.head[pel].y - H * (s == Style.PIG || s == Style.GIANT ? .30f : s == Style.CRAWL ? .22f : .16f)); } rot(nec, .22f * limp, 0, (s == Style.DEER ? .55f : -.15f) * w * limp); rot(hea, .1f * limp, 0, -.1f * w * limp); open += .35f * limp; for (int k : tail) rot(k, .1f * limp, 0, 0); }
        rot(jaw, Math.min(1.05f, open) * (s == Style.GIANT ? .35f : s == Style.MAN ? .45f : .62f), 0, 0);
        for (int i = 0; i < n; i++) fk(i);
        // ---------------------------------------------------------- ноги
        float du = duty(s, in.speed), S = stride(s, in.speed) * L; for (Rig.Limb l : r.legs) leg(l, in, s, du, S, mv, run, four, dead, limp, l.side > 0 ? armL : armR, stL, ac == LEAP ? ease(at / 4) * x : Math.max(in.air, 0), l.front); for (Rig.Limb l : r.arms) arm(l, in, s, ph, mv, run, l.side > 0 ? armL : armR, armUp, crawl, du, S, limp, ac == LEAP ? ease(at / 4) * x : in.air, fall);
        for (int i = 0; i < n; i++) if (i > hea) { boolean limb = false; for (Rig.Limb l : r.legs) limb |= i == l.a || i == l.b || i == l.c || i == l.d; for (Rig.Limb l : r.arms) limb |= i == l.a || i == l.b || i == l.c; if (!limb) fk(i); }
    }

    static float frac(float a) { return a - (float) java.lang.Math.floor(a); }
    /** след ступни: (вперёд, вверх, наклон) */
    void path(float p, float du, float S, float lift, Vector3f o) { p = frac(p); if (p < du) { float u = p / du; o.set(0, 0, S * (.5f - u)); E.set(u > .8f ? (u - .8f) * 1.6f : 0, 0, 0); } else { float u = (p - du) / (1 - du); o.set(0, lift * sin(3.1416f * u) * (1 - .25f * u), S * (-.5f + ease(u))); E.set(.32f * (1 - u) + .75f * sin(3.1416f * Math.min(1, u * 1.25f)) - .28f * ease(u * 1.6f - .6f), 0, 0); } }
    static float gait(Style s, Rig.Limb l, float run) { float walk = l.front ? (l.side > 0 ? .75f : .25f) : (l.side > 0 ? 0 : .5f); if (s == Style.HOP) return l.side > 0 ? 0 : .06f; if (s == Style.MAN) return l.side > 0 ? 0 : .5f; float gal = l.front ? (l.side > 0 ? .46f : .60f) : (l.side > 0 ? 1 : .12f + 0); if (!l.front && l.side < 0) return lerp(run, .5f, .12f); return l.front ? lerp(run, walk, gal) : 0; }

    void leg(Rig.Limb l, In in, Style s, float du, float S, float mv, float run, boolean four, float dead, float limp, float swing, float stomp, float air, boolean front) {
        Matrix4f P = m[r.parent[l.a]]; float L = l.len; path(in.phase + gait(s, l, run), du, S, L * (s == Style.GIANT ? .16f : lerp(run, .17f, .30f)), D); float pitch = E.x * mv; float cz = front ? z1 : z0; Vector3f T = new Vector3f(lerp(mv * .8f, l.foot.x, l.foot.x * (run > 0 ? .8f : .92f)), l.foot.y, lerp(mv, l.foot.z, cz)).add(0, D.y * mv, D.z * mv);
        if (s == Style.CRAWL && !front) { T.z += L * .30f * Math.min(1, mv * 2); if (mv == 0 && (in.action == CROUCH || in.action == BITE || in.action == ROAR)) T.z += L * .2f; } float fixed = 1;
        if (swing != 0 && front) { float a = Math.clamp(-1, 1.5f, swing); if (a < 0) T.add(0, L * .45f * -a, -L * .15f * a * -1); else T.add(l.side * -L * .12f * a, L * .42f * a * (1.5f - a) * 1.2f + L * .06f, L * .75f * a); pitch += a < 0 ? .9f * -a : -.4f * a; }
        if (stomp > 0 && l.side > 0 && !front) { T.y += L * .42f * stomp; T.z += L * .22f * stomp; pitch += -.25f * stomp; }
        if (air > 0) { A.set(l.foot); P.transformPosition(A); float k = front ? 1 : -1; A.add(0, front ? L * .28f : L * .10f, k * L * (front ? .42f : .55f)); T.lerp(A, air); pitch = lerp(air, pitch, front ? -.2f : .9f); }
        Quaternionf pw = P.getNormalizedRotation(new Quaternionf());
        if (dead > 0) { A.set(l.foot); A.y += L * .06f; A.z += (front ? .06f : -.05f) * L; P.transformPosition(A); if (A.y < .05f * L) A.y = .05f * L; T.lerp(A, ease(dead * 2.2f)); fixed = 1 - ease(dead * 2.2f); }
        // наклон ступни: стопа держится земли, голень (плюсна) чуть следует за шагом
        Quaternionf fq = new Quaternionf().rotateX(pitch).slerp(pw, 1 - fixed); Vector3f ank = new Vector3f(T);
        if (l.d >= 0) { float lean = Math.clamp(-.7f, .7f, (T.z - l.foot.z) / L * -.9f) * fixed; Quaternionf hq = new Quaternionf(fq).rotateX(lean * .6f + pitch * .25f); A.set(l.ankle).sub(l.foot); hq.transform(A); ank.add(A); two(l, P, pw, ank, limp); Vector3f hock = new Vector3f(l.ankle); m[l.b].transformPosition(hock); B.set(T).sub(hock); aim(l.c, l.b, hock, C.set(l.foot).sub(l.ankle), B); Vector3f ft = new Vector3f(l.foot); m[l.c].transformPosition(ft); place(l.d, ft, fq); }
        else { two(l, P, pw, ank, limp); Vector3f a = new Vector3f(l.ankle); m[l.b].transformPosition(a); if (l.c >= 0) place(l.c, a, fq); }
    }
    /** две кости: от бедра к щиколотке, колено — туда же, куда смотрит в покое */
    void two(Rig.Limb l, Matrix4f P, Quaternionf pw, Vector3f to, float limp) {
        Vector3f h = P.transformPosition(new Vector3f(l.hip)); float a = l.hip.distance(l.knee), b = l.knee.distance(l.ankle); Vector3f d = new Vector3f(to).sub(h); float c = Math.max(1e-4f, d.length()), max = (a + b) * .997f, min = Math.abs(a - b) + .12f * Math.min(a, b); float cc = Math.clamp(min, max, c); d.div(c);
        Vector3f rest = new Vector3f(l.ankle).sub(l.hip).normalize(), pole = new Vector3f(l.knee).sub(l.hip); pole.sub(new Vector3f(rest).mul(pole.dot(rest))); if (pole.length() < .02f * a) pole.set(0, 0, l.front ? -1 : 1); pole.normalize(); if (Math.abs(pole.x) > .5f) { pole.x *= .5f; pole.normalize(); } pw.transform(pole); pole.sub(new Vector3f(d).mul(pole.dot(d))); if (pole.lengthSquared() < 1e-6f) pole.set(0, 0, 1); pole.normalize();
        float ca = Math.clamp(-1, 1, (a * a + cc * cc - b * b) / (2 * a * cc)), sa = (float) java.lang.Math.sqrt(1 - ca * ca); Vector3f k = new Vector3f(h).add(new Vector3f(d).mul(a * ca)).add(new Vector3f(pole).mul(a * sa));
        aim(l.a, r.parent[l.a], h, new Vector3f(l.knee).sub(l.hip), new Vector3f(k).sub(h)); Vector3f e = new Vector3f(h).add(new Vector3f(d).mul(cc)); aim(l.b, l.a, k, new Vector3f(l.ankle).sub(l.knee), e.sub(k));
    }
    /** кость i стоит началом в at и направлена вдоль to */
    void aim(int i, int par, Vector3f at, Vector3f rest, Vector3f to) { m[par].getNormalizedRotation(W); Vector3f a = W.transform(new Vector3f(rest)).normalize(), b = new Vector3f(to).normalize(); Quaternionf f = new Quaternionf().rotationTo(a, b).mul(W); place(i, at, f); }
    void place(int i, Vector3f at, Quaternionf f) { Vector3f h = r.head[i]; m[i].translation(at).rotate(f).translate(-h.x, -h.y, -h.z); }

    void arm(Rig.Limb l, In in, Style s, float ph, float mv, float run, float swing, float up, float crawl, float du, float S, float limp, float air, float fall) {
        Matrix4f P = m[r.parent[l.a]]; Quaternionf pw = P.getNormalizedRotation(new Quaternionf()); int w = l.side;
        if (crawl > .02f && s == Style.CRAWL) {              // руки идут по земле, как передние ноги
            path(in.phase + gait(s, l, run), du, S, l.len * .22f, D); Vector3f T = new Vector3f(l.foot.x * .72f, r.height * .09f, r.leg * .62f).add(0, D.y * mv, D.z * mv); float hand = -.2f + E.x * mv * .6f; Vector3f h = P.transformPosition(new Vector3f(l.ankle)); if (swing != 0) { T.add(0, l.len * .5f * Math.min(1, Math.abs(swing)), swing > 0 ? l.len * .55f * swing : 0); } if (air > 0) { A.set(l.foot.x * .5f, 0, 0); A.y = P.transformPosition(new Vector3f(l.hip)).y - l.len * .1f; A.z = P.transformPosition(new Vector3f(l.hip)).z + l.len * .95f; T.lerp(A, air); hand = -.9f * air; }
            T.lerp(h, 1 - crawl); if (T.y < r.height * .11f) T.y = r.height * .11f; two(l, P, pw, T, limp); Vector3f a = new Vector3f(l.ankle); m[l.b].transformPosition(a); Vector3f d = new Vector3f(0, -.35f + (hand < -.5f ? .4f : 0), 1).normalize(); Vector3f rd = m[l.b].getNormalizedRotation(new Quaternionf()).transform(new Vector3f(l.tip).sub(l.ankle)).normalize(); aim(l.c, l.b, a, new Vector3f(l.tip).sub(l.ankle), rd.lerp(d, crawl * .85f)); return;
        }
        float sw = mv * (s == Style.GIANT ? .15f : lerp(run, .32f, .75f)) * sin(ph + (w > 0 ? 3.1416f : 0)) * 1f, br = .03f * sin(in.time * .085f + in.seed); Quaternionf a = q[l.a].identity(), b = q[l.b].identity(), c = l.c >= 0 ? q[l.c].identity() : new Quaternionf(); float in1 = s == Style.MAN ? -.24f * w : 0;
        float bend = run * mv * .8f + .15f; a.rotateZ(in1 + br * w); a.rotateX(-sw - .1f * run * mv); b.rotateX(-bend * (s == Style.GIANT ? .3f : 1));
        if (swing != 0) { if (swing < 0) { a.rotateX(-1.6f * -swing).rotateZ(w * .5f * -swing); b.rotateX(-1.2f * -swing); } else { a.rotateX(-1.35f * Math.min(1, swing)).rotateZ(-w * .35f * swing); b.rotateX(-.25f); c.rotateX(.3f * swing); } }
        if (up > 0 && s != Style.GIANT) { boolean head = in.action == PSI; a.rotateZ(w * (head ? .55f : .3f) * up); a.rotateX((head ? -1.35f : -1.7f) * up); b.rotateX((head ? -2.0f : -.6f) * up); }
        if (fall > 0) { a.slerp(new Quaternionf().rotateZ(w * .5f), fall); b.slerp(new Quaternionf().rotateX(-.3f), fall); }
        fk(l.a); fk(l.b); if (l.c >= 0) fk(l.c);
    }

    /** вершины уровня k в позе: pos и nrm по 3 числа */
    public static void skin(Rig.Lod l, Matrix4f[] M, float[] pos, float[] nrm) {
        for (int v = 0; v < l.nv; v++) {
            float x = l.pos[v * 3], y = l.pos[v * 3 + 1], z = l.pos[v * 3 + 2], a = l.nrm[v * 3], b = l.nrm[v * 3 + 1], c = l.nrm[v * 3 + 2], X = 0, Y = 0, Z = 0, U = 0, V = 0, W = 0; for (int k = 0; k < 4; k++) { int wt = l.bw[v * 4 + k] & 255; if (wt == 0) break; float w = wt / 255f; Matrix4f m = M[l.bi[v * 4 + k] & 255]; X += w * (m.m00() * x + m.m10() * y + m.m20() * z + m.m30()); Y += w * (m.m01() * x + m.m11() * y + m.m21() * z + m.m31()); Z += w * (m.m02() * x + m.m12() * y + m.m22() * z + m.m32()); U += w * (m.m00() * a + m.m10() * b + m.m20() * c); V += w * (m.m01() * a + m.m11() * b + m.m21() * c); W += w * (m.m02() * a + m.m12() * b + m.m22() * c); }
            float q = 1 / (float) java.lang.Math.sqrt(U * U + V * V + W * W + 1e-9f); pos[v * 3] = X; pos[v * 3 + 1] = Y; pos[v * 3 + 2] = Z; nrm[v * 3] = U * q; nrm[v * 3 + 1] = V * q; nrm[v * 3 + 2] = W * q;
        }
    }
}
