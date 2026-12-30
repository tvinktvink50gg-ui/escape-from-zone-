import com.google.gson.*;
import org.joml.*;
import ru.tvink.stalnpc.ai.client.NpcPose;
import javax.imageio.ImageIO;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.*;
import java.lang.Math;
import java.nio.file.*;
import java.util.*;
import java.util.List;

/**
 * «Сцена»: человек stalface в одежде, с броником, шлемом, маской и настоящей пушкой пака — без запуска игры. Поза — тот же NpcPose, что в моде.
 * java Stage <dev/src> <папка .tri (meshguns.py)> <сцена.txt> <выход.jpg>; строка сцены: «подпись ; ключ=значение …», # — пропуск, «! ключ=значение» — для всех следующих.
 * Ключи: wear vest own back mask helmet face gun | state flags crouch speed move headYaw headPitch air vy turn t (сколько секунд идёт) die idle force attack climb eat | yaws=35,90 pitch zoom cx cy w h | n=8 cycle=1 (n кадров одного шага)
 */
public class Stage {
    static String ROOT, GUNS; static JsonObject OUT; static JsonArray TINT; static Map<String, JsonObject> LOOK = new HashMap<>(), VEST = new HashMap<>(), GEAR = new HashMap<>();
    static final float[][] REST = {{0, 0, 0}, {0, 0, 0}, {-4.9f, 1.7f, 0}, {4.9f, 1.7f, 0}, {-1.95f, 11.2f, 0}, {1.95f, 11.2f, 0}}; static final Set<String> CAMO = Set.of("duty", "black", "snow", "digital", "guard", "tan", "green", "birch");
    record Tex(int w, int h, int[] p) {}
    static final Map<String, Object> CACHE = new HashMap<>();
    @SuppressWarnings("unchecked") static <T> T c(String k, java.util.concurrent.Callable<T> f) { return (T) CACHE.computeIfAbsent(k, x -> { try { return f.call(); } catch (Exception e) { throw new RuntimeException(k, e); } }); }
    static Tex tex(String f) { return c(f, () -> { BufferedImage a = ImageIO.read(new File(f)), b = new BufferedImage(a.getWidth(), a.getHeight(), BufferedImage.TYPE_INT_ARGB); b.createGraphics().drawImage(a, 0, 0, null); int w = b.getWidth(), h = b.getHeight(); int[] q = b.getRGB(0, 0, w, h, null, 0, w); while (w > 600) { int[] r = new int[w / 2 * (h / 2)]; for (int y = 0; y < h / 2; y++) for (int x = 0; x < w / 2; x++) { int o = 0; for (int z = 0; z < 32; z += 8) o |= ((q[y * 2 * w + x * 2] >>> z & 255) + (q[y * 2 * w + x * 2 + 1] >>> z & 255) + (q[y * 2 * w + w + x * 2] >>> z & 255) + (q[y * 2 * w + w + x * 2 + 1] >>> z & 255)) / 4 << z; r[y * (w / 2) + x] = o; } q = r; w /= 2; h /= 2; } return new Tex(w, h, q); }); }
    static DataInputStream in(String f) throws IOException { return new DataInputStream(new BufferedInputStream(new FileInputStream(f), 1 << 16)); }
    static float[] floats(DataInputStream in, int n) throws IOException { byte[] b = new byte[n * 4]; in.readFully(b); float[] r = new float[n]; java.nio.ByteBuffer.wrap(b).asFloatBuffer().get(r); return r; }
    static float[][] body(String g) { return c("body" + g, () -> { try (var in = in(ROOT + "/face/pkg/assets/stalface/body/" + g + ".bin")) { in.readInt(); in.readInt(); int a = in.readInt(), b = in.readInt(), d = in.readInt(); return new float[][]{floats(in, a * 14), floats(in, b * 14), floats(in, d * 14)}; } }); }
    static List<Object[]> gearMesh(String f) { return c(f, () -> { try (var in = in(f)) { in.readInt(); in.readInt(); int n = in.readInt(); List<Object[]> r = new ArrayList<>(); for (int i = 0; i < n; i++) { int b = in.readInt(), k = in.readInt(); r.add(new Object[]{b, floats(in, k * 8)}); } return r; } }); }
    static List<Object[]> head(int id) { return c("head" + id, () -> { try (var in = in(ROOT + "/face/pkg/assets/stalface/heads/" + id + ".bin")) { in.readInt(); floats(in, 6); in.readInt(); int n = in.readInt(); List<Object[]> r = new ArrayList<>(); for (int i = 0; i < n; i++) { int k = in.readInt(); float[] v = floats(in, in.readInt() * 8); int m = in.readInt(); for (int j = 0; j < m; j++) { in.readInt(); floats(in, 3); } r.add(new Object[]{k, v}); } return r; } }); }
    static float[] gun(String id) { return c("gun" + id, () -> { try (var in = in(GUNS + "/" + id + ".tri")) { return floats(in, in.readInt() * 15); } }); }

    // ------------------------------------------------------------ рисование
    static int W, H; static final int SS = 2; static float[] zb; static int[] px; static float SC;
    static Matrix4f V;
    static void tri(Vector3f[] p, float[] uv, Vector3f[] n, Tex t, int col, float r, float g, float b, boolean soft) {
        float ax = p[0].x, ay = p[0].y, bx = p[1].x, by = p[1].y, cx = p[2].x, cy = p[2].y, d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); if (Math.abs(d) < 1e-6) return;
        int w = W * SS, h = H * SS, x0 = Math.max(0, (int) Math.min(ax, Math.min(bx, cx))), x1 = Math.min(w - 1, (int) Math.max(ax, Math.max(bx, cx)) + 1), y0 = Math.max(0, (int) Math.min(ay, Math.min(by, cy))), y1 = Math.min(h - 1, (int) Math.max(ay, Math.max(by, cy)) + 1);
        float[] l = new float[3]; for (int i = 0; i < 3; i++) { Vector3f q = n[i]; float a = Math.max(0, q.x * -.42f + q.y * -.76f + q.z * -.5f), e = Math.max(0, q.x * .6f + q.y * -.3f + q.z * -.5f); l[i] = Math.min(1.15f, .40f + .62f * a + .18f * e); }
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            float u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / d, v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / d, k = 1 - u - v; if (u < -1e-4 || v < -1e-4 || k < -1e-4) continue;
            float z = u * p[0].z + v * p[1].z + k * p[2].z; int o = y * w + x; if (z >= zb[o]) continue; int c = col;
            if (t != null) { float U = u * uv[0] + v * uv[2] + k * uv[4], Q = u * uv[1] + v * uv[3] + k * uv[5]; U -= Math.floor(U); Q -= Math.floor(Q); c = t.p[Math.min(t.h - 1, (int) (Q * t.h)) * t.w + Math.min(t.w - 1, (int) (U * t.w))]; if ((c >>> 24) < 110) continue; }
            float L = u * l[0] + v * l[1] + k * l[2]; zb[o] = z; px[o] = cl((c >> 16 & 255) * L * r) << 16 | cl((c >> 8 & 255) * L * g) << 8 | cl((c & 255) * L * b);
        }
    }
    static int cl(float v) { return v < 0 ? 0 : v > 255 ? 255 : (int) v; }
    static float ss(float a, float b, float v) { float t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); }
    static void turnY(float[] p, float a) { float c = (float) Math.cos(a), s = (float) Math.sin(a), x = p[0], z = p[2]; p[0] = x * c + z * s; p[2] = -x * s + z * c; x = p[3]; z = p[5]; p[3] = x * c + z * s; p[5] = -x * s + z * c; }
    static void turnX(float[] p, float a, float y0, float z0) { float c = (float) Math.cos(a), s = (float) Math.sin(a), y = p[1] - y0, z = p[2] - z0; p[1] = y0 + y * c - z * s; p[2] = z0 + y * s + z * c; y = p[4]; z = p[5]; p[4] = y * c - z * s; p[5] = y * s + z * c; }
    /** точка кости k (в осях кости) → согнутая: скрутка плеча и предплечья, локоть; носок, голеностоп, колено. То же считает human.vsh */
    static void bent(int k, float[] X, float[] p, float band) {
        boolean arm = k < 4; int i = k & 1; float y = p[1];
        if (arm) { float a = -X[37 + i] * (1 - ss(-.5f, 4.6f, y)) + X[35 + i] * ss(5.2f, 9.6f, y); if (Math.abs(a) > 1e-3f) turnY(p, a); }
        else { float t = X[15 + i] * ss(-1.5f, -2.6f, p[2]) * ss(12.6f, 13.4f, y); if (t > 1e-3f) turnX(p, -t, 14.3f, -1.9f); float a = X[13 + i] * ss(12.2f, 13.5f, y); if (Math.abs(a) > 1e-3f) turnX(p, a, 13.15f, ANKZ); }
        float j = arm ? 4.9f : 7.4f, w = Math.max(0, Math.min(1, (y - j + band) / (2 * band))); if (w > 0) turnX(p, (arm ? -X[k] : X[k]) * w, j, 0);
    }
    static final float ANKZ = .25f; static Matrix4f PELV;
    /** торс: грудь и таз — две кости, между ними поясница */
    /** насколько точка шеи держится за грудь, а не за голову: сзади раньше, под подбородком позже */
    static float neckW(float y, float z) { float f = ss(-1f, -2.4f, z); return ss(-1.6f + 1.0f * f, -.1f + .9f * f, y); }
    static Matrix4f torso(float y, float a, float b) { float w = ss(a, b, y); return w <= 0 ? M[1] : w >= 1 ? PELV : new Matrix4f(M[1]).lerp(PELV, w); }
    static Matrix4f[] M = new Matrix4f[6]; static float[] bend;
    static void put(float[] v, float fr, float fl, Tex t, float r, float g, float b) {
        int n = v.length / 14; Vector3f[] P = new Vector3f[n], N = new Vector3f[n]; float[] p = new float[6]; Vector3f a = new Vector3f(), q = new Vector3f();
        for (int i = 0; i < n; i++) {
            int o = i * 14, k0 = (int) v[o + 8], k1 = (int) v[o + 9]; float w0 = v[o + 10], f = k0 == 2 ? fr : k0 == 3 ? fl : 0; P[i] = new Vector3f(); N[i] = new Vector3f();
            for (int j = 0; j < 2; j++) { int k = j == 0 ? k0 : k1; float w = j == 0 ? w0 : 1 - w0; if (w < .004f) continue; for (int c = 0; c < 3; c++) { p[c] = (v[o + c] + f * v[o + 11 + c]) * 16 - REST[k][c]; p[3 + c] = v[o + 5 + c]; } if (k >= 2) bent(k, bend, p, 1.7f); Matrix4f m = k == 1 ? torso(p[1], 5.2f, 9.8f) : M[k]; m.transformPosition(a.set(p[0], p[1], p[2])); m.transformDirection(q.set(p[3], p[4], p[5])); P[i].add(a.mul(w)); N[i].add(q.mul(w)); }
        }
        quads(P, N, v, 14, t, r, g, b);
    }
    static void quads(Vector3f[] P, Vector3f[] N, float[] v, int row, Tex t, float r, float g, float b) {
        for (int i = 0; i < P.length; i++) { V.transformPosition(P[i]); V.transformDirection(N[i]); if (N[i].lengthSquared() > 0) N[i].normalize(); }
        for (int i = 0; i + 3 < P.length; i += 4) for (int s = 0; s < 2; s++) { int x = i, y = i + 1 + s, z = i + 2 + s; tri(new Vector3f[]{P[x], P[y], P[z]}, new float[]{v[x * row + 3], v[x * row + 4], v[y * row + 3], v[y * row + 4], v[z * row + 3], v[z * row + 4]}, new Vector3f[]{N[x], N[y], N[z]}, t, 0, r, g, b, false); }
    }
    static void gear(String file, Tex t, float band, float r, float g, float b) {
        for (Object[] o : gearMesh(file)) { int k = (int) o[0]; float[] v = (float[]) o[1], p = new float[6]; int n = v.length / 8; Matrix4f m = k == 0 ? new Matrix4f(M[0]).translate(0, -.736f, 0).scale(.60f) : M[k];
            for (int i = 0; i + 2 < n; i += 3) { Vector3f[] P = new Vector3f[3], N = new Vector3f[3]; float[] uv = new float[6]; for (int j = 0; j < 3; j++) { int q = (i + j) * 8; for (int c = 0; c < 3; c++) { p[c] = v[q + c] * 16; p[3 + c] = v[q + 5 + c]; } if (k == 2) p[0] += .7f; if (k == 3) p[0] -= .7f; if (k >= 2) bent(k, bend, p, band); Matrix4f mm = k == 1 ? torso(p[1], 6.6f, 10.6f) : m; P[j] = V.transformPosition(mm.transformPosition(new Vector3f(p[0], p[1], p[2]))); N[j] = V.transformDirection(mm.transformDirection(new Vector3f(p[3], p[4], p[5]))).normalize(); uv[j * 2] = v[q + 3]; uv[j * 2 + 1] = v[q + 4]; } tri(P, uv, N, t, 0, r, g, b, false); } }
    }
    static BufferedImage draw(NpcPose p, Map<String, String> a, float yaw) {
        W = (int) f(a, "w", 230); H = (int) f(a, "h", 330); SC = 9.2f * f(a, "zoom", 1) * SS; zb = new float[W * H * SS * SS]; Arrays.fill(zb, 1e9f); px = new int[W * H * SS * SS]; Arrays.fill(px, 0xC4CCD2);
        V = new Matrix4f().translate(W * SS / 2f, H * SS * .5f, 0).scale(SC).rotateX((float) Math.toRadians(f(a, "pitch", 8))).rotateY((float) Math.toRadians(yaw)).translate(-f(a, "cx", 0), -f(a, "cy", 9), -f(a, "cz", 0));
        for (int i = -3; i < 3; i++) for (int j = -3; j < 3; j++) { Vector3f[] q = new Vector3f[4], n = new Vector3f[4]; int[][] c = {{0, 0}, {1, 0}, {1, 1}, {0, 1}}; for (int k = 0; k < 4; k++) { q[k] = V.transformPosition(new Vector3f((i + c[k][0]) * 8, 24.03f, (j + c[k][1]) * 8)); n[k] = new Vector3f(0, -.5f, 0); } int col = (i + j & 1) == 0 ? 0xA8B0B6 : 0x9CA4AA; tri(new Vector3f[]{q[0], q[1], q[2]}, null, n, null, col, 1, 1, 1, false); tri(new Vector3f[]{q[0], q[2], q[3]}, null, new Vector3f[]{n[0], n[2], n[3]}, null, col, 1, 1, 1, false); }
        bend = p.bend; for (int i = 0; i < 6; i++) M[i] = p.matrix(i); PELV = bend[6] > 0 ? new Matrix4f().translate(bend[7], bend[8], bend[9]).rotate(new Quaternionf().rotationZYX(bend[12], bend[11], bend[10])) : M[1]; boolean fine = f(a, "hands", 1) > 0 && bend[6] > 0;
        String w = a.getOrDefault("wear", "olive"), F = ROOT + "/face/pkg/assets/stalface/", A = ROOT + "/armor/pkg/assets/stalarmor/"; int face = (int) f(a, "face", 3); JsonArray ta = TINT.get(face).getAsJsonArray(); float[] ti = {ta.get(0).getAsFloat() * .93f, ta.get(1).getAsFloat() * .93f, ta.get(2).getAsFloat() * .93f};
        final float[][] b = body(w.startsWith("chem") ? "chem" : CAMO.contains(w) ? "camo" : w); boolean gun = a.get("gun") != null && !a.get("gun").equals("none"); float fr = gun ? 1 : .25f, fl = gun ? 1 : .25f;
        put(b[0], 0, 0, tex(F + "textures/body/" + w + ".jpg"), 1, 1, 1);  JsonObject o = OUT.getAsJsonObject(w); boolean cover = a.containsKey("cover") ? f(a, "cover", 0) > 0 : a.containsKey("vest") || a.containsKey("own") || a.getOrDefault("back", "").startsWith("exo") || !Set.of("olive", "denim", "brown", "sweater", "plaid", "worker", "telnik", "bandit").contains(w); JsonArray fc = o.getAsJsonArray("color"); float[] sn = {.387f, .387f, .387f}; if (cover) { o = o.deepCopy(); if (!"rubber".equals(o.has("glove") ? o.get("glove").getAsString() : "")) o.addProperty("glove", "full"); if (fc == null) { fc = new JsonArray(); for (int i = 0; i < 3; i++) fc.add(.352f); o.add("color", fc); } for (int i = 0; i < 3; i++) sn[i] = fc.get(i).getAsFloat() * 1.1f; put(c("trunk" + w, () -> trunk(b[1])), 0, 0, tex(F + "human/snood.jpg"), sn[0], sn[1], sn[2]); } put(cover ? c("limbs" + w, () -> limbs(noHand(b[1]))) : fine ? c("nohand" + w, () -> noHand(b[1])) : b[1], fr, fl, tex(F + "human/skin.jpg"), ti[0], ti[1], ti[2]); if (fine && f(a, "fingers", 0) > 0) hands(p, a, w, o, F, ti); else if (fine) paws(p, o, F, ti); else if (b[2].length > 0 && o.has("glove")) { String g = o.get("glove").getAsString(); JsonArray c = o.getAsJsonArray("color"); put(b[2], fr, fl, tex(F + "human/glove_" + g + (g.equals("holes") ? ".png" : ".jpg")), c.get(0).getAsFloat(), c.get(1).getAsFloat(), c.get(2).getAsFloat()); }
        String own = a.get("own"), vest = a.get("vest"), back = a.get("back"), mask = a.get("mask"), hel = a.get("helmet"); boolean hair = own == null && hel == null && (mask == null || !mask.startsWith("gp5"));
        if (own == null) { Matrix4f m = new Matrix4f(M[0]).translate(0, -.736f, 0).scale(.60f); for (Object[] h : head(face)) { int k = (int) h[0]; if (k == 4 && !hair || k == 3) continue; float[] v = ((float[]) h[1]).clone(); int n = v.length / 8; Vector3f[] P = new Vector3f[n], N = new Vector3f[n]; for (int i = 0; i < n; i++) { v[i * 8 + 4] = k >= 3 ? v[i * 8 + 4] * 3 - 2 : v[i * 8 + 4] * 1.5f; float nw = k == 0 ? neckW(v[i * 8 + 1] * 10.88f + .096f, v[i * 8 + 2] * 10.88f) : 0; Vector3f q = new Vector3f(v[i * 8] * 16, v[i * 8 + 1] * 16, v[i * 8 + 2] * 16); P[i] = m.transformPosition(new Vector3f(q)); if (nw > 0) P[i].lerp(new Matrix4f(M[1]).translate(0, -.128f, 0).scale(.612f, .68f, .571f).transformPosition(new Vector3f(q)), nw); N[i] = m.transformDirection(new Vector3f(v[i * 8 + 5], v[i * 8 + 6], v[i * 8 + 7])); } quads(P, N, v, 8, tex(ROOT + "/face/skins/assets/stalface/textures/" + face + (k == 4 ? "_h.png" : ".jpg")), 1, 1, 1); }
            if (cover) { float[] v = ru.tvink.stalface.client.Snood.mesh(); int n = v.length / 8; Vector3f[] P = new Vector3f[n], N = new Vector3f[n]; Matrix4f ch = new Matrix4f(M[1]).translate(0, -.736f, 0).scale(.60f).scale(.90f, 1, .84f); for (int i = 0; i < n; i++) { Vector3f q = new Vector3f(v[i * 8] * 16, v[i * 8 + 1] * 16, v[i * 8 + 2] * 16); P[i] = m.transformPosition(new Vector3f(q)).lerp(ch.transformPosition(new Vector3f(q)), ru.tvink.stalface.client.Snood.chest(v[i * 8 + 1], v[i * 8 + 2])); N[i] = m.transformDirection(new Vector3f(v[i * 8 + 5], v[i * 8 + 6], v[i * 8 + 7])); } quads(P, N, v, 8, tex(F + "human/snood.jpg"), sn[0], sn[1], sn[2]); } }
        if (vest != null) gear(A + "vest/" + VEST.get(vest).get("geo").getAsString() + ".bin", tex(A + "textures/vest/" + vest + ".jpg"), 1.7f, 1, 1, 1);
        if (w.startsWith("chem")) { int c = Integer.parseInt(a.getOrDefault("tint", "6d7d3a"), 16); gear(A + "gear/chemtop.bin", tex(A + "textures/gear/chemtop.jpg"), .4f, (c >> 16 & 255) / 204f, (c >> 8 & 255) / 204f, (c & 255) / 204f); }
        for (String g : new String[]{back, own, mask, hel}) if (g != null) gear(A + "gear/" + shape(g) + ".bin", tex(A + "textures/gear/" + g + ".jpg"), .4f, 1, 1, 1);
        if (gun) { float[] v = gun(a.get("gun")); Tex t = tex(GUNS + "/" + a.get("gun") + ".png"); Matrix4f m = new Matrix4f(V).mul(p.gunM); Vector3f[] P = new Vector3f[3], N = new Vector3f[3]; float[] uv = new float[6]; for (int i = 0; i < v.length; i += 15) { for (int j = 0; j < 3; j++) { P[j] = m.transformPosition(new Vector3f(v[i + j * 5], v[i + j * 5 + 1], v[i + j * 5 + 2])); uv[j * 2] = v[i + j * 5 + 3]; uv[j * 2 + 1] = v[i + j * 5 + 4]; } Vector3f n = new Vector3f(P[1]).sub(P[0]).cross(new Vector3f(P[2]).sub(P[0])).normalize(); if (n.z > 0) n.negate(); N[0] = N[1] = N[2] = n; tri(P, uv, N, t, 0, 1.25f, 1.25f, 1.25f, false); } }
        BufferedImage im = new BufferedImage(W, H, BufferedImage.TYPE_INT_RGB); int s2 = SS * SS; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { int r = 0, g = 0, l = 0; for (int i = 0; i < SS; i++) for (int j = 0; j < SS; j++) { int c = px[(y * SS + i) * W * SS + x * SS + j]; r += c >> 16 & 255; g += c >> 8 & 255; l += c & 255; } im.setRGB(x, y, r / s2 << 16 | g / s2 << 8 | l / s2); } return im;
    }
    static float[] limbs(float[] v) { float[] r = new float[v.length]; int n = 0; for (int i = 0; i + 56 <= v.length; i += 56) { boolean arm = true; for (int j = 0; j < 4; j++) { float k = v[i + j * 14 + 8]; if (k < 2 || k > 3 || v[i + j * 14 + 1] * 16 < 4.2f) arm = false; } if (arm) { System.arraycopy(v, i, r, n, 56); n += 56; } } return Arrays.copyOf(r, n); }
    static float[] trunk(float[] v) { float[] r = new float[v.length]; int n = 0; for (int i = 0; i + 56 <= v.length; i += 56) { boolean arm = true; for (int j = 0; j < 4; j++) { float k = v[i + j * 14 + 8]; if (k < 2 || k > 3 || v[i + j * 14 + 1] * 16 < 4.2f) arm = false; } if (!arm) { System.arraycopy(v, i, r, n, 56); for (int j = 0; j < 4; j++) for (int c = 0; c < 3; c++) r[n + j * 14 + c] += r[n + j * 14 + 5 + c] * .001f; n += 56; } } return Arrays.copyOf(r, n); }
    static float[] noHand(float[] v) { float[] r = new float[v.length]; int n = 0; for (int i = 0; i + 56 <= v.length; i += 56) { boolean hand = true; for (int j = 0; j < 4; j++) { int o = i + j * 14; if ((int) v[o + 8] < 2 || (int) v[o + 8] > 3 || v[o + 1] * 16 < 11.0f) hand = false; } if (!hand) { System.arraycopy(v, i, r, n, 56); n += 56; } } return Arrays.copyOf(r, n); }
    // ------------------------------------------------------------ кисти с пальцами (arm.bin), как Arm.java
    static float[] PAW; static float[] pawMesh() {
        if (PAW != null) return PAW; final int n = 6; final float r = .52f; float[] v = new float[6 * n * n * 32]; int o = 0; int[][] C = {{0, 0}, {1, 0}, {1, 1}, {0, 1}};
        for (int a = 0; a < 3; a++) for (int s = -1; s < 2; s += 2) for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) for (int c = 0; c < 4; c++) { int[] q = C[s > 0 ? c : 3 - c]; float[] p = new float[3], d = new float[3]; p[a] = s; float t = (i + q[0]) * 2f / n - 1, u = (j + q[1]) * 2f / n - 1; p[(a + 1) % 3] = Math.signum(t) * (float) Math.pow(Math.abs(t), .7); p[(a + 2) % 3] = Math.signum(u) * (float) Math.pow(Math.abs(u), .7); float len = 0; for (int k = 0; k < 3; k++) { float in = Math.max(r - 1, Math.min(1 - r, p[k])); d[k] = p[k] - in; p[k] = in; len += d[k] * d[k]; } len = (float) Math.sqrt(len); for (int k = 0; k < 3; k++) { d[k] /= len; v[o + k] = p[k] + d[k] * r; v[o + 5 + k] = d[k]; } v[o + 3] = v[o + 2] * .48f + .5f; v[o + 4] = v[o] * .48f + .5f; o += 8; }
        return PAW = v;
    }
    static void paw(Matrix4f h, float a, float b, float x, float z, Tex t, float r, float g, float bl) { Matrix4f m = new Matrix4f(h).translate(0, (a + b) / 2, 0).rotateZ((float) Math.PI / 2).scale((b - a) / 2, x, z); float[] v = pawMesh(); int n = v.length / 8; Vector3f[] P = new Vector3f[n], N = new Vector3f[n]; for (int i = 0; i < n; i++) { P[i] = m.transformPosition(new Vector3f(v[i * 8], v[i * 8 + 1], v[i * 8 + 2])); N[i] = m.transformDirection(new Vector3f(v[i * 8 + 5], v[i * 8 + 6], v[i * 8 + 7])); } quads(P, N, v, 8, t, r, g, bl); }
    /** то же, что Arm.third */
    static void paws(NpcPose p, JsonObject fit, String F, float[] ti) {
        float[] be = p.bend; String kd = fit.has("glove") ? fit.get("glove").getAsString() : null; boolean rub = "rubber".equals(kd), full = rub || "full".equals(kd); try { loadArm(F + "human/arm.bin"); } catch (IOException e) { throw new RuntimeException(e); } Vector3f H0 = H0P[0];
        for (int s = 0; s < 2; s++) { int o = 17 + s * 7; float grip = Math.max(be[31 + s], Math.max(0, Math.min(1, (be[33 + s] - .3f) / .5f))), len = 3.0f - .4f * grip;
            Matrix4f f = new Matrix4f(M[2 + s]).translate(0, 4.9f, 0).rotateX(-be[2 + s]).translate(0, 4.6f, 0); Vector3f d0 = f.transformDirection(new Vector3f(0, 1, 0)).normalize(), d1 = new Vector3f(H0).rotate(new Quaternionf(be[o + 3], be[o + 4], be[o + 5], be[o + 6]).normalize()).normalize(), w = f.getTranslation(new Vector3f()); if (s == 1) d1.x = -d1.x;
            Matrix4f h = new Matrix4f().translation(w).rotate(new Quaternionf().slerp(new Quaternionf().rotationTo(d0, d1), .45f)).mul(new Matrix4f().set(f.get3x3(new Matrix3f()))).translate(s == 0 ? .04f : -.04f, 0, .06f);
            if (!full) paw(h, -.45f, len, 1.13f, 1.17f, tex(F + "human/paw_skin.jpg"), .785f * ti[0], .598f * ti[1], .474f * ti[2]);
            if (kd != null) { JsonArray c = fit.getAsJsonArray("color"); float g = rub ? .74f : .56f; paw(h, -.55f, full ? len + .05f : len * .55f, 1.20f, 1.26f, tex(F + "human/paw_glove.jpg"), c.get(0).getAsFloat() * g, c.get(1).getAsFloat() * g, c.get(2).getAsFloat() * g); } }
    }
    static Vector3f[] J, H0P; static Vector3f[][] AX; static float[][] FP; record AM(float[] v, byte[] b, byte[] w, int[] ix) {} static AM[] AMS;
    static Vector3f v3(DataInputStream in) throws IOException { return new Vector3f(in.readFloat(), in.readFloat(), in.readFloat()); }
    static void loadArm(String f) throws IOException { if (J != null) return; try (var in = in(f)) { in.readInt(); J = new Vector3f[24]; for (int i = 0; i < 24; i++) J[i] = v3(in); H0P = new Vector3f[]{v3(in), v3(in)}; AX = new Vector3f[5][2]; for (int i = 0; i < 5; i++) for (int k = 0; k < 2; k++) AX[i][k] = v3(in); FP = new float[in.readInt()][]; for (int i = 0; i < FP.length; i++) FP[i] = floats(in, 20); AMS = new AM[in.readInt()]; for (int q = 0; q < AMS.length; q++) { int n = in.readInt(), k = in.readInt(); float[] v = floats(in, n * 8); byte[] b = new byte[n * 4], w = new byte[n * 4]; for (int i = 0; i < n; i++) { in.readFully(b, i * 4, 4); in.readFully(w, i * 4, 4); } int[] ix = new int[k]; for (int i = 0; i < k; i++) ix[i] = in.readUnsignedShort(); AMS[q] = new AM(v, b, w, ix); } } }
    static Matrix4f about(Matrix4f m, Quaternionf q, Vector3f j) { return m.translate(j).rotate(q).translate(-j.x, -j.y, -j.z); }
    static void hands(NpcPose p, Map<String, String> a, String wear, JsonObject o, String F, float[] ti) {
        try { loadArm(F + "human/arm.bin"); } catch (IOException e) { throw new RuntimeException(e); } var g = ru.tvink.stalnpc.ai.client.Holds.of(a.getOrDefault("gun", "akm")); if (g == null) g = ru.tvink.stalnpc.ai.client.Holds.of("akm");
        for (int s = 0; s < 2; s++) {
            int k = 17 + s * 7; float[] X = p.bend, f = new float[20]; float on = X[31 + s], cu = X[33 + s]; float[] hold = s == 0 ? g.fr() : g.fl(); for (int i = 0; i < 20; i++) { float fr = cu < .3f ? FP[0][i] + (FP[1][i] - FP[0][i]) * cu / .3f : FP[1][i] + (FP[2][i] - FP[1][i]) * (cu - .3f) / .7f; f[i] = fr + (hold[i] - fr) * on; }
            Vector3f W = new Vector3f(X[k], X[k + 1], X[k + 2]); Quaternionf q = new Quaternionf(X[k + 3], X[k + 4], X[k + 5], X[k + 6]).normalize(); Matrix4f H = new Matrix4f().translate(W).rotate(q).scale(17.72f).translate(-J[3].x, -J[3].y, -J[3].z);
            Vector3f E = M[2 + s].transformPosition(new Vector3f(0, 4.9f, 0)); if (s == 1) E.x = -E.x; Vector3f d = new Vector3f(W).sub(E).normalize(), d0 = new Vector3f(J[3]).sub(J[1]).normalize().rotate(q); Matrix4f[] B = new Matrix4f[19]; Quaternionf al = new Quaternionf().rotationTo(d0, d).mul(q); B[0] = B[1] = B[2] = new Matrix4f().translate(W).rotate(al).scale(17.72f).translate(-J[3].x, -J[3].y, -J[3].z); B[3] = H;
            for (int i = 0; i < 5; i++) { int z = i * 4, j = 4 + i * 3; B[j] = about(new Matrix4f(H), new Quaternionf().rotationAxis(f[z + 1], AX[i][1]).mul(new Quaternionf().rotationAxis(f[z], AX[i][0])), J[j]); B[j + 1] = about(new Matrix4f(B[j]), new Quaternionf().rotationAxis(f[z + 2], AX[i][0]), J[j + 1]); B[j + 2] = about(new Matrix4f(B[j + 1]), new Quaternionf().rotationAxis(f[z + 3], AX[i][0]), J[j + 2]); }
            if (s == 1) for (int i = 0; i < 19; i++) if (i != 1 && i != 2) B[i] = new Matrix4f().scaling(-1, 1, 1).mul(B[i]); if (s == 1) B[1] = B[2] = B[0];
            String kd = o.has("glove") ? o.get("glove").getAsString() : null; boolean rub = "rubber".equals(kd), full = rub || "full".equals(kd); am(AMS[kd == null ? 0 : full ? 3 : 1], B, tex(F + "human/skin.jpg"), ti[0], ti[1], ti[2]);
            if (kd != null) { JsonArray c = o.getAsJsonArray("color"); am(AMS[rub ? 6 : full ? 5 : 4], B, tex(F + "human/glove_" + kd + (kd.equals("holes") ? ".png" : ".jpg")), c.get(0).getAsFloat(), c.get(1).getAsFloat(), c.get(2).getAsFloat()); }
        }
    }
    static void am(AM m, Matrix4f[] B, Tex t, float r, float g, float b) {
        int n = m.v.length / 8; Vector3f[] P = new Vector3f[n], N = new Vector3f[n]; Vector3f a = new Vector3f(); for (int i = 0; i < n; i++) { P[i] = new Vector3f(); N[i] = new Vector3f(); for (int j = 0; j < 4; j++) { float w = (m.w[i * 4 + j] & 255) / 255f; if (w < .004f) continue; Matrix4f q = B[m.b[i * 4 + j]]; P[i].add(q.transformPosition(a.set(m.v[i * 8], m.v[i * 8 + 1], m.v[i * 8 + 2])).mul(w)); N[i].add(q.transformDirection(a.set(m.v[i * 8 + 5], m.v[i * 8 + 6], m.v[i * 8 + 7])).mul(w)); } V.transformPosition(P[i]); V.transformDirection(N[i]).normalize(); }
        for (int i = 0; i < m.ix.length; i += 3) { int x = m.ix[i], y = m.ix[i + 1], z = m.ix[i + 2]; tri(new Vector3f[]{P[x], P[y], P[z]}, new float[]{m.v[x * 8 + 3], m.v[x * 8 + 4], m.v[y * 8 + 3], m.v[y * 8 + 4], m.v[z * 8 + 3], m.v[z * 8 + 4]}, new Vector3f[]{N[x], N[y], N[z]}, t, 0, r, g, b, false); }
    }
    static Map<String, String> SHAPES = new HashMap<>(); static String shape(String g) { return SHAPES.getOrDefault(g, g); }
    static float f(Map<String, String> a, String k, float d) { return a.containsKey(k) ? Float.parseFloat(a.get(k)) : d; }
    static final Set<String> PIST = Set.of("deagle", "usp", "beretta"), HEAVY = Set.of("pkp", "svd", "sv98", "r870", "rpd", "m249", "mg42", "l96a1", "sr25"), SMG = Set.of("vityaz", "p90", "mp7", "bizon", "vector", "evo3", "ppsh");
    static NpcPose pose(Map<String, String> a, float extra) {
        NpcPose p = new NpcPose(); p.human(true); String g = a.get("gun"); p.gun = g != null && !g.equals("none"); if (p.gun) { p.pistol = PIST.contains(g); p.longGun = HEAVY.contains(g); p.support = SMG.contains(g) ? 6 : p.longGun ? 9 : 8; p.gunId = g; }
        p.state = (int) f(a, "state", 0); p.climb = f(a, "climb", 0) > 0; p.eat = f(a, "eat", 0) > 0; p.flags = (int) f(a, "flags", 0); p.crouch = f(a, "crouch", 0) > 0; p.headYaw = (float) Math.toRadians(f(a, "headYaw", 0)); p.headPitch = (float) Math.toRadians(f(a, "headPitch", 0)); p.moveYaw = (float) Math.toRadians(f(a, "move", 0)); p.idle = f(a, "idle", 0) > 0; p.force = (int) f(a, "force", 0); p.seed = (int) f(a, "seed", 0); p.item = f(a, "item", 0) > 0; p.prone = f(a, "prone", 0); p.leanIn = f(a, "lean", 0);
        float t = f(a, "t", 1) + extra, sp = f(a, "speed", 0), dt = 1 / 60f; if (a.containsKey("die")) { p.update(5); p.die(f(a, "die", 1), p.seed); return p; }
        if (t < .5f || a.containsKey("from")) { p.speed = f(a, "from", 0); int st = p.state; p.state = (int) f(a, "was", 1); for (int i = 0; i < 60; i++) p.update(dt); p.state = st; } p.speed = sp; for (float q = 0; q < t; q += dt) { p.turn = f(a, "turn", 0); p.air = f(a, "air", 0) > 0; p.vy = f(a, "vy", 0); p.attack = f(a, "attack", 0); if (a.containsKey("fire") && q % .1f < dt) p.shot(); p.update(dt); } return p;
    }
    public static void main(String[] s) throws Exception {
        ROOT = s[0]; GUNS = s[1]; OUT = JsonParser.parseString(Files.readString(Path.of(ROOT, "face/pkg/assets/stalface/human/outfits.json"))).getAsJsonObject(); TINT = JsonParser.parseString(Files.readString(Path.of(ROOT, "face/pkg/assets/stalface/tints.json"))).getAsJsonArray();
        for (var e : JsonParser.parseString(Files.readString(Path.of(ROOT, "armor/pkg/stalarmor_vests.json"))).getAsJsonArray()) VEST.put(e.getAsJsonObject().get("id").getAsString(), e.getAsJsonObject());
        for (var e : JsonParser.parseString(Files.readString(Path.of(ROOT, "armor/pkg/stalarmor_gear.json"))).getAsJsonArray()) { var o = e.getAsJsonObject(); SHAPES.put(o.get("id").getAsString(), o.get("geo").getAsString()); }
        for (String x : new String[]{"seva", "sphere", "exo", "tanks", "pack", "exoframe"}) for (File f : new File(ROOT, "armor/pkg/assets/stalarmor/textures/gear").listFiles()) { String n = f.getName().replaceAll("\\..*", ""); if (n.equals(x) || n.startsWith(x + "_")) SHAPES.put(n, x.equals("exo") && n.matches("exo_[bgs]") ? "exoframe" : x); }
        JsonObject L = JsonParser.parseString(Files.readString(Path.of(ROOT, "armor/pkg/stalarmor_looks.json"))).getAsJsonObject();
        List<BufferedImage> R = new ArrayList<>(); Map<String, String> all = new HashMap<>(); int cols = 0;
        for (String l : Files.readAllLines(Path.of(s[2]))) {
            l = l.trim(); if (l.isEmpty() || l.startsWith("#")) continue; if (l.startsWith("!")) { for (String k : l.substring(1).trim().split("\\s+")) { String[] q = k.split("=", 2); if (q[0].equals("suit")) { for (String z : new String[]{"wear", "vest", "own", "back", "tint"}) { all.remove(z); if (L.getAsJsonObject(q[1]).has(z)) all.put(z, L.getAsJsonObject(q[1]).get(z).getAsString().replace("#", "")); } continue; } if (q[1].equals("-")) all.remove(q[0]); else all.put(q[0], q[1]); } continue; }
            String[] h = l.split(";", 2); Map<String, String> a = new HashMap<>(all); if (h.length > 1) for (String k : h[1].trim().split("\\s+")) if (!k.isEmpty()) { String[] q = k.split("=", 2); if (q[0].equals("suit")) { for (String z : new String[]{"wear", "vest", "own", "back", "tint"}) { a.remove(z); if (L.getAsJsonObject(q[1]).has(z)) a.put(z, L.getAsJsonObject(q[1]).get(z).getAsString().replace("#", "")); } } else if (q[1].equals("-")) a.remove(q[0]); else a.put(q[0], q[1]); }
            int n = (int) f(a, "n", 1); float cyc = f(a, "cycle", 1); List<BufferedImage> T = new ArrayList<>();
            for (int i = 0; i < n; i++) { NpcPose p = pose(a, i * cyc / n); for (String y : a.getOrDefault("yaws", "35,90").split(",")) T.add(draw(p, a, Float.parseFloat(y))); }
            int tw = 0, th = 0; for (var i : T) { tw += i.getWidth(); th = Math.max(th, i.getHeight()); } BufferedImage o = new BufferedImage(tw, th, BufferedImage.TYPE_INT_RGB); Graphics2D g = o.createGraphics(); int x = 0; for (var i : T) { g.drawImage(i, x, 0, null); x += i.getWidth(); } g.setFont(new Font("SansSerif", Font.BOLD, 15)); g.setColor(Color.BLACK); g.drawString(h[0].trim(), 6, 16); g.setColor(new Color(0x808890)); g.drawRect(0, 0, tw - 1, th - 1); R.add(o);
        }
        int max = (int) f(all, "page", 1400), x = 0, y = 0, rh = 0, tw = 0; List<int[]> pos = new ArrayList<>(); for (var i : R) { if (x > 0 && x + i.getWidth() > max) { x = 0; y += rh; rh = 0; } pos.add(new int[]{x, y}); x += i.getWidth(); tw = Math.max(tw, x); rh = Math.max(rh, i.getHeight()); }
        BufferedImage o = new BufferedImage(tw, y + rh, BufferedImage.TYPE_INT_RGB); Graphics2D g = o.createGraphics(); for (int i = 0; i < R.size(); i++) g.drawImage(R.get(i), pos.get(i)[0], pos.get(i)[1], null);
        var w = ImageIO.getImageWritersByFormatName("jpg").next(); var q = w.getDefaultWriteParam(); q.setCompressionMode(2); q.setCompressionQuality(.9f); try (var io = ImageIO.createImageOutputStream(new File(s[3]))) { new File(s[3]).delete(); } try (var io = ImageIO.createImageOutputStream(new File(s[3]))) { w.setOutput(io); w.write(null, new javax.imageio.IIOImage(o, null, null), q); }
    }
}
