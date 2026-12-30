package ru.tvink.stalface.client;

import com.google.gson.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import ru.tvink.stalface.StalFace;

import java.io.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Скруглённое тело: коробочные торс, руки и ноги у всех костюмов, броников и у голого тела чуть закруглены прямо при чтении файла — сами файлы костюмов не меняются. */
public final class Round {
    private Round() {}

    public static Optional<Resource> of(ResourceLocation id, Optional<Resource> r) {
        if (r == null || r.isEmpty() || Conf.round <= 0) return r; String n = id.getNamespace(), p = id.getPath(); int k = n.equals("stalzone") ? p.startsWith("meshes/") && p.endsWith(".bin") ? 1 : p.startsWith("models/gltf/suits/") && p.endsWith(".glb") ? 2 : 0 : n.equals("stalarmor") && p.startsWith("vest/box_") ? 3 : 0;
        if (k == 0) return r; Resource o = r.get();
        return Optional.of(new Resource(o.source(), () -> { byte[] b; try (var in = o.open()) { b = in.readAllBytes(); } try { b = k == 1 ? bin(b.clone()) : k == 2 ? glb(b.clone()) : vest(b.clone()); } catch (Exception e) { StalFace.LOG.warn("скругление {}", id, e); } return new ByteArrayInputStream(b); }));
    }

    private static float ss(float a, float b, float x) { float t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }
    /** точка в местах кости (1/16 блока, y вниз) → на скруглённом теле */
    static void at(int bone, float[] p) {
        float x = p[0], y = p[1], z = p[2], cx, hx, hz, k, w, f, g; boolean arm = bone == 2 || bone == 3; int out = bone == 2 || bone == 4 ? -1 : 1;                // наружная сторона
        if (bone == 1) { cx = 0; hx = 4.3f; hz = 2.35f; k = 2.8f; w = .35f + .65f * ss(1.5f, 6.5f, y); f = 1 - .035f * ss(2.5f, -.5f, y) - .05f * ss(5, 8.5f, y) * ss(12.5f, 10, y); g = 1 + .10f * ss(-.5f, 3, y) * ss(8.5f, 4.5f, y); }
        else if (arm) { cx = out * 1.1f; hx = hz = 2.35f; k = 2.35f; float t = ss(1.4f, -2.7f, y); w = (x - cx) * out < 0 ? .20f + .70f * ss(2.5f, 7, y) : 1; f = g = 1 - .30f * t * t * ((x - cx) * out < 0 ? 0 : 1) - .05f * ss(2, 8, y); }
        else if (bone == 4 || bone == 5) { cx = out * .1f; hx = hz = 2.2f; k = 2.6f; w = (x - cx) * out < 0 ? .5f : 1; f = g = 1 - .05f * ss(1, 6.5f, y) * ss(11, 8, y); }
        else return;
        float a = (x - cx) / hx, b = z / hz, r = Math.max(Math.abs(a), Math.abs(b)); if (r < 1e-4f) return; a /= r; b /= r;
        float s = (float) Math.pow(Math.pow(Math.abs(a), k) + Math.pow(Math.abs(b), k), -1 / k), m = Math.min(r, 1), q = w * Conf.round;
        p[0] += (a * ((1 + (s - 1) * q) * (1 + (f - 1) * Conf.round) - 1)) * m * hx; p[2] += (b * ((1 + (s - 1) * q) * (1 + (g - 1) * Conf.round) - 1)) * m * hz;
    }
    /** вершина в блоках и её нормаль */
    private static void vertex(int bone, float[] v) {
        if (bone < 1 || bone > 5) return; float x = v[0] * 16, y = v[1] * 16, z = v[2] * 16, nx = v[3], ny = v[4], nz = v[5], e = .06f; float[] o = {x, y, z}; at(bone, o);
        float ax = 0, ay = 0, az = 0; if (Math.abs(ny) < .9f) { ax = nz; az = -nx; } else { ay = -nz; az = ny; } float l = (float) Math.sqrt(ax * ax + ay * ay + az * az); if (l > 1e-6f) {
            ax /= l; ay /= l; az /= l; float bx = ny * az - nz * ay, by = nz * ax - nx * az, bz = nx * ay - ny * ax; float[] p = {x + ax * e, y + ay * e, z + az * e}, q = {x + bx * e, y + by * e, z + bz * e}; at(bone, p); at(bone, q);
            for (int i = 0; i < 3; i++) { p[i] -= o[i]; q[i] -= o[i]; } float cx = p[1] * q[2] - p[2] * q[1], cy = p[2] * q[0] - p[0] * q[2], cz = p[0] * q[1] - p[1] * q[0], c = (float) Math.sqrt(cx * cx + cy * cy + cz * cz); if (c > 1e-9f) { if (cx * nx + cy * ny + cz * nz < 0) c = -c; v[3] = cx / c; v[4] = cy / c; v[5] = cz / c; }
        }
        v[0] = o[0] / 16; v[1] = o[1] / 16; v[2] = o[2] / 16;
    }
    /** n вершин: место с p, нормаль с q, шаг s байт */
    private static void run(ByteBuffer b, int bone, int p, int sp, int q, int sq, int n) { float[] v = new float[6]; for (int i = 0; i < n; i++, p += sp, q += sq) { for (int c = 0; c < 3; c++) { v[c] = b.getFloat(p + c * 4); v[3 + c] = b.getFloat(q + c * 4); } vertex(bone, v); for (int c = 0; c < 3; c++) { b.putFloat(p + c * 4, v[c]); b.putFloat(q + c * 4, v[3 + c]); } } }

    private static byte[] bin(byte[] a) { ByteBuffer b = ByteBuffer.wrap(a); if (b.getInt(0) != 0x53544D32) return a; int n = b.getInt(4), o = 8; for (int i = 0; i < n; i++) { int bone = b.get(o), c = b.getInt(o + 2); o += 6; run(b, bone, o, 32, o + 12, 32, c); o += c * 32; } return a; }
    private static byte[] vest(byte[] a) { ByteBuffer b = ByteBuffer.wrap(a); int l = b.getInt(4), o = 8; for (int i = 0; i < l; i++) { int n = b.getInt(o); o += 4; for (int j = 0; j < n; j++) { int bone = b.getInt(o), c = b.getInt(o + 4); o += 8; run(b, bone, o, 32, o + 20, 32, c); o += c * 32; } } return a; }
    private static byte[] glb(byte[] a) {
        ByteBuffer b = ByteBuffer.wrap(a).order(ByteOrder.LITTLE_ENDIAN); if (b.getInt(0) != 0x46546C67) return a; int jl = b.getInt(12), data = 20 + jl + 8; JsonObject j = JsonParser.parseString(new String(a, 20, jl, StandardCharsets.UTF_8)).getAsJsonObject(); JsonArray ac = j.getAsJsonArray("accessors"), bv = j.getAsJsonArray("bufferViews"), ms = j.getAsJsonArray("meshes"); Set<Integer> done = new HashSet<>();
        for (JsonElement e : j.getAsJsonArray("nodes")) {
            JsonObject d = e.getAsJsonObject(); if (!d.has("mesh") || !d.has("name") || !d.get("name").getAsString().matches("b[1-5].*")) continue; int bone = d.get("name").getAsString().charAt(1) - '0';
            for (JsonElement q : ms.get(d.get("mesh").getAsInt()).getAsJsonObject().getAsJsonArray("primitives")) {
                JsonObject t = q.getAsJsonObject().getAsJsonObject("attributes"); if (!t.has("POSITION") || !t.has("NORMAL")) continue; int p = t.get("POSITION").getAsInt(); if (!done.add(p)) continue; int[] P = where(ac, bv, p), N = where(ac, bv, t.get("NORMAL").getAsInt()); if (P != null && N != null) run(b, bone, data + P[0], P[1], data + N[0], N[1], P[2]);
            }
        }
        return a;
    }
    private static int[] where(JsonArray ac, JsonArray bv, int i) { JsonObject a = ac.get(i).getAsJsonObject(); if (a.get("componentType").getAsInt() != 5126 || !a.has("bufferView")) return null; JsonObject v = bv.get(a.get("bufferView").getAsInt()).getAsJsonObject(); return new int[]{(a.has("byteOffset") ? a.get("byteOffset").getAsInt() : 0) + (v.has("byteOffset") ? v.get("byteOffset").getAsInt() : 0), v.has("byteStride") ? v.get("byteStride").getAsInt() : 12, a.get("count").getAsInt()}; }
}
