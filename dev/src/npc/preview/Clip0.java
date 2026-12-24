package ru.tvink.stalnpc.ai.client;

import org.joml.*;
import java.lang.Math;

/** мерка проходов для Clip и Fit */
public class Clip0 {
    public static float[] one(NpcPose p, GunShape sh, boolean pistol) {
        float[] r = new float[9]; Matrix4f ua = p.matrix(2).invert(), fa = p.forearm(2).invert(); float[] AR = {-1.9f, 1.9f, .5f, 4.5f, -1.9f, 1.9f}, FA = {-1.8f, 1.8f, 0, 2.6f, -1.8f, 1.8f}; Matrix4f chest = p.matrix(1).invert(), head = p.matrix(0).invert(); Matrix4f[] leg = new Matrix4f[4];
        for (int i = 0; i < 2; i++) { leg[i] = p.matrix(4 + i).invert(); leg[2 + i] = p.matrix(4 + i).translate(0, p.knee, 0).rotateX(p.bend[4 + i]).invert(); }
        for (Vector3f q : sh.pts) { Vector3f w = p.gunM.transformPosition(new Vector3f(q)); if (q.z > 2.5f && !pistol) r[8] = Math.max(r[8], Math.max(GunShape.depth(AR, ua.transformPosition(new Vector3f(w))), GunShape.depth(FA, fa.transformPosition(new Vector3f(w))))); r[0] = Math.max(r[0], GunShape.depth(GunShape.HEAD, head.transformPosition(new Vector3f(w)))); r[1] = Math.max(r[1], GunShape.depth(GunShape.CHEST, chest.transformPosition(new Vector3f(w))));
            for (int i = 0; i < 4; i++) r[2] = Math.max(r[2], GunShape.depth(i < 2 ? GunShape.THIGH : GunShape.SHIN, leg[i].transformPosition(new Vector3f(w)))); r[7] = Math.max(r[7], w.y - 24); }
        for (int i = 2; i < 4; i++) { Matrix4f f = p.forearm(i); for (float y = 1; y <= 5.5f; y += .9f) for (int k = 0; k < 4; k++) { Vector3f w = f.transformPosition(new Vector3f(k < 2 ? -1.7f : 1.7f, y, k % 2 == 0 ? -1.7f : 1.7f)); r[3] = Math.max(r[3], GunShape.depth(GunShape.HEAD, head.transformPosition(new Vector3f(w)))); r[4] = Math.max(r[4], GunShape.depth(GunShape.CHEST, chest.transformPosition(new Vector3f(w)))); }
            Vector3f h = f.transformPosition(new Vector3f(0, p.palm - p.elbow, 0)); if (i == 2 && p.state != 9) r[5] = Math.max(r[5], h.distance(p.gunM.transformPosition(new Vector3f(0, pistol ? 1.3f : 0, pistol ? 1.7f : 0)))); if (i == 3 && (p.state < 3 || p.state == 5) && p.force == 0) { float best = 99; for (float z = -14; z < 3; z += .25f) best = Math.min(best, h.distance(p.gunM.transformPosition(new Vector3f(.5f, pistol ? 1.6f : -.3f, z)))); r[6] = Math.max(r[6], best); } }
        return r;
    }
}
