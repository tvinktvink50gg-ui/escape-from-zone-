package ru.tvink.stalnpc.ai.client;

import org.joml.Matrix4f;
import org.joml.Vector3f;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.HashMap;
import java.util.Map;

/**
 * Форма пушки и тела — чтобы оружие не проходило сквозь голову, грудь и ноги (NpcPose.clear) и сквозь блоки (NpcAnim).
 * Пушка — профиль: на каждую точку модели от дула (z < 0) до приклада (z > 0) верх и низ относительно рукоятки. gunshape.txt делает preview/gunshape.py по пакам TACZ.
 * Тело — ящики по размеру костюмов (бронекостюм толще голой модели: грудь до −4,4, голова ±4,9).
 */
public final class GunShape {
    /** z0 — дуло, butt — конец приклада; top/low — верх и низ среза i (z = z0 + i) */
    public final int z0, butt; public final float[] top, low; public final Vector3f[] pts;
    private GunShape(int z0, float[] top, float[] low) {
        this.z0 = z0; this.top = top; this.low = low; butt = z0 + top.length - 1; java.util.ArrayList<Vector3f> p = new java.util.ArrayList<>();
        for (int i = 0; i < top.length; i++) if (i % 2 == 0 || i == top.length - 1) for (int s = -1; s < 2; s += 2) { p.add(new Vector3f(s * .7f, top[i], z0 + i)); p.add(new Vector3f(s * .7f, low[i], z0 + i)); }
        pts = p.toArray(new Vector3f[0]);
    }
    private static Map<String, GunShape> all;
    public static GunShape of(String id, boolean pistol, boolean longGun) {
        if (all == null) {
            all = new HashMap<>();
            try (var in = GunShape.class.getResourceAsStream("/gunshape.txt"); var r = new BufferedReader(new InputStreamReader(in))) {
                for (String l; (l = r.readLine()) != null; ) { String[] a = l.trim().split(" "); if (a.length < 4) continue; float[] t = new float[a.length - 2], b = new float[t.length]; for (int i = 0; i < t.length; i++) { int c = a[i + 2].indexOf(','); t[i] = Float.parseFloat(a[i + 2].substring(0, c)); b[i] = Float.parseFloat(a[i + 2].substring(c + 1)); } all.put(a[0], new GunShape(Integer.parseInt(a[1]), t, b)); }
            } catch (Exception e) { System.err.println("gunshape.txt: " + e); }
            all.put("", plain(-16, 9)); all.put("+", plain(-24, 10)); all.put("-", plain(-5, 3));
        }
        String n = id == null ? "" : id.substring(id.indexOf(':') + 1); GunShape g = id == null || !id.startsWith("zone:") ? all.get(n) : null; if (g != null) return g;
        if (id != null && id.startsWith("zone:")) { String k = "z:" + n; if ((g = all.get(k)) != null) return g; Holds.Gun h = Holds.of(id); if (h != null) { all.put(k, g = plain(Math.round(-Math.abs(h.muzzle())), pistol ? 3 : Math.max(2, Math.round(Math.abs(h.buttZ()))))); return g; } }
        return all.get(pistol ? "-" : longGun ? "+" : "");
    }
    private static GunShape plain(int z0, int butt) { float[] t = new float[butt - z0 + 1], b = new float[t.length]; for (int i = 0; i < t.length; i++) { int z = z0 + i; t[i] = z > 3 ? -1.2f : -2.4f; b[i] = z < -9 ? -.5f : z < -3 ? 3.2f : z < 3 ? 2.4f : 1.8f; } return new GunShape(z0, t, b); }

    /** ящики в осях костей: x0 x1 y0 y1 z0 z1 */
    public static final float[] CHEST = {-4.7f, 4.7f, -.6f, 12.4f, -4.3f, 3.1f}, HEAD = {-4.9f, 4.9f, -9.4f, .2f, -5.1f, 5.1f}, THIGH = {-2.4f, 2.4f, 0, 6, -3.0f, 2.5f}, SHIN = {-2.4f, 2.4f, 0, 6, -3.0f, 2.5f};
    /** глубина точки в ящике (0 — снаружи) */
    public static float depth(float[] b, Vector3f p) { float d = Math.min(Math.min(p.x - b[0], b[1] - p.x), Math.min(Math.min(p.y - b[2], b[3] - p.y), Math.min(p.z - b[4], b[5] - p.z))); return Math.max(0, d); }
}
