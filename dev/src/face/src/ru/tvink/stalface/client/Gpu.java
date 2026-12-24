package ru.tvink.stalface.client;

import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.OutlineBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.ShaderInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.client.event.RegisterShadersEvent;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL15;
import org.lwjgl.opengl.GL20;
import org.lwjgl.opengl.GL30;
import org.lwjgl.system.MemoryUtil;
import ru.tvink.stalface.StalFace;

import java.nio.ByteBuffer;
import java.nio.FloatBuffer;

/**
 * Люди и снаряжение рисуются видеокартой: сетка загружается один раз, каждый кадр уходят только матрицы костей.
 * Со сборками шейдеров (Oculus) и для обводки остаётся прежний путь через процессор.
 */
public final class Gpu {
    private Gpu() {}
    private static ShaderInstance shader; private static int[] loc; private static final String[] NAMES = {"Pose", "NormalPose", "Bones", "Joint", "Bend", "Deltas", "Spot", "Mode", "Tint", "Detail", "Near", "Cut", "Tail"};
    private static final VertexFormat FORMAT = new VertexFormat(com.google.common.collect.ImmutableMap.<String, VertexFormatElement>builder().put("Position", DefaultVertexFormat.ELEMENT_POSITION).put("UV0", DefaultVertexFormat.ELEMENT_UV0).put("Normal", DefaultVertexFormat.ELEMENT_NORMAL)
            .put("Bone", new VertexFormatElement(0, VertexFormatElement.Type.UBYTE, VertexFormatElement.Usage.GENERIC, 4)).put("Weight", new VertexFormatElement(0, VertexFormatElement.Type.UBYTE, VertexFormatElement.Usage.GENERIC, 4)).put("Delta", new VertexFormatElement(0, VertexFormatElement.Type.FLOAT, VertexFormatElement.Usage.GENERIC, 3)).build());
    private static final ResourceLocation DETAIL = new ResourceLocation("stalface", "human/detail"); private static boolean detail;
    static boolean off = Boolean.getBoolean("stalface.cpu"); private static java.lang.invoke.MethodHandle packs; private static boolean looked;

    static void init(net.minecraftforge.eventbus.api.IEventBus b) {
        b.addListener((RegisterShadersEvent e) -> { try { e.registerShader(new ShaderInstance(e.getResourceProvider(), new ResourceLocation("stalface", "human"), FORMAT), s -> { shader = s; loc = null; }); } catch (Exception x) { StalFace.LOG.error("шейдер людей: рисует процессор", x); shader = null; } });
    }
    private static boolean shaderpack() {
        if (!looked) { looked = true; try { Class<?> c = Class.forName("net.irisshaders.iris.api.v0.IrisApi"); var l = java.lang.invoke.MethodHandles.publicLookup(); packs = l.unreflect(c.getMethod("isShaderPackInUse")).bindTo(c.getMethod("getInstance").invoke(null)); } catch (Throwable t) { packs = null; } }
        if (packs == null) return false; try { return (boolean) packs.invoke(); } catch (Throwable t) { return false; }
    }
    /** можно ли рисовать видеокартой прямо сейчас */
    public static boolean ready(MultiBufferSource b) { return !off && shader != null && !(b instanceof OutlineBufferSource) && !shaderpack(); }

    /** сетка в памяти видеокарты: на вершину 44 байта */
    public static final class Mesh {
        private int vao, vbo, ebo; public final int count; private final int type;
        /** v — по 8 чисел: место, развёртка, нормаль; b, w — по 4 кости и веса 0…255; d — сдвиги по 3 числа или null; ix — номера вершин треугольников */
        public Mesh(float[] v, byte[] b, byte[] w, float[] d, int[] ix) {
            int n = v.length / 8; count = ix.length; boolean small = n < 65536; type = small ? GL11.GL_UNSIGNED_SHORT : GL11.GL_UNSIGNED_INT; ByteBuffer o = MemoryUtil.memAlloc(n * 44), q = MemoryUtil.memAlloc(ix.length * (small ? 2 : 4));
            for (int i = 0; i < n; i++) {
                int k = i * 8; o.putFloat(v[k]).putFloat(v[k + 1]).putFloat(v[k + 2]).putFloat(v[k + 3]).putFloat(v[k + 4]); for (int c = 0; c < 3; c++) o.put((byte) Math.round(Math.max(-1, Math.min(1, v[k + 5 + c])) * 127)); o.put((byte) 0);
                o.put(b, i * 4, 4).put(w, i * 4, 4); for (int c = 0; c < 3; c++) o.putFloat(d == null ? 0 : d[i * 3 + c]);
            }
            for (int i : ix) if (small) q.putShort((short) i); else q.putInt(i);
            o.flip(); q.flip(); vao = GL30.glGenVertexArrays(); vbo = GL15.glGenBuffers(); ebo = GL15.glGenBuffers(); GlStateManager._glBindVertexArray(vao); GlStateManager._glBindBuffer(GL15.GL_ARRAY_BUFFER, vbo); GL15.glBufferData(GL15.GL_ARRAY_BUFFER, o, GL15.GL_STATIC_DRAW); GlStateManager._glBindBuffer(GL15.GL_ELEMENT_ARRAY_BUFFER, ebo); GL15.glBufferData(GL15.GL_ELEMENT_ARRAY_BUFFER, q, GL15.GL_STATIC_DRAW);
            at(0, 3, GL11.GL_FLOAT, false, 0); at(1, 2, GL11.GL_FLOAT, false, 12); at(2, 3, GL11.GL_BYTE, true, 20); at(3, 4, GL11.GL_UNSIGNED_BYTE, false, 24); at(4, 4, GL11.GL_UNSIGNED_BYTE, true, 28); at(5, 3, GL11.GL_FLOAT, false, 32);
            GlStateManager._glBindVertexArray(0); BufferUploader.invalidate(); MemoryUtil.memFree(o); MemoryUtil.memFree(q);
        }
        private static void at(int i, int n, int t, boolean norm, long off) { GL20.glEnableVertexAttribArray(i); GL20.glVertexAttribPointer(i, n, t, norm, 44, off); }
        public void free() { if (vao != 0) { GL30.glDeleteVertexArrays(vao); GL15.glDeleteBuffers(vbo); GL15.glDeleteBuffers(ebo); vao = 0; } }
    }
    /** вершины четвёрками (как в старых файлах) → треугольники без повторов */
    static int[] quads(int n) { int[] r = new int[n / 4 * 6]; for (int i = 0; i < n / 4; i++) { int a = i * 4, k = i * 6; r[k] = a; r[k + 1] = a + 1; r[k + 2] = a + 2; r[k + 3] = a; r[k + 4] = a + 2; r[k + 5] = a + 3; } return r; }

    // ------------------------------------------------------------ состояние рисования
    private static final FloatBuffer BONES = MemoryUtil.memAllocFloat(96 * 4), SIX = MemoryUtil.memAllocFloat(24), M4 = MemoryUtil.memAllocFloat(16), M3 = MemoryUtil.memAllocFloat(9);
    public static final Matrix4f[] bones = new Matrix4f[32]; static { for (int i = 0; i < 32; i++) bones[i] = new Matrix4f(); }
    /** начала костей (в блоках), место сгиба, угол и ширина сгиба — только для тела от третьего лица */
    static final float[] joint = new float[24], bend = new float[24];
    public static float d0, d1, d2; static float mask; /** кости тела с суставами (Body.bones) */ static boolean man;
    private static ShaderInstance on;
    /** своё тело: у глаз — угол зрения рук (H/W), у ступней — угол зрения мира; cut — где обрезано плечо тела; tail — с какого места рисовать руку перед камерой */
    static float near = 1, cutR = 9, cutL = 9; static final float NEAR0 = .75f, NEAR1 = 1.55f, FAR = .35f; static final org.joml.Vector4f tail = new org.joml.Vector4f(0, 0, 0, -1); static int cull;

    /** плечи снаряжения на коробочном теле */
    public static void arms(float x, float y) { joint[8] = -x / 16; joint[12] = x / 16; joint[9] = joint[13] = y / 16; }
    /** подготовить кости; skin — веса четырёх костей без сгибов (руки от первого лица) */
    public static void pose(PoseStack.Pose p, int light, int overlay, boolean skin, int n) {
        ShaderInstance s = shader; if (loc == null) { loc = new int[NAMES.length]; for (int i = 0; i < loc.length; i++) loc[i] = GL20.glGetUniformLocation(s.getId(), NAMES[i]); }
        s.apply(); BONES.clear(); for (int i = 0; i < n; i++) { Matrix4f m = bones[i]; BONES.put(m.m00()).put(m.m10()).put(m.m20()).put(m.m30()).put(m.m01()).put(m.m11()).put(m.m21()).put(m.m31()).put(m.m02()).put(m.m12()).put(m.m22()).put(m.m32()); } BONES.flip();
        GL20.glUniformMatrix4fv(loc[0], false, p.pose().get(M4)); GL20.glUniformMatrix3fv(loc[1], false, p.normal().get(M3)); GL20.glUniform4fv(loc[2], BONES);
        if (!skin) { SIX.clear(); SIX.put(joint).flip(); GL20.glUniform4fv(loc[3], SIX); SIX.clear(); SIX.put(bend).flip(); GL20.glUniform4fv(loc[4], SIX); }
        GL20.glUniform4f(loc[5], d0, d1, d2, 0); GL20.glUniform4f(loc[6], light & 0xFFFF, light >> 16 & 0xFFFF, overlay & 0xFFFF, overlay >> 16 & 0xFFFF); GL20.glUniform4f(loc[7], skin ? 1 : 0, mask, man && !skin ? 1 : 0, 0); GL20.glUniform4f(loc[10], near, near == 1 ? 9 : NEAR0, near == 1 ? 10 : NEAR1, near == 1 ? 1 : 1 + (near - 1) * FAR); GL20.glUniform4f(loc[11], cutR, cutL, 0, 0); GL20.glUniform4f(loc[12], tail.x, tail.y, tail.z, tail.w); s.clear();
    }
    /** нарисовать сетку: картинка, оттенок, мелкий рельеф (сила, повторы), блеск, ткань ли */
    public static void draw(Mesh m, ResourceLocation tex, boolean soft, float r, float g, float b, float bump, float tile, float gloss, boolean cloth) {
        if (m == null || m.count == 0) return; ShaderInstance s = shader; RenderType rt = soft ? RenderType.entityTranslucent(tex) : RenderType.entityCutoutNoCull(tex); rt.setupRenderState();
        if (!detail) { detail = true; try (var in = Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalface", "human/detail.png"))) { var t = new Soft(com.mojang.blaze3d.platform.NativeImage.read(com.mojang.blaze3d.platform.NativeImage.Format.RGBA, in), true); Minecraft.getInstance().getTextureManager().register(DETAIL, t); } catch (Exception e) { StalFace.LOG.error("рельеф", e); } }
        for (int i = 0; i < 3; i++) s.setSampler("Sampler" + i, RenderSystem.getShaderTexture(i)); s.setSampler("Sampler3", Minecraft.getInstance().getTextureManager().getTexture(DETAIL));
        if (s.MODEL_VIEW_MATRIX != null) s.MODEL_VIEW_MATRIX.set(RenderSystem.getModelViewMatrix()); if (s.PROJECTION_MATRIX != null) s.PROJECTION_MATRIX.set(RenderSystem.getProjectionMatrix()); if (s.INVERSE_VIEW_ROTATION_MATRIX != null) s.INVERSE_VIEW_ROTATION_MATRIX.set(RenderSystem.getInverseViewRotationMatrix()); if (s.COLOR_MODULATOR != null) s.COLOR_MODULATOR.set(RenderSystem.getShaderColor());
        if (s.FOG_START != null) s.FOG_START.set(RenderSystem.getShaderFogStart()); if (s.FOG_END != null) s.FOG_END.set(RenderSystem.getShaderFogEnd()); if (s.FOG_COLOR != null) s.FOG_COLOR.set(RenderSystem.getShaderFogColor()); if (s.FOG_SHAPE != null) s.FOG_SHAPE.set(RenderSystem.getShaderFogShape().getIndex());
        RenderSystem.setupShaderLights(s); s.apply(); GL20.glUniform4f(loc[8], r, g, b, 1); GL20.glUniform4f(loc[9], bump * power, tile, gloss, cloth ? 1 : 0);
        if (cull != 0) { RenderSystem.enableCull(); GL11.glFrontFace(cull > 0 ? GL11.GL_CCW : GL11.GL_CW); } GlStateManager._glBindVertexArray(m.vao); GL11.glDrawElements(GL11.GL_TRIANGLES, m.count, m.type, 0L); GlStateManager._glBindVertexArray(0); if (cull != 0) { GL11.glFrontFace(GL11.GL_CCW); RenderSystem.disableCull(); } BufferUploader.invalidate(); s.clear(); rt.clearRenderState();
    }
    static float power = 1;
}
