package ru.tvink.stalface.client;

import net.minecraft.Util;
import net.minecraft.util.Mth;

import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;

/**
 * Лицо под маской и шлемом. Лиц пятнадцать, маска одна на всех, поэтому не маску раздуваем, а кожу и волосы поджимаем под неё:
 * карта «где ближайшая наружная поверхность снаряжения» вокруг головы, и всё, что выше неё, опускается чуть ниже. Открытые места не трогаем.
 */
final class Under {
    private Under() {}
    private static final int W = 192, H = 150; private static final float TOP = -.34f, ZC = -.022f, CELL = .0082f, UPV = 52;      // выше TOP — купол, ниже — цилиндр вдоль шеи
    private record Key(Head h, String on, int l) {}
    private static final Map<Key, CompletableFuture<Head.Part[]>> ALL = new LinkedHashMap<>(64, .75f, true);
    private static final Map<String, float[]> MAPS = new java.util.concurrent.ConcurrentHashMap<>();

    /** части головы, поджатые под снаряжение on (формы через «+»); null — ещё считается */
    static Head.Part[] of(Head h, String on, int l) {
        Key k = new Key(h, on, l); var f = ALL.get(k);
        if (f == null) {
            String mk = on + "/" + l; List<float[]> g = MAPS.containsKey(mk) ? null : Faces.gearGeo(on, l);
            ALL.put(k, f = CompletableFuture.supplyAsync(() -> { float[] m = MAPS.computeIfAbsent(mk, q -> map(g)); Head.Part[] a = h.lod[l], r = new Head.Part[a.length]; for (int i = 0; i < a.length; i++) r[i] = a[i].kind() == 0 || a[i].kind() == 4 ? new Head.Part(a[i].kind(), press(a[i].v(), m, l), a[i].bi(), a[i].bd(), new Gpu.Mesh[1]) : a[i]; return r; }, Util.backgroundExecutor()));
            if (ALL.size() > 72) { var it = ALL.entrySet().iterator(); var old = it.next(); if (old.getValue() != f && old.getValue().isDone()) { free(old.getKey(), old.getValue()); it.remove(); } }
        }
        try { return f.getNow(null); } catch (Exception e) { ru.tvink.stalface.StalFace.LOG.error("лицо под маской {}", on, e); ALL.put(k, CompletableFuture.completedFuture(h.lod[l])); return h.lod[l]; }
    }
    private static void free(Key k, CompletableFuture<Head.Part[]> f) { Head.Part[] r; try { r = f.getNow(null); } catch (Exception e) { return; } if (r == null) return; Head.Part[] a = k.h.lod[k.l]; for (int i = 0; i < r.length; i++) if (r[i] != a[i] && r[i].gpu()[0] != null) r[i].gpu()[0].free(); }
    static void clear() { ALL.forEach(Under::free); ALL.clear(); MAPS.clear(); }

    /** u, v, r: место на карте и расстояние от оси головы */
    private static void at(float x, float y, float z, float[] o) {
        z -= ZC; float h = (float) Math.sqrt(x * x + z * z); o[0] = (float) (Math.atan2(z, x) / Mth.TWO_PI + .5) * W;
        if (y > TOP) { o[1] = UPV + (y - TOP) / CELL; o[2] = h; } else { float d = TOP - y; o[2] = (float) Math.sqrt(h * h + d * d); o[1] = UPV - (float) Math.atan2(d, h) / Mth.HALF_PI * UPV; }
    }
    private static float[] map(List<float[]> geo) {
        float[] m = new float[W * H]; Arrays.fill(m, 9); float[] q = new float[3];
        for (float[] a : geo) for (int i = 0; i + 32 <= a.length; i += 32) {                                        // четвёрка с повторённой третьей вершиной — треугольник
            float e = 0; for (int k = 0; k < 3; k++) { int s = i + k * 8, t = i + (k + 1) % 3 * 8; float dx = a[s] - a[t], dy = a[s + 1] - a[t + 1], dz = a[s + 2] - a[t + 2]; e = Math.max(e, dx * dx + dy * dy + dz * dz); }
            int n = Math.min(40, 1 + (int) (Math.sqrt(e) / .0045f));
            for (int u = 0; u <= n; u++) for (int v = 0; v <= n - u; v++) {
                float b = u / (float) n, c = v / (float) n, d = 1 - b - c, x = a[i] * d + a[i + 8] * b + a[i + 16] * c, y = a[i + 1] * d + a[i + 9] * b + a[i + 17] * c, z = a[i + 2] * d + a[i + 10] * b + a[i + 18] * c;
                float nx = a[i + 3] * d + a[i + 11] * b + a[i + 19] * c, ny = a[i + 4] * d + a[i + 12] * b + a[i + 20] * c, nz = a[i + 5] * d + a[i + 13] * b + a[i + 21] * c, ry = y > TOP ? 0 : y - TOP, rz = z - ZC, l = (float) Math.sqrt((x * x + ry * ry + rz * rz) * (nx * nx + ny * ny + nz * nz));
                if (l < 1e-6f || (x * nx + ry * ny + rz * nz) / l < .25f) continue;                                    // только наружная сторона
                at(x, y, z, q); int U = Math.floorMod((int) q[0], W), V = (int) q[1]; if (V < 0 || V >= H) continue; m[V * W + U] = Math.min(m[V * W + U], q[2]);
            }
        }
        float[] r = new float[W * H]; for (int v = 0; v < H; v++) for (int u = 0; u < W; u++) { float k = 9; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) if (v + j >= 0 && v + j < H) k = Math.min(k, m[(v + j) * W + Math.floorMod(u + i, W)]); r[v * W + u] = k; }
        return r;
    }
    private static float[] press(float[] v, float[] m, int l) {
        float[] r = v.clone(), q = new float[3]; float gap = l == 0 ? .0065f : l == 1 ? .011f : .017f;
        for (int i = 0; i < r.length; i += 8) {
            at(r[i], r[i + 1], r[i + 2], q); int V = (int) q[1]; if (V < 0 || V >= H || q[2] < 1e-4f) continue; float to = m[V * W + Math.floorMod((int) q[0], W)] - gap; if (q[2] <= to) continue;
            float k = Math.max(.70f, to / q[2]); r[i] *= k; r[i + 2] = ZC + (r[i + 2] - ZC) * k; if (r[i + 1] < TOP) r[i + 1] = TOP + (r[i + 1] - TOP) * k;
        }
        return r;
    }
}
