import org.joml.*;
import ru.tvink.stalnpc.ai.client.NpcPose;
import java.lang.Math;
import java.util.*;

/**
 * Измеритель анимаций: проигрывает сценарии (смена состояний, шаг, повороты — как в игре: скорость меняется по тикам) и ищет, где движение портится.
 * java Smooth [box|man|both] [сценарий] — на каждую часть тела: рывок (насколько за кадр 1/60 с сменилась скорость, пикселей/с), когда; скольжение опорной стопы; провал в пол; кисть мимо оружия.
 * Норма: рывок до 60 (удары, выстрелы и падение — больше), скольжение до 12 % скорости, под полом не глубже 0,4.
 */
public class Smooth {
    interface S { void at(NpcPose p, float t); }
    static final LinkedHashMap<String, Object[]> L = new LinkedHashMap<>();
    static void add(String n, float len, S s) { L.put(n, new Object[]{len, s}); }
    static float ramp(float t, float a, float b, float v0, float v1) { float k = Math.max(0, Math.min(1, (t - a) / (b - a))); return v0 + (v1 - v0) * k; }
    static float tk(float t) { return (float) Math.floor(t * 20) / 20; }          // скорость меняется раз в тик
    static {
        add("шаг и стоп", 4, (p, t) -> { t = tk(t); p.speed = ramp(t, .5f, .7f, 0, .11f) - ramp(t, 2.5f, 2.7f, 0, .11f); });
        add("шаг → бег → стоп", 6, (p, t) -> { t = tk(t); p.state = 1; p.speed = ramp(t, .5f, .7f, 0, .11f) + ramp(t, 2, 2.4f, 0, .16f) - ramp(t, 4.5f, 4.7f, 0, .27f); });
        add("вскинул и опустил", 4, (p, t) -> p.state = t < .5f ? 0 : t < 1.5f ? 1 : t < 2.5f ? 2 : t < 3.2f ? 1 : 0);
        add("с колена и встал", 4, (p, t) -> { p.state = 2; p.crouch = t > .5f && t < 2.2f; });
        add("присел на ходу", 4, (p, t) -> { p.state = 2; p.speed = .1f; p.crouch = t > 1 && t < 2.5f; });
        add("стреляя боком", 5, (p, t) -> { p.state = 2; p.speed = .12f; p.moveYaw = t < 1 ? 0 : t < 2 ? 1.5f : t < 3 ? -1.5f : t < 4 ? 3.1f : 0; });
        add("поворот хода назад", 5, (p, t) -> { p.state = 2; p.speed = .1f; p.moveYaw = (float) Math.sin(t * 1.5f) * 3.1f; });
        add("из-за угла", 5, (p, t) -> { boolean out = t > 1 && t < 2.6f; p.state = out ? 2 : 1; p.crouch = !out; p.flags = out ? 4 : 0; float s = tk(t); p.speed = s >= 1 && s < 1.25f || s >= 2.6f && s < 2.85f ? .1f : 0; p.moveYaw = s < 2 ? -1.5f : 1.5f; });
        add("перезарядка", 5, (p, t) -> { p.state = t > .5f && t < 3 ? 3 : 2; p.reloadLen = 2.5f; });
        add("перезарядка патронами", 5, (p, t) -> { p.state = t > .5f && t < 3.5f ? 3 : 2; p.reloadLen = 3; p.shells = true; });
        add("перезарядка на бегу", 5, (p, t) -> { p.state = t > .5f && t < 3 ? 3 : 1; p.speed = .2f; });
        add("лечение", 5, (p, t) -> { p.crouch = t > .3f && t < 4; p.state = t > .5f && t < 3.8f ? 4 : 1; });
        add("сел и встал", 6, (p, t) -> { p.state = t > .5f && t < 4 ? 6 : 0; p.crouch = p.state == 6; });
        add("граната", 3, (p, t) -> p.state = t > .5f && t < 1.4f ? 8 : 2);
        add("сдача", 4, (p, t) -> p.state = t > .5f && t < 2.5f ? 5 : 1);
        add("паника", 4, (p, t) -> { p.state = t > .5f && t < 2.5f ? 7 : 2; p.speed = t > .5f && t < 2 ? .25f : 0; });
        add("обыск", 4, (p, t) -> { p.state = t > .5f && t < 3 ? 9 : 0; p.crouch = p.state == 9; });
        for (int g = 1; g < 9; g++) { int k = g; add("жест " + g, 4, (p, t) -> { p.state = k > 5 ? 6 : 0; p.crouch = k > 5; p.force = t > .5f && t < 3 ? k : 0; }); }
        add("поворот на месте", 4, (p, t) -> p.turn = t > .5f && t < 1.3f ? .035f : 0);
        add("поворот с прицелом", 4, (p, t) -> { p.state = 2; p.turn = t > .5f && t < 1.1f ? .05f : 0; p.headYaw = t > .4f && t < 1.1f ? .6f : 0; });
        add("вираж на бегу", 4, (p, t) -> { p.state = 1; p.speed = .25f; p.turn = t > 1 && t < 1.8f ? .04f : 0; });
        add("прыжок", 3, (p, t) -> { p.speed = .15f; float s = tk(t); p.air = s >= .8f && s < 1.35f; p.vy = p.air ? .42f - (s - .8f) * 1.55f : 0; });
        add("очередь", 2, (p, t) -> { p.state = 2; if (t > .5f && t < 1.2f && Math.floor(t * 10) != Math.floor((t - 1 / 60f) * 10)) p.shot(); });
        add("попадание", 2, (p, t) -> { p.state = 2; if (Math.abs(t - .5f) < .009f) p.hit(); });
        add("лечь и встать", 5, (p, t) -> { p.prone = p.box ? 0 : lie(t); });
        add("лечь с оружием", 5, (p, t) -> { p.state = 1; p.prone = p.box ? 0 : lie(t); });
        add("ползком", 5, (p, t) -> { p.prone = p.box ? 0 : lie(Math.min(t, 2)); p.speed = t > 2 && t < 4 ? .055f : 0; });
        add("выглянул влево и вправо", 4, (p, t) -> { p.state = 2; float a = t < 1.6f ? Math.max(0, Math.min(1, Math.min((t - .5f) / .3f, (1.5f - t) / .3f))) : -Math.max(0, Math.min(1, Math.min((t - 1.9f) / .3f, (3f - t) / .3f))), b = Math.abs(a); p.leanIn = Math.signum(a) * b * b * (3 - 2 * b); });
        add("хромает", 4, (p, t) -> { p.speed = .08f; p.flags = 1; });
        add("гибель", 2, (p, t) -> { p.state = 2; if (t > .5f) { p.state = 0; if (p.box) p.dead = t - .5f; } });
    }
    static float lie(float t) { float u = Math.max(0, Math.min(1, t < 2.5f ? (t - .5f) / .95f : 1 - (t - 3) / .90f)); return .35f * u + .65f * u * u * (3 - 2 * u); }
    static final String[] P = {"голова", "грудь", "таз", "лок. пр", "лок. лев", "кисть пр", "кисть лев", "стопа пр", "стопа лев", "ствол"};

    /** точки тела в осях корпуса */
    static Vector3f[] points(NpcPose p, boolean man) {
        float e = p.elbow, h = p.palm, k = p.knee, leg = man ? 13.15f : 12;
        Vector3f[] r = new Vector3f[10]; r[0] = p.matrix(0).transformPosition(new Vector3f(0, -4, 0)); r[1] = p.matrix(1).transformPosition(new Vector3f(0, 2, 0));
        r[2] = man ? new Vector3f(p.bend[7], p.bend[8], p.bend[9]).add(new Vector3f(0, 11.2f, 0).rotate(new Quaternionf().rotationZYX(p.bend[12], p.bend[11], p.bend[10]))) : p.matrix(1).transformPosition(new Vector3f(0, 12, 0));
        for (int i = 0; i < 2; i++) {
            r[3 + i] = p.matrix(2 + i).transformPosition(new Vector3f(0, e, 0)); int o = 17 + i * 7;
            r[5 + i] = man ? new Vector3f(i == 1 ? -p.bend[o] : p.bend[o], p.bend[o + 1], p.bend[o + 2]) : p.matrix(2 + i).translate(0, e, 0).rotateX(-p.bend[2 + i]).transformPosition(new Vector3f(0, h - e, 0));
            r[7 + i] = p.matrix(4 + i).translate(0, k, 0).rotateX(p.bend[4 + i]).transformPosition(new Vector3f(0, leg - k, 0));
        }
        r[9] = p.gunM.transformPosition(new Vector3f(0, 0, -16)); return r;
    }
    public static void main(String[] a) throws Exception { System.setOut(new java.io.PrintStream(System.out, true, "UTF-8"));
        String who = a.length > 0 ? a[0] : "both", only = a.length > 1 ? a[1] : null; float dt = 1 / 60f;
        for (int m = 0; m < 2; m++) {
            boolean man = m == 1; if (who.equals("box") && man || who.equals("man") && !man) continue;
            System.out.println(man ? "\n=== ЧЕЛОВЕК" : "\n=== КОРОБОЧНАЯ МОДЕЛЬ"); float sum = 0; int bad = 0;
            for (var en : L.entrySet()) {
                if (only != null && !en.getKey().contains(only)) continue;
                float len = (float) en.getValue()[0]; S s = (S) en.getValue()[1]; NpcPose p = new NpcPose(); p.human(man); p.gun = true; p.gunId = "akm"; p.seed = 3; p.support = 8; p.update(5); for (int i = 0; i < 240; i++) { p.speed = 0; p.flags = 0; p.crouch = false; p.state = 0; p.turn = 0; p.dead = -1; s.at(p, 0); p.update(dt); }
                Vector3f[] o = null, v = null; float[] worst = new float[10], when = new float[10]; float slide = 0, way = 0, deep = 0, deepT = 0, off = 0, offT = 0, vmax = 0; Vector3f root = new Vector3f(); float ry = 0, pxb = man ? 16.57f : 17.07f;
                for (float t = 0; t < len; t += dt) {
                    p.speed = 0; p.moveYaw = 0; p.flags = 0; p.state = 0; p.crouch = false; p.headYaw = 0; p.air = false; p.force = 0; s.at(p, t); float turn = p.turn; boolean dying = p.dead >= 0; p.update(dt); if (man && en.getKey().equals("гибель") && t > .5f) p.die(t - .5f, 7);
                    ry += turn; root.add(new Vector3f(-(float) Math.sin(p.moveYaw), 0, -(float) Math.cos(p.moveYaw)).rotateY(-ry).mul(p.speed * 20 * dt * pxb));
                    Vector3f[] c = points(p, man); Vector3f[] w = new Vector3f[10]; for (int i = 0; i < 10; i++) { w[i] = new Vector3f(c[i]).rotateY(-ry); if (i == 7 || i == 8) w[i].add(root); }
                    if (o != null) { Vector3f[] n = new Vector3f[10]; for (int i = 0; i < 10; i++) { n[i] = new Vector3f(w[i]).sub(o[i]).div(dt); if (v != null) { float d = n[i].distance(v[i]); if (d > worst[i]) { worst[i] = d; when[i] = t; } } }
                        for (int i = 7; i < 9; i++) { float low = Math.max(c[7].y, c[8].y); boolean st = c[i].y > low - .25f && c[i].y > (man ? 22.2f : 23.2f) && !p.air && p.dead < 0; float hv = (float) Math.hypot(n[i].x, n[i].z), gv = p.speed * 20 * pxb; if (st && gv > 5) { slide += hv; way += gv; } }
                        v = n; }
                    for (int i = 0; i < 10; i++) if (i != 9 && c[i].y - 24 > deep) { deep = c[i].y - 24; deepT = t; }
                    o = w;
                }
                StringBuilder b = new StringBuilder(); Integer[] id = new Integer[10]; for (int i = 0; i < 10; i++) id[i] = i; Arrays.sort(id, (x, y) -> Float.compare(worst[y], worst[x])); for (int i = 0; i < 5; i++) b.append(String.format("%s %.0f@%.2f  ", P[id[i]], worst[id[i]], when[id[i]]));
                sum += worst[id[0]]; if (worst[id[0]] > 60) bad++;
                System.out.printf("%-24s рывок: %s| скольз. %.0f%% | пол +%.1f@%.2f%n", en.getKey(), b, way > 0 ? slide / way * 100 : 0, deep, deepT);
            }
            System.out.printf("--- сумма %.0f, сценариев с рывком > 60: %d%n", sum, bad);
        }
    }
}
