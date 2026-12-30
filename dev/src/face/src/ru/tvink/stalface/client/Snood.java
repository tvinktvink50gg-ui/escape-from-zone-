package ru.tvink.stalface.client;

/** Горловина: ткань вокруг шеи у военной одежды и брони — вместо голой кожи. Чистая математика, ею же пользуется «сцена» (npc/preview/Stage). Координаты — как у вершин головы, лицо к −z. */
public final class Snood {
    private Snood() {}
    private static final int R = 13, A = 36; private static float[] mesh;
    /** насколько точка держится за грудь (0 — за голову); y, z — вершины головы */
    public static float chest(float y, float z) { return ss(-1.55f, .15f, y * 9.6f - .736f); }
    private static float ss(float a, float b, float x) { float t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }
    private static float at(float y, float... k) { int n = k.length / 2; if (y <= k[0]) return k[1]; for (int i = 1; i < n; i++) if (y <= k[i * 2]) { float t = (y - k[i * 2 - 2]) / (k[i * 2] - k[i * 2 - 2]); t = t * t * (3 - 2 * t); return k[i * 2 - 1] + (k[i * 2 + 1] - k[i * 2 - 1]) * t; } return k[n * 2 - 1]; }
    /** точка: j — ряд снизу вверх (последние два — завёрнутый край), i — вокруг */
    private static float[] point(int j, int i) {
        double a = 2 * Math.PI * i / A; float s = (float) Math.sin(a), c = (float) -Math.cos(a), back = (1 + c) / 2, t = Math.min(1, j / (R - 3f)), top = -1.42f - 1.0f * back * back, y = 1.5f + (top - 1.5f) * t;      // c = −1 — лицо
        float x = at(y, -2.6f, 2.58f, -1.8f, 2.34f, -1.1f, 2.50f, -.5f, 2.72f, .4f, 2.75f, 1.5f, 2.9f), f = at(y, -2.6f, 3.2f, -1.8f, 2.95f, -.9f, 2.86f, .2f, 2.5f, 1.5f, 2.2f), b = at(y, -2.6f, 2.50f, -1.6f, 2.42f, -.6f, 2.66f, .6f, 2.8f, 1.5f, 2.6f), zr = (f + b) / 2, z0 = (b - f) / 2;
        double n = 5.0; float r = (float) (1 / Math.pow(Math.pow(Math.abs(s) / x, n) + Math.pow(Math.abs(c) / zr, n), 1 / n));
        float fold = .085f * (float) Math.sin(y * 5.4f + .9f * Math.sin(a * 2 + .7f) + .5f * Math.sin(a * 5)) + .05f * (float) Math.sin(y * 9.5f + 2 * Math.sin(a * 3 + 2)); r += fold * (1 - .6f * t * t);
        if (j == R - 2) { r -= .13f; y -= .10f; } else if (j == R - 1) { r -= .55f; y += .05f; }
        return new float[]{s * r / 9.6f, (y + .736f) / 9.6f, (c * r + z0) / 9.6f};
    }
    /** четвёрками по 8 чисел: место, развёртка, нормаль */
    public static float[] mesh() {
        if (mesh != null) return mesh; float[][][] p = new float[R][A][], q = new float[R][A][]; for (int j = 0; j < R; j++) for (int i = 0; i < A; i++) p[j][i] = point(j, i);
        for (int j = 0; j < R; j++) for (int i = 0; i < A; i++) { float[] l = p[j][(i + A - 1) % A], r = p[j][(i + 1) % A], d = p[Math.max(0, j - 1)][i], u = p[Math.min(R - 1, j + 1)][i]; float ax = r[0] - l[0], ay = r[1] - l[1], az = r[2] - l[2], bx = u[0] - d[0], by = u[1] - d[1], bz = u[2] - d[2], nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx, len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz); if (nx * p[j][i][0] + nz * p[j][i][2] < 0 && j < R - 1) len = -len; q[j][i] = new float[]{nx / len, ny / len, nz / len}; }
        float[] v = new float[(R - 1) * A * 32]; int o = 0; int[][] C = {{0, 0}, {0, 1}, {1, 1}, {1, 0}};
        for (int j = 0; j < R - 1; j++) for (int i = 0; i < A; i++) for (int[] c : C) { int a = j + c[0], b = (i + c[1]) % A; System.arraycopy(p[a][b], 0, v, o, 3); v[o + 3] = (i + c[1]) * 4f / A; v[o + 4] = a * 1.1f / R; System.arraycopy(q[a][b], 0, v, o + 5, 3); o += 8; }
        return mesh = v;
    }
}
