package ru.tvink.stalrefit;

import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferUploader;
import net.minecraft.client.renderer.ShaderInstance;
import org.joml.Matrix4f;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL15;
import org.lwjgl.opengl.GL20;
import org.lwjgl.opengl.GL30;
import org.lwjgl.system.MemoryUtil;

import java.nio.ByteBuffer;

/**
 * Одна копия детали пушки в видеопамяти на все уровни света. tacz-mesh-loader держит отдельную копию на каждый уровень
 * (до восьми), при смене света собирает новую на процессоре и не освобождает временную память — рывки и растущая память.
 * Здесь свет — постоянная величина на весь вызов, грузить заново нечего.
 */
public final class GunGpu {
    private static java.lang.invoke.MethodHandle packs; private static boolean looked;
    /** со сборкой шейдеров работает прежний путь: ей нужен свой вид вершин */
    public static boolean on() {
        if (!looked) { looked = true; try { Class<?> c = Class.forName("net.irisshaders.iris.api.v0.IrisApi"); packs = java.lang.invoke.MethodHandles.publicLookup().unreflect(c.getMethod("isShaderPackInUse")).bindTo(c.getMethod("getInstance").invoke(null)); } catch (Throwable t) { packs = null; } }
        if (packs == null) return true; try { return !(boolean) packs.invoke(); } catch (Throwable t) { return true; }
    }
    private int vao, vbo; private final int quads; private static int ebo, eboQuads;
    public GunGpu(float[] x, float[] y, float[] z, float[] nx, float[] ny, float[] nz, float[] u, float[] v, int n) {
        quads = n / 4; ByteBuffer b = MemoryUtil.memAlloc(n * 24); for (int i = 0; i < n; i++) b.putFloat(x[i]).putFloat(y[i]).putFloat(z[i]).putFloat(u[i]).putFloat(v[i]).put(c(nx[i])).put(c(ny[i])).put(c(nz[i])).put((byte) 0); b.flip();
        vao = GL30.glGenVertexArrays(); vbo = GL15.glGenBuffers(); GlStateManager._glBindVertexArray(vao); GlStateManager._glBindBuffer(GL15.GL_ARRAY_BUFFER, vbo); GL15.glBufferData(GL15.GL_ARRAY_BUFFER, b, GL15.GL_STATIC_DRAW); MemoryUtil.memFree(b);
        GL20.glEnableVertexAttribArray(0); GL20.glVertexAttribPointer(0, 3, GL11.GL_FLOAT, false, 24, 0L); GL20.glEnableVertexAttribArray(2); GL20.glVertexAttribPointer(2, 2, GL11.GL_FLOAT, false, 24, 12L); GL20.glEnableVertexAttribArray(5); GL20.glVertexAttribPointer(5, 3, GL11.GL_BYTE, true, 24, 20L); index(quads);
        GlStateManager._glBindVertexArray(0); BufferUploader.invalidate();
    }
    private static byte c(float f) { return (byte) Math.round(Math.max(-1, Math.min(1, f)) * 127); }
    /** номера вершин одни на все пушки */
    private static void index(int q) {
        if (ebo == 0) ebo = GL15.glGenBuffers(); GlStateManager._glBindBuffer(GL15.GL_ELEMENT_ARRAY_BUFFER, ebo); if (q <= eboQuads) return; q = Math.max(q, 32768); ByteBuffer b = MemoryUtil.memAlloc(q * 24); for (int i = 0; i < q; i++) { int a = i * 4; b.putInt(a).putInt(a + 1).putInt(a + 2).putInt(a + 2).putInt(a + 3).putInt(a); } b.flip(); GL15.glBufferData(GL15.GL_ELEMENT_ARRAY_BUFFER, b, GL15.GL_STATIC_DRAW); MemoryUtil.memFree(b); eboQuads = q;
    }
    public void draw(Matrix4f pose, int light) {
        ShaderInstance s = RenderSystem.getShader(); if (vao == 0 || s == null) return; for (int i = 0; i < 12; i++) s.setSampler("Sampler" + i, RenderSystem.getShaderTexture(i));
        if (s.MODEL_VIEW_MATRIX != null) s.MODEL_VIEW_MATRIX.set(new Matrix4f(RenderSystem.getModelViewMatrix()).mul(pose)); if (s.PROJECTION_MATRIX != null) s.PROJECTION_MATRIX.set(RenderSystem.getProjectionMatrix()); if (s.INVERSE_VIEW_ROTATION_MATRIX != null) s.INVERSE_VIEW_ROTATION_MATRIX.set(RenderSystem.getInverseViewRotationMatrix()); if (s.COLOR_MODULATOR != null) s.COLOR_MODULATOR.set(RenderSystem.getShaderColor()); if (s.GLINT_ALPHA != null) s.GLINT_ALPHA.set(RenderSystem.getShaderGlintAlpha());
        if (s.FOG_START != null) s.FOG_START.set(RenderSystem.getShaderFogStart()); if (s.FOG_END != null) s.FOG_END.set(RenderSystem.getShaderFogEnd()); if (s.FOG_COLOR != null) s.FOG_COLOR.set(RenderSystem.getShaderFogColor()); if (s.FOG_SHAPE != null) s.FOG_SHAPE.set(RenderSystem.getShaderFogShape().getIndex()); if (s.TEXTURE_MATRIX != null) s.TEXTURE_MATRIX.set(RenderSystem.getTextureMatrix()); if (s.GAME_TIME != null) s.GAME_TIME.set(RenderSystem.getShaderGameTime());
        RenderSystem.setupShaderLights(s); s.apply(); GlStateManager._glBindVertexArray(vao); GL20.glVertexAttrib4f(1, 1, 1, 1, 1); GL30.glVertexAttribI2i(3, 0, 10); GL30.glVertexAttribI2i(4, light & 0xFFFF, light >> 16 & 0xFFFF);
        GL11.glDrawElements(GL11.GL_TRIANGLES, quads * 6, GL11.GL_UNSIGNED_INT, 0L); GlStateManager._glBindVertexArray(0); BufferUploader.invalidate(); s.clear();
    }
    public void free() { if (vao != 0) { GL30.glDeleteVertexArrays(vao); GL15.glDeleteBuffers(vbo); vao = 0; } }
}
