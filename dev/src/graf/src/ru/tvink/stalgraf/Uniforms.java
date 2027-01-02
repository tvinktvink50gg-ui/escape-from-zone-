package ru.tvink.stalgraf;

import com.mojang.blaze3d.systems.RenderSystem;
import org.lwjgl.opengl.*;

import java.util.*;

/** Передаёт в шейдер мира воздух, солнце, погоду и слои земли */
public final class Uniforms {
    private static final String[] N = {"sg_Cam", "sg_On", "sg_On2", "sg_TexC", "sg_TexN", "sg_Sun", "sg_SunC", "sg_H0", "sg_H1", "sg_Z", "sg_Fog", "sg_Grade"}; private static final Map<Integer, int[]> LOC = new HashMap<>();
    static void forget() { LOC.clear(); }
    static int[] find(int p, String... n) { int[] a = new int[n.length]; for (int i = 0; i < a.length; i++) a[i] = GL20.glGetUniformLocation(p, n[i]); return a; }
    static void air(int[] l, int k) { Air a = Air.A; GL20.glUniform4f(l[k], a.sx, a.sy, a.sz, a.sun); v3(l[k + 1], a.glow); v3(l[k + 2], a.h0); v3(l[k + 3], a.h1); v3(l[k + 4], a.z); GL20.glUniform4f(l[k + 5], a.end, .85f * Cfg.haze(), a.mist, a.low); }
    private static void v3(int l, float[] v) { GL20.glUniform3f(l, v[0], v[1], v[2]); }
    public static void upload() {
        if (!Patch.live()) return; int p = GL11.glGetInteger(GL20.GL_CURRENT_PROGRAM); if (p == 0) return; int[] l = LOC.computeIfAbsent(p, k -> find(k, N)); if (l[1] < 0) return; Air a = Air.A;
        GL20.glUniform4f(l[0], a.cx, a.cy, a.cz, a.time); GL20.glUniform4f(l[1], a.on ? 1 : 0, a.wet, a.rain, Cfg.relief()); GL20.glUniform2f(l[2], Cfg.reflect() > 0 && a.scene ? 1 : 0, Tex.bad ? 0 : 1); air(l, 5); GL20.glUniform2f(l[11], Cfg.bright(), Cfg.color());
        int act = GL11.glGetInteger(GL13.GL_ACTIVE_TEXTURE); Tex.bind(); GL20.glUniform1i(l[3], 11); GL20.glUniform1i(l[4], 12); GL13.glActiveTexture(act);
    }
}
