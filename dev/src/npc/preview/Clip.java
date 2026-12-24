import org.joml.*;
import ru.tvink.stalnpc.ai.client.*;
import java.lang.Math;
import java.util.*;

/** Проходы сквозь тело: играет те же сценарии, что Smooth, и меряет, насколько глубоко (точек модели) пушка и предплечья заходят в голову, грудь, ноги, и достаёт ли кисть до оружия. java Clip [сценарий] */
public class Clip {
    static final String[] N = {"пушка/голова", "пушка/грудь", "пушка/нога", "рука/голова", "рука/грудь", "пр.кисть", "лев.кисть", "пушка/пол", "приклад/плечо"};
    public static void main(String[] a) throws Exception { System.setOut(new java.io.PrintStream(System.out, true, "UTF-8")); String only = a.length > 0 ? a[0] : null; float dt = 1 / 60f;
        String[][] G = {{"ak47", "8"}, {"ai_awp", "9"}, {"hk_mp5a5", "6"}, {"m870", "8.5"}, {"pkm", "9"}, {"glock_17", "0"}}; float total = 0;
        LinkedHashMap<String, Object[]> L = new LinkedHashMap<>(Smooth.L); L.put("стоит в патруле", new Object[]{2f, (Smooth.S) (p, t) -> { }}); L.put("настороже", new Object[]{2f, (Smooth.S) (p, t) -> p.state = 1}); L.put("целится", new Object[]{2f, (Smooth.S) (p, t) -> p.state = 2}); L.put("целится вниз/вверх", new Object[]{4f, (Smooth.S) (p, t) -> { p.state = 2; p.headPitch = (float) Math.sin(t * 1.6) * .7f; }}); L.put("за укрытием", new Object[]{2f, (Smooth.S) (p, t) -> { p.state = 1; p.crouch = true; }}); L.put("сидит", new Object[]{2f, (Smooth.S) (p, t) -> { p.state = 6; p.crouch = true; }}); L.put("не глядя", new Object[]{3f, (Smooth.S) (p, t) -> { p.state = t > .5f && t < 2 ? 2 : 1; p.flags = p.state == 2 ? 16 : 0; p.crouch = t < .5f || t > 2; }});
        for (var en : L.entrySet()) { if (only != null && !en.getKey().contains(only)) continue; if (en.getKey().equals("гибель")) continue;
            float[] W = new float[9]; String[] who = new String[9]; float len = (float) en.getValue()[0]; Smooth.S s = (Smooth.S) en.getValue()[1]; double sum = 0; int cnt = 0;
            for (String[] g : G) { boolean pistol = g[0].equals("glock_17"), lg = g[0].equals("ai_awp") || g[0].equals("m870") || g[0].equals("pkm"); GunShape sh = GunShape.of(g[0], pistol, lg);
                NpcPose p = new NpcPose(); p.human(false); p.gun = true; p.pistol = pistol; p.longGun = lg; p.gunId = g[0]; p.support = Float.parseFloat(g[1]); p.seed = 3; p.update(5);
                for (int i = 0; i < 200; i++) { zero(p); s.at(p, 0); p.update(dt); }
                for (float t = 0; t < len; t += dt) { zero(p); s.at(p, t); p.update(dt); float[] c = Clip0.one(p, sh, g[0].equals("glock_17")); for (int k = 0; k < 9; k++) { if (c[k] > W[k]) { W[k] = c[k]; who[k] = String.format("%s@%.2f", g[0], t); } if (k < 5) sum += Math.max(0, c[k] - .5f); } cnt++; }
            }
            total += sum / cnt; StringBuilder b = new StringBuilder(); for (int k = 0; k < 9; k++) if (W[k] > .6f) b.append(String.format("%s %.1f (%s)  ", N[k], W[k], who[k])); System.out.printf("%-24s ср %.2f | %s%n", en.getKey(), sum / cnt, b);
        }
        System.out.printf("--- всего %.1f%n", total);
    }
    static void zero(NpcPose p) { p.speed = 0; p.moveYaw = 0; p.flags = 0; p.state = 0; p.crouch = false; p.headYaw = 0; p.headPitch = 0; p.air = false; p.force = 0; p.turn = 0; p.dead = -1; }
}
