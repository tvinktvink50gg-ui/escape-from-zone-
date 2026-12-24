package ru.tvink.stalnpc.ai.client;

import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.util.HashMap;
import java.util.Map;

/**
 * Как человек держит каждую пушку (face/holds.py → holds.bin): кисти, углы пальцев, приклад, прицел, магазин, затвор — в точках модели от рукоятки.
 * Кисть — место запястья и поворот «оси кисти → оси пушки»; левая — в мире, отражённом по x.
 */
public final class Holds {
    private Holds() {}
    /** wr, wl — запястья; qr, ql — повороты; fr, fl — 20 углов пальцев */
    public record Gun(Vector3f wr, Quaternionf qr, float[] fr, Vector3f wl, Quaternionf ql, float[] fl, float buttY, float buttZ, float muzzle, Vector3f sight, Vector3f mag, float low, Vector3f bolt) {}
    /** запястье, направление пальцев и ладони в осях кисти (метры, arm.py) */
    static final Vector3f WRIST = new Vector3f(.4882f, .2633f, -.2070f), H0 = new Vector3f(.4309f, -.4742f, -.7678f), PN0 = new Vector3f(-.7459f, -.6655f, -.0241f);
    private static Map<String, Gun> all;

    public static Gun of(String id) {
        if (all == null) {
            all = new HashMap<>();
            try (var s = Holds.class.getResourceAsStream("/holds.bin"); var in = new DataInputStream(new BufferedInputStream(s))) {
                if (in.readInt() != 0x53544844) throw new IllegalStateException("не хваты"); int n = in.readInt();
                for (int i = 0; i < n; i++) {
                    String k = in.readUTF(); Matrix4f r = m(in); float[] fr = f(in, 20); Matrix4f l = m(in); float[] fl = f(in, 20), x = f(in, 13);
                    all.put(k, new Gun(r.transformPosition(new Vector3f(WRIST)), r.getNormalizedRotation(new Quaternionf()), fr, l.transformPosition(new Vector3f(WRIST)), l.getNormalizedRotation(new Quaternionf()), fl, x[0], x[1], x[2], new Vector3f(x[3], x[4], x[5]), new Vector3f(x[6], x[7], x[8]), x[9], new Vector3f(x[10], x[11], x[12])));
                }
            } catch (Exception e) { System.err.println("holds.bin: " + e); }
        }
        if (id == null) return all.get("akm"); int c = id.indexOf(':'); Gun g = all.get(c < 0 ? id : id.substring(c + 1)); return g;
    }
    private static float[] f(DataInputStream in, int n) throws java.io.IOException { float[] a = new float[n]; for (int i = 0; i < n; i++) a[i] = in.readFloat(); return a; }
    private static Matrix4f m(DataInputStream in) throws java.io.IOException { float[] m = f(in, 12); return new Matrix4f(m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0, m[3], m[7], m[11], 1); }
}
