package ru.tvink.stalstyle;
import java.awt.image.BufferedImage;
import java.io.*;
import java.util.zip.*;
import javax.imageio.ImageIO;

/** Общая «плёнка Зоны» для чужих текстур: приглушить цвет, убрать белизну и черноту, сгладить пиксели, добавить грязь. Без Minecraft-классов. */
public final class Grade {
    public static float SAT = .62F, DIRT = 1F; public static int CAP = 256;
    static int[] WALL, WALL1, WALL2, FLOOR;          // 512×512 ARGB: A — трещины, R — грязь, G — подтёки, B — мох
    static int[] map(boolean floor) throws IOException {
        if (WALL == null) synchronized (Grade.class) { if (WALL == null) { FLOOR = px(ImageIO.read(open("grime_floor.png"))); WALL1 = px(ImageIO.read(open("grime_wall_v1.png"))); WALL2 = px(ImageIO.read(open("grime_wall_v2.png"))); WALL = px(ImageIO.read(open("grime_wall.png"))); } }
        return floor ? FLOOR : WALL;
    }
    static InputStream open(String n) throws IOException { InputStream i = Grade.class.getResourceAsStream("/stylemaps/" + n); if (i == null) throw new FileNotFoundException(n); return i; }
    static int[] px(BufferedImage b) { int w = b.getWidth(), h = b.getHeight(); int[] p = new int[w * h]; b.getRGB(0, 0, w, h, p, 0, w); return p; }
    static float sm(float a, float b, float x) { float t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }

    /** обычная текстура декора (развёртка или плитка) */
    public static byte[] cap(InputStream in, int max) throws IOException {
        BufferedImage im = ImageIO.read(in); if (im == null) return null; int w = im.getWidth(), h = im.getHeight(); int[] p = px(im); while (w > max && w % 2 == 0 && h % 2 == 0) { p = half(p, w, h); w /= 2; h /= 2; } return png(p, w, h);
    }
    /** квадратную картинку любого размера — ровно в n точек */
    public static byte[] fit(InputStream in, int n) throws IOException {
        BufferedImage im = ImageIO.read(in); if (im == null) return null;
        for (int w = im.getWidth(); w > n; ) { w = Math.max(n, (w + 1) / 2); BufferedImage o = new BufferedImage(w, w, BufferedImage.TYPE_INT_ARGB); var g = o.createGraphics(); g.setRenderingHint(java.awt.RenderingHints.KEY_INTERPOLATION, java.awt.RenderingHints.VALUE_INTERPOLATION_BILINEAR); g.drawImage(im, 0, 0, w, w, null); g.dispose(); im = o; }
        return png(px(im), n, n);
    }
    public static byte[] prop(InputStream in, String name) throws IOException { return prop(in, name, false); }
    public static byte[] prop(InputStream in, String name, boolean item) throws IOException {
        BufferedImage im = ImageIO.read(in); if (im == null) return null;
        int w = im.getWidth(), h = im.getHeight(); int[] p = px(im); var gl = glass().get(name); if (gl != null) { while (w < 256) { p = near(p, w, h); w *= 2; h *= 2; } float k = w / (float) im.getWidth(); for (int[] r : gl) shards(p, w, h, r, k); }
        if (item) { } else if (w <= 40 && h <= 48) { int k = 4; p = up(p, w, h, k); w *= k; h *= k; }
        while (w > CAP && h > CAP && w % 2 == 0 && h % 2 == 0) { p = half(p, w, h); w /= 2; h /= 2; }
        tone(p, w, h, item ? null : name); return png(p, w, h);
    }
    /** плитка → полотно 4×4 блока с потёками, трещинами и мхом поверх */
    public static byte[] span(InputStream in, String name, boolean floor, float amt) throws IOException { return span(in, name, floor, amt, 0); }
    public static byte[] span(InputStream in, String name, boolean floor, float amt, int var) throws IOException {
        BufferedImage im = ImageIO.read(in); if (im == null) return null;
        int w = im.getWidth(), h = im.getHeight(); int[] p = px(im); if (h > w) h = w;
        while (w > 128) { p = half(p, w, h); w /= 2; h /= 2; }
        while (w < 128) { p = up(p, w, h, 2); w *= 2; h *= 2; }
        tone(p, w, h, null);
        int[] g = map(floor); if (var > 0 && !floor) g = var == 1 ? WALL1 : WALL2; int[] o = new int[512 * 512]; int s = name.hashCode(), ox = 0, oy = 0;
        for (int y = 0; y < 512; y++) for (int x = 0; x < 512; x++) {
            int c = p[(y & 127) * w + (x & 127)], q = g[((y + oy) & 511) * 512 + ((x + ox) & 511)];
            float dirt = (q >> 16 & 255) / 255F, st = (q >> 8 & 255) / 255F * amt, mo = (q & 255) / 255F * amt, cr = 1 - (1 - (q >>> 24) / 255F) * amt;
            float r = c >> 16 & 255, gg = c >> 8 & 255, b = c & 255, d = 1 + (dirt * 1.25F - 1) * .75F * amt, l = r * .3F + gg * .59F + b * .11F;
            r *= d; gg *= d * (.99F + .01F * d); b *= d * (.93F + .07F * d);
            r += (l * .42F + 9 - r) * st; gg += (l * .39F + 7 - gg) * st; b += (l * .31F + 5 - b) * st;
            r += (l * .34F + 22 - r) * mo; gg += (l * .40F + 24 - gg) * mo; b += (l * .20F + 11 - b) * mo;
            r *= cr; gg *= cr; b *= cr;
            o[y * 512 + x] = c & 0xFF000000 | c8(r) << 16 | c8(gg) << 8 | c8(b);
        }
        return png(o, 512, 512);
    }
    static java.util.Map<String, java.util.List<int[]>> GLASS; static int[] SH;
    static java.util.Map<String, java.util.List<int[]>> glass() throws IOException {
        if (GLASS == null) synchronized (Grade.class) { if (GLASS == null) { SH = px(ImageIO.read(open("shards.png"))); var m = new java.util.HashMap<String, java.util.List<int[]>>(); try (BufferedReader b = new BufferedReader(new InputStreamReader(open("glass.txt")))) { String l; while ((l = b.readLine()) != null) { String[] a = l.trim().split(" "); if (a.length == 5) m.computeIfAbsent(a[0].replace(":", ":textures/") + ".png", k -> new java.util.ArrayList<>()).add(new int[]{Integer.parseInt(a[1]), Integer.parseInt(a[2]), Integer.parseInt(a[3]), Integer.parseInt(a[4])}); } } GLASS = m; } }
        return GLASS;
    }
    static int[] near(int[] p, int w, int h) { int[] o = new int[w * h * 4]; for (int y = 0; y < h * 2; y++) for (int x = 0; x < w * 2; x++) o[y * w * 2 + x] = p[(y / 2) * w + x / 2]; return o; }
    /** вместо голубых полосок — выбитое стекло с осколками у рамы */
    static void shards(int[] p, int w, int h, int[] r, float k) {
        int x0 = (int) (r[0] * k), y0 = (int) (r[1] * k), x1 = Math.min(w, (int) (r[2] * k)), y1 = Math.min(h, (int) (r[3] * k)); boolean fx = (r[0] + r[1] & 1) == 0, fy = (r[0] / 3 + r[3] & 1) == 0;
        for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) { int u = (x - x0) * 256 / (x1 - x0), v = (y - y0) * 256 / (y1 - y0); if (fx) u = 255 - u; if (fy) v = 255 - v; int c = SH[v * 256 + u]; p[y * w + x] = (c >>> 24) > 127 ? c | 0xFF000000 : c & 0xFFFFFF; }
    }
    static int c8(float v) { return v < 0 ? 0 : v > 255 ? 255 : (int) (v + .5F); }

    static float ks(String n) { return n == null ? 1 : n.startsWith("doomsday") ? .68F : n.startsWith("zcraft") ? .86F : n.startsWith("sbm") ? .90F : 1; }
    static float kd(String n) { return n == null ? 1 : n.startsWith("doomsday") ? 1.7F : n.startsWith("sbm") ? 1.35F : 1.15F; }
    static void tone(int[] p, int w, int h, String dirtSeed) throws IOException {
        float SAT = Grade.SAT * ks(dirtSeed), DIRT = Grade.DIRT * kd(dirtSeed);
        double sum = 0; long n = 0; for (int c : p) if ((c >>> 24) > 40) { sum += (c >> 16 & 255) * .3 + (c >> 8 & 255) * .59 + (c & 255) * .11; n++; }
        float m = n == 0 ? .4F : (float) (sum / n / 255), ex = m > .56F ? (float) Math.pow(.56 / m, .75) : m < .12F ? 1.25F : 1;
        int[] g = dirtSeed == null ? null : map(true); int s = dirtSeed == null ? 0 : dirtSeed.hashCode(), ox = s & 511, oy = s >> 9 & 511; int st = Math.max(1, 256 / Math.max(w, h));
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
            int c = p[y * w + x], a = c >>> 24; if (a == 0) continue;
            float r = (c >> 16 & 255) / 255F, gg = (c >> 8 & 255) / 255F, b = (c & 255) / 255F, l = r * .3F + gg * .59F + b * .11F, mx = Math.max(r, Math.max(gg, b)), mn = Math.min(r, Math.min(gg, b)), sat = mx <= 0 ? 0 : (mx - mn) / mx;
            float cool = b >= r ? 1 : 0, green = gg > r && gg > b ? 1 : 0;
            float k = SAT * (1 - .22F * cool) * (1 - .15F * green) * (1 - .34F * sm(.45F, 1F, sat) * sm(.12F, .4F, mx));
            r = l + (r - l) * k; gg = l + (gg - l) * k; b = l + (b - l) * k;
            if (green > 0) r += (gg - r) * .35F;                      // зелёный → оливковый
            float d = ex; if (g != null) { int q = g[((y * st + oy) & 511) * 512 + ((x * st + ox) & 511)]; d *= 1 - DIRT * .30F * (1 - Math.min(1, (q >> 16 & 255) / 205F)); }
            r = .022F + r * d * .975F; gg = .022F + gg * d * .975F; b = .020F + b * d * .945F;
            r = hi(r); gg = hi(gg); b = hi(b);
            p[y * w + x] = a << 24 | c8(r * 255) << 16 | c8(gg * 255) << 8 | c8(b * 255);
        }
    }
    static float hi(float v) { return v > .70F ? .70F + (v - .70F) * .55F : v; }

    static int[] half(int[] p, int w, int h) {
        int W = w / 2, H = h / 2; int[] o = new int[W * H];
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
            int a = 0, r = 0, g = 0, b = 0; for (int k = 0; k < 4; k++) { int c = p[(y * 2 + (k >> 1)) * w + x * 2 + (k & 1)], q = c >>> 24; a += q; r += (c >> 16 & 255) * q; g += (c >> 8 & 255) * q; b += (c & 255) * q; }
            o[y * W + x] = a == 0 ? 0 : (a / 4) << 24 | (r / a) << 16 | (g / a) << 8 | b / a;
        }
        return o;
    }
    /** увеличение: бикубика B-сплайн + резкость, вырез — по порогу, чтобы край был гладким */
    static int[] up(int[] p, int w, int h, int k) {
        int W = w * k, H = h * k; int[] o = new int[W * H]; boolean cut = false, soft = false;
        for (int c : p) { int a = c >>> 24; if (a < 250) { cut = true; if (a > 12 && a < 243) soft = true; } }
        float[][] wt = new float[k][4]; for (int i = 0; i < k; i++) { float t = (i + .5F) / k - .5F; if (t < 0) t += 1; wt[i] = cub(t); }
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
            float fy = (y + .5F) / k - .5F, fx = (x + .5F) / k - .5F; int iy = (int) Math.floor(fy), ix = (int) Math.floor(fx); float[] wy = wt[y % k], wx = wt[x % k];
            float a = 0, r = 0, g = 0, b = 0, sw = 0;
            for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) {
                int c = p[Math.max(0, Math.min(h - 1, iy + j - 1)) * w + Math.max(0, Math.min(w - 1, ix + i - 1))]; float q = wy[j] * wx[i], al = (c >>> 24) / 255F;
                a += q * al; float z = q * (al > .02F ? al : 0); sw += z; r += z * (c >> 16 & 255); g += z * (c >> 8 & 255); b += z * (c & 255);
            }
            int A = !cut ? 255 : soft ? c8(a * 255) : a > .5F ? 255 : 0; if (sw < 1e-4F) { o[y * W + x] = 0; continue; }
            o[y * W + x] = A << 24 | c8(r / sw) << 16 | c8(g / sw) << 8 | c8(b / sw);
        }
        return o;
    }
    static float[] cub(float t) { float B = .6F, C = .2F; float[] r = new float[4]; float[] d = {1 + t, t, 1 - t, 2 - t}; for (int i = 0; i < 4; i++) { float x = d[i]; r[i] = x < 1 ? ((12 - 9 * B - 6 * C) * x * x * x + (-18 + 12 * B + 6 * C) * x * x + (6 - 2 * B)) / 6 : ((-B - 6 * C) * x * x * x + (6 * B + 30 * C) * x * x + (-12 * B - 48 * C) * x + (8 * B + 24 * C)) / 6; } return r; }

    /** быстрый PNG RGBA (сжатие почти не нужно — файл живёт миг) */
    public static byte[] png(int[] p, int w, int h) throws IOException {
        byte[] raw = new byte[(w * 4 + 1) * h]; int k = 0;
        for (int y = 0; y < h; y++) { raw[k++] = 0; for (int x = 0; x < w; x++) { int c = p[y * w + x]; raw[k++] = (byte) (c >> 16); raw[k++] = (byte) (c >> 8); raw[k++] = (byte) c; raw[k++] = (byte) (c >>> 24); } }
        ByteArrayOutputStream bo = new ByteArrayOutputStream(raw.length + 1024); DataOutputStream d = new DataOutputStream(bo); d.writeLong(0x89504E470D0A1A0AL);
        ByteArrayOutputStream z = new ByteArrayOutputStream(raw.length + 64); Deflater df = new Deflater(Deflater.NO_COMPRESSION); try (DeflaterOutputStream ds = new DeflaterOutputStream(z, df, 65536)) { ds.write(raw); } df.end();
        ByteArrayOutputStream ih = new ByteArrayOutputStream(); DataOutputStream q = new DataOutputStream(ih); q.writeInt(w); q.writeInt(h); q.write(new byte[]{8, 6, 0, 0, 0});
        chunk(d, "IHDR", ih.toByteArray()); chunk(d, "IDAT", z.toByteArray()); chunk(d, "IEND", new byte[0]); return bo.toByteArray();
    }
    static void chunk(DataOutputStream d, String t, byte[] b) throws IOException { d.writeInt(b.length); byte[] n = t.getBytes("US-ASCII"); d.write(n); d.write(b); CRC32 c = new CRC32(); c.update(n); c.update(b); d.writeInt((int) c.getValue()); }

    /** проверка вне игры: java Grade prop|wall|floor in.png out.png */
    public static void main(String[] a) throws IOException {
        for (int i = 1; i + 1 < a.length; i += 2) try (InputStream in = new FileInputStream(a[i]); FileOutputStream o = new FileOutputStream(a[i + 1])) { String n = new File(a[i]).getName(); o.write(a[0].equals("prop") ? prop(in, n) : span(in, n, a[0].equals("floor"), 1)); }
    }
}
