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
    /** Игра рисует пушку без отсечения изнанки, а у многих граней есть обратная копия с тёмным светом: обе лежат на одной глубине и спорят —
     *  сверху пушки выходила тень и чёрная штриховка. Здесь каждая грань повёрнута по своей нормали, у одиночных добавлена изнанка, а лишняя сторона отсекается. */
    public GunGpu(float[] x, float[] y, float[] z, float[] nx, float[] ny, float[] nz, float[] u, float[] v, int n) {
        int q = n / 4, k = 0; boolean[] flip = new boolean[q], drop = new boolean[q], twin = new boolean[q]; java.util.HashMap<Long, int[]> seen = new java.util.HashMap<>(q * 2);
        for (int f = 0; f < q; f++) {
            int a = f * 4; float gx = 0, gy = 0, gz = 0, mx = 0, my = 0, mz = 0; long key = 0;
            for (int i = 0; i < 4; i++) { int p = a + i, r = a + (i + 1 & 3); gx += (y[p] - y[r]) * (z[p] + z[r]); gy += (z[p] - z[r]) * (x[p] + x[r]); gz += (x[p] - x[r]) * (y[p] + y[r]); mx += nx[p]; my += ny[p]; mz += nz[p]; }
            flip[f] = gx * mx + gy * my + gz * mz < 0;
            for (int i = 0; i < 4; i++) { int p = a + i; boolean same = false; for (int j = 0; j < i; j++) same |= x[p] == x[a + j] && y[p] == y[a + j] && z[p] == z[a + j]; if (same) continue; long h = Math.round(x[p] * 4096.0) * 73856093L ^ Math.round(y[p] * 4096.0) * 19349663L ^ Math.round(z[p] * 4096.0) * 83492791L; h *= 0x9E3779B97F4A7C15L; key += h ^ h >>> 29; }
            int[] o = seen.get(key); if (o == null) { seen.put(key, new int[]{f}); continue; }
            for (int g : o) { float d = 0; for (int i = 0; i < 4; i++) d += nx[g * 4 + i] * mx + ny[g * 4 + i] * my + nz[g * 4 + i] * mz; if (d < 0) twin[f] = twin[g] = true; else drop[f] = true; }
            if (!drop[f]) { int[] w = java.util.Arrays.copyOf(o, o.length + 1); w[o.length] = f; seen.put(key, w); }
        }
        for (int f = 0; f < q; f++) if (!drop[f]) k += twin[f] ? 1 : 2; quads = k; ByteBuffer b = MemoryUtil.memAlloc(k * 96);
        for (int f = 0; f < q; f++) if (!drop[f]) for (int side = 0; side < (twin[f] ? 1 : 2); side++) for (int i = 0; i < 4; i++) { int p = f * 4 + (flip[f] == (side == 0) ? 3 - i : i); float m = side == 0 ? 1 : -1; b.putFloat(x[p]).putFloat(y[p]).putFloat(z[p]).putFloat(u[p]).putFloat(v[p]).put(c(nx[p] * m)).put(c(ny[p] * m)).put(c(nz[p] * m)).put((byte) 0); } b.flip();
        vao = GL30.glGenVertexArrays(); vbo = GL15.glGenBuffers(); GlStateManager._glBindVertexArray(vao); GlStateManager._glBindBuffer(GL15.GL_ARRAY_BUFFER, vbo); GL15.glBufferData(GL15.GL_ARRAY_BUFFER, b, GL15.GL_STATIC_DRAW); MemoryUtil.memFree(b);
        GL20.glEnableVertexAttribArray(0); GL20.glVertexAttribPointer(0, 3, GL11.GL_FLOAT, false, 24, 0L); GL20.glEnableVertexAttribArray(2); GL20.glVertexAttribPointer(2, 2, GL11.GL_FLOAT, false, 24, 12L); GL20.glEnableVertexAttribArray(5); GL20.glVertexAttribPointer(5, 3, GL11.GL_BYTE, true, 24, 20L); index(quads);
        GlStateManager._glBindVertexArray(0); BufferUploader.invalidate();
    }
    private static byte c(float f) { return (byte) Math.round(Math.max(-1, Math.min(1, f)) * 127); }
    /** номера вершин одни на все пушки */
    private static void index(int q) {
        if (ebo == 0) ebo = GL15.glGenBuffers(); GlStateManager._glBindBuffer(GL15.GL_ELEMENT_ARRAY_BUFFER, ebo); if (q <= eboQuads) return; q = Math.max(q, 32768); ByteBuffer b = MemoryUtil.memAlloc(q * 24); for (int i = 0; i < q; i++) { int a = i * 4; b.putInt(a).putInt(a + 1).putInt(a + 2).putInt(a + 2).putInt(a + 3).putInt(a); } b.flip(); GL15.glBufferData(GL15.GL_ELEMENT_ARRAY_BUFFER, b, GL15.GL_STATIC_DRAW); MemoryUtil.memFree(b); eboQuads = q;
    }
    /** Нормали пушки — в её собственных координатах, а они перевёрнуты: игра светила ей снизу, и верх всегда был в тени. Переносим свет в координаты детали.
     *  В руках свет свой и постоянный (камера: x вправо, y вверх, z к себе): верх и зад светлые, бока ровные, от поворота головы не меняется. */
    static boolean hand; private static final org.joml.Vector3f H0 = new org.joml.Vector3f(-.62f, .72f, .36f), H1 = new org.joml.Vector3f(.62f, .55f, .50f);
    private static void light(com.mojang.blaze3d.shaders.Uniform u, Matrix4f V, org.joml.Vector3f own) {
        if (u == null) return; java.nio.FloatBuffer b = u.getFloatBuffer(); if (b == null) return; float x = own != null ? own.x : b.get(0), y = own != null ? own.y : b.get(1), z = own != null ? own.z : b.get(2);
        u.set(axis(V.m00(), V.m01(), V.m02(), x, y, z), axis(V.m10(), V.m11(), V.m12(), x, y, z), axis(V.m20(), V.m21(), V.m22(), x, y, z));
    }
    private static float axis(float a, float b, float c, float x, float y, float z) { return (a * x + b * y + c * z) / (float) Math.max(1e-9, Math.sqrt(a * a + b * b + c * c)); }
    /** Картинка пушки 2048–4096 точек, а игра берёт из неё ближайшую точку без уменьшенных копий — рябь и лесенки. Здесь — уменьшенные копии,
     *  сглаживание и анизотропия: мелкие надписи и потёртости читаются, при движении не мерцает. */
    private static float aniso = -1;
    private static void smooth(int id) {
        if (id <= 0) return; GlStateManager._activeTexture(33984); GlStateManager._bindTexture(id);
        if (GL11.glGetTexParameteri(3553, 33085) < 4) {
            if (GL11.glGetTexLevelParameteri(3553, 0, 4096) < 512) return;
            GL11.glTexParameteri(3553, 33085, 4); GL11.glTexParameterf(3553, 33083, 4); GL11.glTexParameterf(3553, 34049, -.35f); GL30.glGenerateMipmap(3553);
            if (aniso < 0) aniso = org.lwjgl.opengl.GL.getCapabilities().GL_EXT_texture_filter_anisotropic ? Math.min(8, GL11.glGetFloat(34047)) : 0; if (aniso > 1) GL11.glTexParameterf(3553, 34046, aniso);
        }
        GL11.glTexParameteri(3553, 10241, 9987); GL11.glTexParameteri(3553, 10240, 9729);
    }
    public void draw(Matrix4f pose, int light) {
        ShaderInstance s = RenderSystem.getShader(); if (vao == 0 || s == null) return; for (int i = 0; i < 12; i++) s.setSampler("Sampler" + i, RenderSystem.getShaderTexture(i));
        if (s.MODEL_VIEW_MATRIX != null) s.MODEL_VIEW_MATRIX.set(new Matrix4f(RenderSystem.getModelViewMatrix()).mul(pose)); if (s.PROJECTION_MATRIX != null) s.PROJECTION_MATRIX.set(RenderSystem.getProjectionMatrix()); if (s.INVERSE_VIEW_ROTATION_MATRIX != null) s.INVERSE_VIEW_ROTATION_MATRIX.set(RenderSystem.getInverseViewRotationMatrix()); if (s.COLOR_MODULATOR != null) s.COLOR_MODULATOR.set(RenderSystem.getShaderColor()); if (s.GLINT_ALPHA != null) s.GLINT_ALPHA.set(RenderSystem.getShaderGlintAlpha());
        if (s.FOG_START != null) s.FOG_START.set(RenderSystem.getShaderFogStart()); if (s.FOG_END != null) s.FOG_END.set(RenderSystem.getShaderFogEnd()); if (s.FOG_COLOR != null) s.FOG_COLOR.set(RenderSystem.getShaderFogColor()); if (s.FOG_SHAPE != null) s.FOG_SHAPE.set(RenderSystem.getShaderFogShape().getIndex()); if (s.TEXTURE_MATRIX != null) s.TEXTURE_MATRIX.set(RenderSystem.getTextureMatrix()); if (s.GAME_TIME != null) s.GAME_TIME.set(RenderSystem.getShaderGameTime());
        smooth(RenderSystem.getShaderTexture(0)); RenderSystem.setupShaderLights(s); Matrix4f V = new Matrix4f(RenderSystem.getModelViewMatrix()).mul(pose); light(s.LIGHT0_DIRECTION, V, hand ? H0 : null); light(s.LIGHT1_DIRECTION, V, hand ? H1 : null); s.apply(); GlStateManager._glBindVertexArray(vao); GL20.glVertexAttrib4f(1, 1, 1, 1, 1); GL30.glVertexAttribI2i(3, 0, 10); GL30.glVertexAttribI2i(4, light & 0xFFFF, light >> 16 & 0xFFFF);
        boolean mirror = V.determinant3x3() < 0, cull = GL11.glIsEnabled(GL11.GL_CULL_FACE); if (!cull) GL11.glEnable(GL11.GL_CULL_FACE); if (mirror) GL11.glFrontFace(GL11.GL_CW);
        GL11.glDrawElements(GL11.GL_TRIANGLES, quads * 6, GL11.GL_UNSIGNED_INT, 0L); if (mirror) GL11.glFrontFace(GL11.GL_CCW); if (!cull) GL11.glDisable(GL11.GL_CULL_FACE);
        GlStateManager._glBindVertexArray(0); BufferUploader.invalidate(); s.clear();
    }
    public void free() { if (vao != 0) { GL30.glDeleteVertexArrays(vao); GL15.glDeleteBuffers(vbo); vao = 0; } }
}
