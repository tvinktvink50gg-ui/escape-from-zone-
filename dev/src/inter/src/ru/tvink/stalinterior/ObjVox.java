package ru.tvink.stalinterior;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

/** Читает .obj (+ .mtl и текстуры) и превращает поверхность модели в цветные воксели. */
public final class ObjVox {
    private ObjVox() {}

    static final class Mat { float r = 1, g = 1, b = 1; BufferedImage tex; }

    /** результат: ключ — упакованные координаты вокселя, значение — цвет ARGB */
    public static final class Result {
        public final Map<Long, Integer> vox = new HashMap<>();
        public int sx, sy, sz;
        public static long key(int x, int y, int z) { return ((long) (x + 4096) << 40) | ((long) (y + 4096) << 20) | (z + 4096); }
        public static int kx(long k) { return (int) (k >>> 40) - 4096; }
        public static int ky(long k) { return (int) ((k >>> 20) & 0xFFFFF) - 4096; }
        public static int kz(long k) { return (int) (k & 0xFFFFF) - 4096; }
    }

    /** heightVox — высота модели в вокселях (блоки × сетка) */
    public static Result load(Path obj, int heightVox) throws Exception {
        List<float[]> v = new ArrayList<>(), vt = new ArrayList<>();
        List<int[]> tris = new ArrayList<>();      // v0,t0,v1,t1,v2,t2,mat
        List<Mat> mats = new ArrayList<>();
        Map<String, Integer> matIdx = new HashMap<>();
        mats.add(new Mat()); int cur = 0;
        for (String line : Files.readAllLines(obj, StandardCharsets.ISO_8859_1)) {
            line = line.trim();
            if (line.isEmpty() || line.startsWith("#")) continue;
            String[] p = line.split("\\s+");
            switch (p[0]) {
                case "v" -> v.add(new float[]{f(p[1]), f(p[2]), f(p[3])});
                case "vt" -> vt.add(new float[]{f(p[1]), p.length > 2 ? f(p[2]) : 0});
                case "mtllib" -> { Path m = obj.resolveSibling(line.substring(7).trim()); if (Files.exists(m)) readMtl(m, mats, matIdx); }
                case "usemtl" -> cur = matIdx.getOrDefault(line.substring(7).trim(), 0);
                case "f" -> {
                    int n = p.length - 1; int[] vi = new int[n], ti = new int[n];
                    for (int i = 0; i < n; i++) {
                        String[] q = p[i + 1].split("/");
                        vi[i] = idx(q[0], v.size());
                        ti[i] = q.length > 1 && !q[1].isEmpty() ? idx(q[1], vt.size()) : -1;
                    }
                    for (int i = 1; i + 1 < n; i++) tris.add(new int[]{vi[0], ti[0], vi[i], ti[i], vi[i + 1], ti[i + 1], cur});
                }
                default -> {}
            }
        }
        if (v.isEmpty() || tris.isEmpty()) throw new Exception("в модели нет граней");
        float[] mn = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE}, mx = {-Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
        for (float[] a : v) for (int i = 0; i < 3; i++) { mn[i] = Math.min(mn[i], a[i]); mx[i] = Math.max(mx[i], a[i]); }
        float h = Math.max(1e-6f, mx[1] - mn[1]);
        float k = heightVox / h;
        Result r = new Result();
        r.sx = Math.max(1, (int) Math.ceil((mx[0] - mn[0]) * k - 1e-3)); r.sy = heightVox; r.sz = Math.max(1, (int) Math.ceil((mx[2] - mn[2]) * k - 1e-3));
        Map<Long, long[]> acc = new HashMap<>();
        for (int[] t : tris) {
            float[] a = sc(v.get(t[0]), mn, k), b = sc(v.get(t[2]), mn, k), c = sc(v.get(t[4]), mn, k);
            float[] ta = t[1] >= 0 ? vt.get(t[1]) : null, tb = t[3] >= 0 ? vt.get(t[3]) : null, tc = t[5] >= 0 ? vt.get(t[5]) : null;
            Mat m = mats.get(t[6]);
            float len = Math.max(dist(a, b), Math.max(dist(b, c), dist(a, c)));
            int n = Math.max(1, (int) Math.ceil(len * 2));
            for (int i = 0; i <= n; i++) for (int j = 0; i + j <= n; j++) {
                float u = (float) i / n, w = (float) j / n, o = 1 - u - w;
                float x = a[0] * o + b[0] * u + c[0] * w, y = a[1] * o + b[1] * u + c[1] * w, z = a[2] * o + b[2] * u + c[2] * w;
                int col = color(m, ta, tb, tc, o, u, w);
                if ((col >>> 24) < 128) continue;
                long key = Result.key(Math.min(r.sx - 1, (int) x), Math.min(r.sy - 1, (int) y), Math.min(r.sz - 1, (int) z));
                long[] s = acc.computeIfAbsent(key, q -> new long[4]);
                s[0] += (col >> 16) & 255; s[1] += (col >> 8) & 255; s[2] += col & 255; s[3]++;
            }
        }
        for (var e : acc.entrySet()) {
            long[] s = e.getValue();
            int R = q((int) (s[0] / s[3])), G = q((int) (s[1] / s[3])), B = q((int) (s[2] / s[3]));
            r.vox.put(e.getKey(), 0xFF000000 | (R << 16) | (G << 8) | B);
        }
        return r;
    }

    static int q(int c) { return Math.min(255, (c + 4) / 8 * 8); }   // меньше разных цветов — меньше тайлов
    static float f(String s) { return Float.parseFloat(s); }
    static int idx(String s, int size) { int i = Integer.parseInt(s); return i < 0 ? size + i : i - 1; }
    static float[] sc(float[] p, float[] mn, float k) { return new float[]{(p[0] - mn[0]) * k, (p[1] - mn[1]) * k, (p[2] - mn[2]) * k}; }
    static float dist(float[] a, float[] b) { float x = a[0] - b[0], y = a[1] - b[1], z = a[2] - b[2]; return (float) Math.sqrt(x * x + y * y + z * z); }

    static int color(Mat m, float[] ta, float[] tb, float[] tc, float o, float u, float w) {
        int R = 255, G = 255, B = 255, A = 255;
        if (m.tex != null && ta != null && tb != null && tc != null) {
            float s = ta[0] * o + tb[0] * u + tc[0] * w, t = ta[1] * o + tb[1] * u + tc[1] * w;
            s -= (float) Math.floor(s); t -= (float) Math.floor(t);
            int px = Math.min(m.tex.getWidth() - 1, (int) (s * m.tex.getWidth()));
            int py = Math.min(m.tex.getHeight() - 1, (int) ((1 - t) * m.tex.getHeight()));
            int c = m.tex.getRGB(px, py);
            A = (c >>> 24) & 255; R = (c >> 16) & 255; G = (c >> 8) & 255; B = c & 255;
            if (!m.tex.getColorModel().hasAlpha()) A = 255;
        }
        R = (int) (R * m.r); G = (int) (G * m.g); B = (int) (B * m.b);
        return (A << 24) | (Math.min(255, R) << 16) | (Math.min(255, G) << 8) | Math.min(255, B);
    }

    static void readMtl(Path p, List<Mat> mats, Map<String, Integer> idx) throws Exception {
        Mat cur = null;
        for (String line : Files.readAllLines(p, StandardCharsets.ISO_8859_1)) {
            line = line.trim(); String[] a = line.split("\\s+");
            if (a.length < 2) continue;
            switch (a[0]) {
                case "newmtl" -> { cur = new Mat(); idx.put(line.substring(7).trim(), mats.size()); mats.add(cur); }
                case "Kd" -> { if (cur != null && a.length >= 4) { cur.r = f(a[1]); cur.g = f(a[2]); cur.b = f(a[3]); } }
                case "map_Kd" -> {
                    if (cur == null) break;
                    String file = a[a.length - 1];
                    Path tp = p.resolveSibling(file);
                    if (!Files.exists(tp)) tp = p.resolveSibling(Path.of(file.replace('\\', '/')).getFileName().toString());
                    if (Files.exists(tp)) { try { cur.tex = ImageIO.read(tp.toFile()); cur.r = cur.g = cur.b = 1; } catch (Exception ignored) {} }
                }
                default -> {}
            }
        }
    }
}
