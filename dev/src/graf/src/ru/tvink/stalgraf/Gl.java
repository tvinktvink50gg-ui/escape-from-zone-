package ru.tvink.stalgraf;

import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferUploader;
import org.joml.Matrix4f;
import org.lwjgl.opengl.*;

import java.util.HashMap;
import java.util.Map;

/** Своя маленькая программа видеокарты без буферов вершин: всё считается по номеру вершины */
final class Gl {
    private static int vao; final int id; private final Map<String, Integer> loc = new HashMap<>(); final int[] air; private final float[] m = new float[16]; private int was;
    Gl(String name) {
        int v = one(GL20.GL_VERTEX_SHADER, name + ".vsh"), f = one(GL20.GL_FRAGMENT_SHADER, name + ".fsh"); id = GL20.glCreateProgram(); GL20.glAttachShader(id, v); GL20.glAttachShader(id, f); GL20.glLinkProgram(id); GL20.glDeleteShader(v); GL20.glDeleteShader(f); if (GL20.glGetProgrami(id, GL20.GL_LINK_STATUS) != 1) throw new IllegalStateException(GL20.glGetProgramInfoLog(id)); air = Uniforms.find(id, "sg_Sun", "sg_SunC", "sg_H0", "sg_H1", "sg_Z", "sg_Fog");
    }
    private static int one(int t, String n) { int s = GL20.glCreateShader(t); GL20.glShaderSource(s, "#version 150 core\n" + Patch.text("air.glsl") + Patch.text(n)); GL20.glCompileShader(s); if (GL20.glGetShaderi(s, GL20.GL_COMPILE_STATUS) != 1) throw new IllegalStateException(n + ": " + GL20.glGetShaderInfoLog(s)); return s; }
    int u(String n) { return loc.computeIfAbsent(n, k -> GL20.glGetUniformLocation(id, k)); }
    void mat(String n, Matrix4f q) { GL20.glUniformMatrix4fv(u(n), false, q.get(m)); }
    void begin() { was = GL11.glGetInteger(GL20.GL_CURRENT_PROGRAM); if (vao == 0) vao = GlStateManager._glGenVertexArrays(); BufferUploader.reset(); GlStateManager._glBindVertexArray(vao); GL20.glUseProgram(id); Uniforms.air(air, 0); }
    void end() { GL20.glUseProgram(was); GlStateManager._glBindVertexArray(0); BufferUploader.reset(); RenderSystem.depthMask(true); RenderSystem.enableDepthTest(); RenderSystem.enableCull(); RenderSystem.disableBlend(); RenderSystem.defaultBlendFunc(); }
}
