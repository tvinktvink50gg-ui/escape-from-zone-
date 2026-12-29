package ru.tvink.staldecor;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/** Форма вещи без игры: сетка .dm, поворот, клетки и хитбокс по форме (восьмушки блока). Запускается и отдельно — клетки для генератора карт. */
public final class Geo {
    public static final float S = 1.12f;                                                    // блоков в метре: человек 1,82 м — 2,04 блока
    /** грани по 4 угла (у треугольника последний угол повторён): p — 12 чисел на грань, nr — 12 байт, uv — 8 чисел */
    public static final class Mesh { public int n; public float[] p, uv; public byte[] nr; public float x0, y0, z0, x1, y1, z1; }
    /** вещь в мире: поворот в шагах по 5°, сдвиг в 1/16 блока; b — изгиб секции забора: длина (1/128 от своей), подъём (1/64 блока на блок), подворот (1/256) — по байту */
    public record Key(String id, int yaw, int ox, int oy, int oz, int b) { public Key(String id, int yaw, int ox, int oy, int oz) { this(id, yaw, ox, oy, oz, 0); } }
    public static int bend(int len, int rise, int skew) { return len & 255 | (rise & 255) << 8 | (skew & 255) << 16; }
    private static final Map<String, Mesh> MESH = new ConcurrentHashMap<>(); private static final Map<Key, Form> FORM = Collections.synchronizedMap(new LinkedHashMap<>(64, .75f, true) { @Override protected boolean removeEldestEntry(Map.Entry<Key, Form> e) { return size() > 3000; } });
    public static float scale = S;
    private Geo() {}

    public static Mesh mesh(String id) { return MESH.computeIfAbsent(id, Geo::read); }
    /** сетка с изгибом: x·L, y + x·подъём, z + x·подворот — столбы остаются отвесными */
    public static Mesh mesh(Key k) {
        Mesh a = mesh(k.id); if (k.b == 0) return a; Mesh m = new Mesh(); m.n = a.n; m.uv = a.uv; m.p = new float[a.n * 12]; m.nr = new byte[a.n * 12]; m.x0 = m.y0 = m.z0 = 1e9f; m.x1 = m.y1 = m.z1 = -1e9f; float[] v = new float[6];
        for (int i = 0; i < a.n * 4; i++) { corner(a, k.b, i, v); float x = m.p[i * 3] = v[0], y = m.p[i * 3 + 1] = v[1], z = m.p[i * 3 + 2] = v[2]; for (int q = 0; q < 3; q++) m.nr[i * 3 + q] = (byte) Math.round(v[3 + q] * 127); m.x0 = Math.min(m.x0, x); m.x1 = Math.max(m.x1, x); m.y0 = Math.min(m.y0, y); m.y1 = Math.max(m.y1, y); m.z0 = Math.min(m.z0, z); m.z1 = Math.max(m.z1, z); }
        return m;
    }
    /** угол i (грань × 4 + номер) с изгибом: место и нормаль → v[0..5] */
    public static void corner(Mesh a, int b, int i, float[] v) {
        float x = a.p[i * 3], y = a.p[i * 3 + 1], z = a.p[i * 3 + 2], nx = a.nr[i * 3] / 127f, ny = a.nr[i * 3 + 1] / 127f, nz = a.nr[i * 3 + 2] / 127f;
        if (b != 0) { float L = 1 + (byte) b / 128f, r = (byte) (b >> 8) / 64f, s = (byte) (b >> 16) / 256f; x *= L; y += x * r; z += x * s; nx = nx / L - ny * r - nz * s; float l = Math.max(1e-4f, (float) Math.sqrt(nx * nx + ny * ny + nz * nz)); nx /= l; ny /= l; nz /= l; }
        v[0] = x; v[1] = y; v[2] = z; v[3] = nx; v[4] = ny; v[5] = nz;
    }
    private static Mesh read(String id) {
        try (InputStream in = Geo.class.getResourceAsStream("/assets/staldecor/mesh/" + id + ".dm")) {
            if (in == null) throw new FileNotFoundException(id); DataInputStream d = new DataInputStream(new BufferedInputStream(in, 1 << 16)); d.readInt(); int n = d.readInt(); List<float[]> L = new ArrayList<>(); float[] v = new float[24];
            for (int i = 0; i < n; i++) { for (int k = 0; k < 3; k++) { int o = k * 8; v[o] = d.readFloat() * scale; v[o + 1] = d.readFloat() * scale; v[o + 2] = d.readFloat() * scale; v[o + 3] = d.readByte() / 127f; v[o + 4] = d.readByte() / 127f; v[o + 5] = d.readByte() / 127f; d.readByte(); v[o + 6] = d.readUnsignedShort() / 65535f; v[o + 7] = d.readUnsignedShort() / 65535f; } split(v.clone(), L, 0); }
            List<float[]> F = pair(L, 8); Mesh m = new Mesh(); m.n = F.size(); m.p = new float[m.n * 12]; m.uv = new float[m.n * 8]; m.nr = new byte[m.n * 12]; m.x0 = m.y0 = m.z0 = 1e9f; m.x1 = m.y1 = m.z1 = -1e9f;
            for (int i = 0; i < m.n; i++) { float[] q = F.get(i); for (int k = 0; k < 4; k++) { for (int a = 0; a < 3; a++) { m.p[i * 12 + k * 3 + a] = q[k * 8 + a]; m.nr[i * 12 + k * 3 + a] = (byte) Math.round(q[k * 8 + 3 + a] * 127); } m.uv[i * 8 + k * 2] = q[k * 8 + 6]; m.uv[i * 8 + k * 2 + 1] = q[k * 8 + 7]; m.x0 = Math.min(m.x0, q[k * 8]); m.x1 = Math.max(m.x1, q[k * 8]); m.y0 = Math.min(m.y0, q[k * 8 + 1]); m.y1 = Math.max(m.y1, q[k * 8 + 1]); m.z0 = Math.min(m.z0, q[k * 8 + 2]); m.z1 = Math.max(m.z1, q[k * 8 + 2]); } } return m;
        } catch (IOException e) { throw new UncheckedIOException(e); }
    }
    /** длинные треугольники режем — свет в игре берётся по клетке */
    private static void split(float[] v, List<float[]> out, int d) {
        float best = 0; int b = 0; for (int k = 0; k < 3; k++) { int i = k * 8, j = (k + 1) % 3 * 8; float x = v[i] - v[j], y = v[i + 1] - v[j + 1], z = v[i + 2] - v[j + 2], l = x * x + y * y + z * z; if (l > best) { best = l; b = k; } }
        if (best < 2.4f * 2.4f || d > 8) { out.add(v); return; } int i = b * 8, j = (b + 1) % 3 * 8, k = (b + 2) % 3 * 8; float[] m = new float[8]; for (int a = 0; a < 8; a++) m[a] = (v[i + a] + v[j + a]) / 2; float[] p = new float[24], q = new float[24]; System.arraycopy(v, i, p, 0, 8); System.arraycopy(m, 0, p, 8, 8); System.arraycopy(v, k, p, 16, 8); System.arraycopy(m, 0, q, 0, 8); System.arraycopy(v, j, q, 8, 8); System.arraycopy(v, k, q, 16, 8); split(p, out, d + 1); split(q, out, d + 1);
    }
    /** два соседних треугольника одной плоскости → одна грань: вдвое меньше вершин в чанке. В углу K чисел: место 3, нормаль 3, …, uv — последние 2 */
    public static List<float[]> pair(List<float[]> T, int K) {
        record E(int ax, int ay, int az, int bx, int by, int bz) {} int n = T.size(); Map<E, Integer> open = new HashMap<>(n * 2); int[] mate = new int[n], eg = new int[n]; Arrays.fill(mate, -1); List<float[]> out = new ArrayList<>(n);
        for (int pass = 0; pass < 2; pass++) {                                             // сперва по самой длинной стороне — это обычно диагональ прямоугольника
            open.clear();
            for (int i = 0; i < n; i++) {
                if (mate[i] >= 0) continue; float[] t = T.get(i); int far = 0; float best = -1; for (int e = 0; e < 3; e++) { int a = e * K, b = (e + 1) % 3 * K; float x = t[a] - t[b], y = t[a + 1] - t[b + 1], z = t[a + 2] - t[b + 2], l = x * x + y * y + z * z; if (l > best) { best = l; far = e; } }
                for (int e = 0; e < 3; e++) {
                    if (pass == 0 && e != far) continue; int a = e * K, b = (e + 1) % 3 * K; Integer j = open.get(new E(bits(t[b]), bits(t[b + 1]), bits(t[b + 2]), bits(t[a]), bits(t[a + 1]), bits(t[a + 2])));
                    if (j != null && mate[j >> 2] < 0 && fits(t, e, T.get(j >> 2), j & 3, K)) { mate[i] = j >> 2; eg[i] = e; mate[j >> 2] = i; eg[j >> 2] = j & 3; break; }
                    open.put(new E(bits(t[a]), bits(t[a + 1]), bits(t[a + 2]), bits(t[b]), bits(t[b + 1]), bits(t[b + 2])), i << 2 | e);
                }
            }
        }
        for (int i = 0; i < n; i++) {
            float[] t = T.get(i), q = new float[K * 4]; if (mate[i] < 0) { System.arraycopy(t, 0, q, 0, K * 3); System.arraycopy(t, K * 2, q, K * 3, K); out.add(q); continue; } if (mate[i] < i) continue; int e = eg[i]; float[] o = T.get(mate[i]);
            System.arraycopy(t, (e + 2) % 3 * K, q, 0, K); System.arraycopy(t, e * K, q, K, K); System.arraycopy(o, (eg[mate[i]] + 2) % 3 * K, q, K * 2, K); System.arraycopy(t, (e + 1) % 3 * K, q, K * 3, K); out.add(q);
        }
        return out;
    }
    private static int bits(float a) { return Math.round(a * 4096); }
    /** общая сторона с теми же нормалями и картинкой, одна плоскость, выпукло, картинка ложится ровно */
    private static boolean fits(float[] t, int e, float[] o, int f, int K) {
        int a = e * K, b = (e + 1) % 3 * K, c = (e + 2) % 3 * K, oa = f * K, ob = (f + 1) % 3 * K, d = (f + 2) % 3 * K; for (int q = 3; q < K; q++) { float eps = q < 6 ? .02f : q < K - 2 ? .01f : 2e-4f; if (Math.abs(t[a + q] - o[ob + q]) > eps || Math.abs(t[b + q] - o[oa + q]) > eps) return false; }
        float ux = t[a] - t[c], uy = t[a + 1] - t[c + 1], uz = t[a + 2] - t[c + 2], vx = t[b] - t[c], vy = t[b + 1] - t[c + 1], vz = t[b + 2] - t[c + 2], wx = o[d] - t[c], wy = o[d + 1] - t[c + 1], wz = o[d + 2] - t[c + 2]; float nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = (float) Math.sqrt(nx * nx + ny * ny + nz * nz); if (l < 1e-9f || Math.abs(wx * nx + wy * ny + wz * nz) / l > 2e-3f) return false;
        float uu = ux * ux + uy * uy + uz * uz, vv = vx * vx + vy * vy + vz * vz, uv = ux * vx + uy * vy + uz * vz, wu = wx * ux + wy * uy + wz * uz, wv = wx * vx + wy * vy + wz * vz, D = uu * vv - uv * uv; if (D < 1e-14f) return false; float i = (wu * vv - wv * uv) / D, j = (wv * uu - wu * uv) / D; if (i < 1e-3f || j < 1e-3f || i + j < 1.001f) return false;
        for (int q = K - 2; q < K; q++) if (Math.abs(t[c + q] + i * (t[a + q] - t[c + q]) + j * (t[b + q] - t[c + q]) - o[d + q]) > 1.5e-3f) return false; for (int q = 3; q < 6; q++) if (Math.abs(t[c + q] + i * (t[a + q] - t[c + q]) + j * (t[b + q] - t[c + q]) - o[d + q]) > .25f) return false; return true;
    }
    public static long cell(int x, int y, int z) { return (x & 0xFFFFFL) << 40 | (z & 0xFFFFFL) << 20 | (y & 0xFFFFFL); }
    public static int cx(long c) { return (int) (c << 4 >> 44); } public static int cz(long c) { return (int) (c << 24 >> 44); } public static int cy(long c) { return (int) (c << 44 >> 44); }

    /** клетки вещи: треугольники и восьмушки */
    public static final class Form {
        /** сюда игра складывает готовые хитбоксы клеток */ public final Map<Long, Object> cache = new ConcurrentHashMap<>(); public final Map<Long, BitSet> vox = new HashMap<>(); public final Set<Long> cells = new TreeSet<>(); public float cos, sin, dx, dy, dz; private final Map<Long, List<float[]>> boxes = new ConcurrentHashMap<>();
        public float x(float a, float c) { return a * cos + c * sin + dx; } public float z(float a, float c) { return -a * sin + c * cos + dz; }
        /** хитбокс клетки: коробки 0..1 */
        public List<float[]> boxes(long c) { return boxes.computeIfAbsent(c, q -> { BitSet v = vox.get(q); return v == null ? List.of() : merge(v); }); }
    }
    public static Form form(Key k) { Form f = FORM.get(k); if (f == null) FORM.put(k, f = make(k)); return f; }
    private static Form make(Key k) {
        Mesh m = mesh(k); boolean fl = k.b == 0; Form f = new Form(); turn(k, f); float[] v = new float[12]; int[] lo = {1 << 20, 1 << 20, 1 << 20}, hi = {-(1 << 20), -(1 << 20), -(1 << 20)}; Set<Long> own = new HashSet<>();
        for (int i = 0; i < m.n; i++) {
            long c = face(m, 0, i, f, fl, v); if (c == NONE) continue; own.add(c);
            for (int h2 = 0; h2 < 2; h2++) {
                int A = 0, B = h2 == 0 ? 3 : 6, C = h2 == 0 ? 6 : 9; float ux = v[B] - v[A], uy = v[B + 1] - v[A + 1], uz = v[B + 2] - v[A + 2], wx = v[C] - v[A], wy = v[C + 1] - v[A + 1], wz = v[C + 2] - v[A + 2]; if (h2 == 1 && Math.abs(v[9] - v[6]) + Math.abs(v[10] - v[7]) + Math.abs(v[11] - v[8]) < 1e-6f) break;
                float lu = (float) Math.sqrt(ux * ux + uy * uy + uz * uz), lw = (float) Math.sqrt(wx * wx + wy * wy + wz * wz); int nu = Math.max(1, (int) Math.ceil(Math.max(lu, lw) * 14)); for (int p = 0; p <= nu; p++) for (int r = 0; r + p <= nu; r++) { float s = p / (float) nu, h = r / (float) nu; int x = fl((v[0] + ux * s + wx * h) * 8), y = fl((fl ? up(v[1] + uy * s + wy * h, f.dy) : v[1] + uy * s + wy * h) * 8), z = fl((v[2] + uz * s + wz * h) * 8); if (put(f, x, y, z)) { lo[0] = Math.min(lo[0], x); hi[0] = Math.max(hi[0], x); lo[1] = Math.min(lo[1], y); hi[1] = Math.max(hi[1], y); lo[2] = Math.min(lo[2], z); hi[2] = Math.max(hi[2], z); } }
            }
        }
        if (own.isEmpty()) return f; fill(f, lo, hi); f.cells.addAll(f.vox.keySet()); f.cells.addAll(own); return f;
    }
    public static final long NONE = Long.MIN_VALUE;
    /** поворот и сдвиг вещи */
    public static void turn(Key k, Form f) { double a = Math.toRadians(k.yaw * 5); f.cos = (float) (k.yaw % 18 == 0 ? Math.rint(Math.cos(a)) : Math.cos(a)); f.sin = (float) (k.yaw % 18 == 0 ? Math.rint(Math.sin(a)) : Math.sin(a)); f.dx = .5f + k.ox / 16f; f.dy = k.oy / 16f; f.dz = .5f + k.oz / 16f; }
    /** какой клетке принадлежит грань i (чуть внутрь по нормали); v — её углы в мире. b — изгиб, если m его ещё не несёт */
    public static long face(Mesh m, int b, int i, Form f, boolean fl, float[] v) {
        float[] c = new float[6]; for (int q = 0; q < 4; q++) { corner(m, b, i * 4 + q, c); float y = c[1]; if (fl && y < 0 && y > -.12f) y = 0; v[q * 3] = f.x(c[0], c[2]); v[q * 3 + 1] = y + f.dy; v[q * 3 + 2] = f.z(c[0], c[2]); }
        float ux = v[3] - v[0], uy = v[4] - v[1], uz = v[5] - v[2], wx = v[6] - v[0], wy = v[7] - v[1], wz = v[8] - v[2], nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, l = (float) Math.sqrt(nx * nx + ny * ny + nz * nz); if (l < 1e-9f) return NONE; nx *= .012f / l; ny *= .012f / l; nz *= .012f / l;
        for (int q = 0; q < 4; q++) { v[q * 3] -= nx; v[q * 3 + 1] -= ny; v[q * 3 + 2] -= nz; } boolean t = Math.abs(v[9] - v[6]) + Math.abs(v[10] - v[7]) + Math.abs(v[11] - v[8]) < 1e-6f; float g = t ? 3 : 4, x = v[0] + v[3] + v[6], y = v[1] + v[4] + v[7], z = v[2] + v[5] + v[8]; if (!t) { x += v[9]; y += v[10]; z += v[11]; }
        return cell(fl(x / g), fl(fl ? up(y / g, f.dy) : y / g), fl(z / g));
    }
    /** чуть ниже пола — это пол */
    private static float up(float y, float dy) { return y < dy + 5e-4f && y > dy - .13f ? dy + 5e-4f : y; }
    private static int fl(float a) { return (int) Math.floor(a); }
    private static boolean put(Form f, int x, int y, int z) { BitSet b = f.vox.computeIfAbsent(cell(x >> 3, y >> 3, z >> 3), q -> new BitSet(512)); int i = (y & 7) << 6 | (z & 7) << 3 | x & 7; if (b.get(i)) return false; b.set(i); return true; }
    /** закрытые полости — сплошные */
    private static void fill(Form f, int[] lo, int[] hi) {
        int nx = hi[0] - lo[0] + 3, ny = hi[1] - lo[1] + 3, nz = hi[2] - lo[2] + 3; if (f.vox.isEmpty() || (long) nx * ny * nz > 12_000_000L) return; byte[] g = new byte[nx * ny * nz]; f.vox.forEach((c, b) -> { for (int i = b.nextSetBit(0); i >= 0; i = b.nextSetBit(i + 1)) g[(((cy(c) << 3) + (i >> 6) - lo[1] + 1) * nz + (cz(c) << 3) + (i >> 3 & 7) - lo[2] + 1) * nx + (cx(c) << 3) + (i & 7) - lo[0] + 1] = 1; }); int[] st = new int[g.length]; int n = 0; st[n++] = 0; g[0] = 2;
        while (n > 0) { int i = st[--n], x = i % nx, z = i / nx % nz, y = i / nx / nz; if (x > 0 && g[i - 1] == 0) { g[i - 1] = 2; st[n++] = i - 1; } if (x < nx - 1 && g[i + 1] == 0) { g[i + 1] = 2; st[n++] = i + 1; } if (z > 0 && g[i - nx] == 0) { g[i - nx] = 2; st[n++] = i - nx; } if (z < nz - 1 && g[i + nx] == 0) { g[i + nx] = 2; st[n++] = i + nx; } if (y > 0 && g[i - nx * nz] == 0) { g[i - nx * nz] = 2; st[n++] = i - nx * nz; } if (y < ny - 1 && g[i + nx * nz] == 0) { g[i + nx * nz] = 2; st[n++] = i + nx * nz; } }
        for (int i = 0; i < g.length; i++) if (g[i] == 0) put(f, i % nx + lo[0] - 1, i / nx / nz + lo[1] - 1, i / nx % nz + lo[2] - 1);
    }
    private static List<float[]> merge(BitSet b) {
        BitSet v = (BitSet) b.clone(); List<float[]> out = new ArrayList<>();
        for (int i = v.nextSetBit(0); i >= 0; i = v.nextSetBit(0)) { int x = i & 7, z = i >> 3 & 7, y = i >> 6, x1 = x, z1 = z, y1 = y; while (x1 < 7 && v.get(y << 6 | z << 3 | x1 + 1)) x1++; a: while (z1 < 7) { for (int q = x; q <= x1; q++) if (!v.get(y << 6 | z1 + 1 << 3 | q)) break a; z1++; } c: while (y1 < 7) { for (int r = z; r <= z1; r++) for (int q = x; q <= x1; q++) if (!v.get(y1 + 1 << 6 | r << 3 | q)) break c; y1++; } for (int h = y; h <= y1; h++) for (int r = z; r <= z1; r++) v.clear(h << 6 | r << 3 | x, (h << 6 | r << 3 | x1) + 1); out.add(new float[]{x / 8f, y / 8f, z / 8f, (x1 + 1) / 8f, (y1 + 1) / 8f, (z1 + 1) / 8f}); } return out;
    }
    /** клетки для генератора: строки «id yaw ox oy oz [изгиб]» из stdin → «id yaw ox oy oz|x,y,z;…» */
    public static void main(String[] a) throws IOException {
        BufferedReader r = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8)); PrintStream o = new PrintStream(System.out, false, StandardCharsets.UTF_8); for (String s; (s = r.readLine()) != null; ) { String[] q = s.trim().split(" "); if (q.length < 5) continue; StringBuilder b = new StringBuilder(s.trim()).append('|'); for (long c : form(new Key(q[0], Integer.parseInt(q[1]), Integer.parseInt(q[2]), Integer.parseInt(q[3]), Integer.parseInt(q[4]), q.length > 5 ? Integer.parseInt(q[5]) : 0)).cells) b.append(cx(c)).append(',').append(cy(c)).append(',').append(cz(c)).append(';'); o.println(b); o.flush(); }
    }
}
