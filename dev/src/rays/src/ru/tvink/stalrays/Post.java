package ru.tvink.stalrays;

import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferUploader;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.DimensionSpecialEffects;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import org.joml.*;
import org.lwjgl.opengl.*;
import org.lwjgl.system.MemoryStack;
import org.lwjgl.system.MemoryUtil;

import java.lang.Math;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

/**
 * Полноэкранные проходы после мира, до рук и надписей: глубина → лучи в половинном размере → сглаживание → свечение → сборка кадра.
 * Читает готовый кадр и глубину, поэтому не зависит от того, чем нарисован мир.
 */
final class Post {
    private Post() {}
    private static final class Prog { int id; final Map<String, Integer> u = new HashMap<>(); int at(String n) { return u.computeIfAbsent(n, k -> GL20.glGetUniformLocation(id, k)); } }
    private static final class Buf { int fbo, tex, w, h; }
    private static Prog depth, march, blur, bright, soft, fin; private static boolean broken; private static int vao, w, h;
    private static Buf color, lin, a, b, g1, g2; private static final int[] vol = new int[2]; private static final Volume.Done[] at = new Volume.Done[2]; private static int cur; private static long flip; private static int vn, vh;
    private static java.lang.invoke.MethodHandle packs; private static boolean looked; private static float fade; private static long seen;

    private static boolean shaderpack() {
        if (!looked) { looked = true; try { Class<?> c = Class.forName("net.irisshaders.iris.api.v0.IrisApi"); var l = java.lang.invoke.MethodHandles.publicLookup(); packs = l.unreflect(c.getMethod("isShaderPackInUse")).bindTo(c.getMethod("getInstance").invoke(null)); } catch (Throwable t) { packs = null; } }
        if (packs == null) return false; try { return (boolean) packs.invoke(); } catch (Throwable t) { return false; }
    }

    /** поворот взгляда: на последнем этапе игра отдаёт вместо него проекцию, поэтому запоминаем раньше */
    private static final Matrix4f VIEW = new Matrix4f(); static void view(RenderLevelStageEvent e) { VIEW.set(e.getPoseStack().last().pose()); }
    static void draw(RenderLevelStageEvent e) {
        Minecraft mc = Minecraft.getInstance(); ClientLevel lv = mc.level; if (broken || StalRays.quality <= 0 || lv == null || mc.player == null || Minecraft.useShaderTransparency() || shaderpack()) return;
        if (!lv.dimensionType().hasSkyLight() || lv.effects().skyType() != DimensionSpecialEffects.SkyType.NORMAL) return;
        try { frame(e, mc, lv); } catch (Throwable t) { broken = true; StalRays.LOG.error("лучи выключены до перезапуска", t); } finally { restore(mc); }
    }

    private static void frame(RenderLevelStageEvent e, Minecraft mc, ClientLevel lv) throws Exception {
        float pt = e.getPartialTick(); RenderTarget main = mc.getMainRenderTarget(); Vec3 cam = e.getCamera().getPosition(); if (vao == 0) build();
        // солнце или луна
        double ang = lv.getTimeOfDay(pt) * Math.PI * 2; Vector3f sun = new Vector3f((float) -Math.sin(ang), (float) Math.cos(ang), 0); boolean moon = sun.y < -.02f; if (moon) sun.negate(); float el = sun.y; Vector3f dir = new Vector3f(sun.x, Math.max(sun.y, .09f), .13f).normalize();   // чуть наискось: тени не идут ровно по клеткам
        float rain = lv.getRainLevel(pt), pow = Mth.clamp((el - .01f) / .12f, 0, 1) * (1 - rain * .85f); float warm = 1 - Mth.clamp((el - .05f) / .55f, 0, 1); Vector3f col = moon ? new Vector3f(.42f, .55f, .85f).mul(.20f * lv.getMoonBrightness() + .06f) : new Vector3f(1f, .93f - .30f * warm, .80f - .52f * warm);
        Volume.ask(lv, cam, dir); Volume.Done d = at[1 - cur] == null || System.currentTimeMillis() - flip > 420 ? Volume.take() : null; if (d != null) upload(d); if (at[cur] == null) { fade = 0; seen = 0; return; } long ms = System.currentTimeMillis(); if (seen == 0) seen = ms; fade = Math.min(1, (ms - seen) / 700f);
        if (w != main.width || h != main.height) size(main.width, main.height);
        Matrix4f inv = new Matrix4f(e.getProjectionMatrix()).mul(VIEW).invert(), fw = new Matrix4f(e.getProjectionMatrix()).mul(VIEW);
        RenderSystem.disableBlend(); RenderSystem.disableDepthTest(); RenderSystem.depthMask(false); RenderSystem.disableCull(); RenderSystem.colorMask(true, true, true, true); GL11.glDisable(GL11.GL_SCISSOR_TEST); GlStateManager._glBindVertexArray(vao);
        // кадр — в свою картинку
        GlStateManager._glBindFramebuffer(GL30.GL_READ_FRAMEBUFFER, main.frameBufferId); GlStateManager._glBindFramebuffer(GL30.GL_DRAW_FRAMEBUFFER, color.fbo); GL30.glBlitFramebuffer(0, 0, w, h, 0, 0, w, h, GL11.GL_COLOR_BUFFER_BIT, GL11.GL_NEAREST);
        use(depth, lin); tex(0, main.getDepthTextureId(), depth, "Depth"); GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL14.GL_TEXTURE_COMPARE_MODE, GL11.GL_NONE); m4(depth, "Inv", inv); tri();
        long now = System.currentTimeMillis(); float mix = at[1 - cur] == null ? 1 : Mth.clamp((now - flip) / 400f, 0, 1);
        use(march, a); tex(0, lin.tex, march, "Dist"); volumes(march, cam, mix); m4(march, "Inv", inv); f3(march, "Sun", dir); f3(march, "Col", col); int st = StalRays.quality >= 3 ? 44 : StalRays.quality == 2 ? 30 : 18; GL20.glUniform1i(march.at("Steps"), st); GL20.glUniform3f(march.at("Par"), StalRays.rays * pow * fade, rain, moon ? 1 : 0); GL20.glUniform1f(march.at("Time"), (now % 600000) / 1000f); GL20.glUniform3f(march.at("Cam"), (float) (cam.x % 512), (float) (cam.y % 512), (float) (cam.z % 512)); tri();
        for (int i = 0; i < 2; i++) { use(blur, i == 0 ? b : a); tex(0, i == 0 ? a.tex : b.tex, blur, "Src"); tex(1, lin.tex, blur, "Dist"); GL20.glUniform2f(blur.at("Dir"), i == 0 ? 1f / a.w : 0, i == 0 ? 0 : 1f / a.h); tri(); }
        if (StalRays.glow > 0) { use(bright, g1); tex(0, color.tex, bright, "Src"); tri(); for (int i = 0; i < 4; i++) { Buf s = i % 2 == 0 ? g1 : g2; use(soft, i % 2 == 0 ? g2 : g1); tex(0, s.tex, soft, "Src"); float r = i < 2 ? 1 : 2.6f; GL20.glUniform2f(soft.at("Dir"), i % 2 == 0 ? r / s.w : 0, i % 2 == 0 ? 0 : r / s.h); tri(); } }
        // сборка
        GlStateManager._glBindFramebuffer(GL30.GL_FRAMEBUFFER, main.frameBufferId); GlStateManager._viewport(0, 0, w, h); GlStateManager._glUseProgram(fin.id); tex(0, color.tex, fin, "Src"); tex(1, lin.tex, fin, "Dist"); tex(2, a.tex, fin, "Rays"); tex(3, g1.tex, fin, "Glow"); volumes(fin, cam, mix); m4(fin, "Inv", inv); m4(fin, "Fwd", fw); f3(fin, "Sun", dir); f3(fin, "Col", col);
        GL20.glUniform4f(fin.at("Par"), StalRays.shadows * pow * fade * (moon ? .35f : 1), StalRays.glow, StalRays.grade * fade, moon ? 1 : 0); GL20.glUniform1i(fin.at("View"), StalRays.view); GL20.glUniform1f(fin.at("Gam"), Mth.clamp(mc.options.gamma().get().floatValue(), 0, 1)); GL20.glUniform2f(fin.at("Px"), 1f / w, 1f / h); tri();
    }
    private static void restore(Minecraft mc) {
        for (int i = 6; i >= 0; i--) { GlStateManager._activeTexture(GL13.GL_TEXTURE0 + i); if (i >= 5) GL11.glBindTexture(GL12.GL_TEXTURE_3D, 0); else GlStateManager._bindTexture(0); }
        GlStateManager._glUseProgram(0); GlStateManager._glBindVertexArray(0); BufferUploader.invalidate(); mc.getMainRenderTarget().bindWrite(true); RenderSystem.enableDepthTest(); RenderSystem.depthMask(true); RenderSystem.enableCull(); RenderSystem.defaultBlendFunc();
    }

    // ------------------------------------------------------------ мелочи
    private static void tri() { GL11.glDrawArrays(GL11.GL_TRIANGLES, 0, 3); }
    private static void use(Prog p, Buf t) { GlStateManager._glBindFramebuffer(GL30.GL_FRAMEBUFFER, t.fbo); GlStateManager._viewport(0, 0, t.w, t.h); GlStateManager._glUseProgram(p.id); }
    private static void tex(int unit, int id, Prog p, String n) { GlStateManager._activeTexture(GL13.GL_TEXTURE0 + unit); GlStateManager._bindTexture(id); GL20.glUniform1i(p.at(n), unit); }
    private static void m4(Prog p, String n, Matrix4f m) { try (MemoryStack s = MemoryStack.stackPush()) { GL20.glUniformMatrix4fv(p.at(n), false, m.get(s.mallocFloat(16))); } }
    private static void f3(Prog p, String n, Vector3f v) { GL20.glUniform3f(p.at(n), v.x, v.y, v.z); }
    private static void volumes(Prog p, Vec3 cam, float mix) {
        for (int i = 0; i < 2; i++) { int k = i == 0 ? cur : at[1 - cur] == null ? cur : 1 - cur; GlStateManager._activeTexture(GL13.GL_TEXTURE5 + i); GL11.glBindTexture(GL12.GL_TEXTURE_3D, vol[k]); GL20.glUniform1i(p.at("Vol" + i), 5 + i); Volume.Done d = at[k]; GL20.glUniform3f(p.at("Org" + i), (float) (cam.x - d.x()), (float) (cam.y - d.y()), (float) (cam.z - d.z())); } GL20.glUniform3f(p.at("Size"), vn, vh, vn); GL20.glUniform1f(p.at("Mix"), mix);
    }
    private static void upload(Volume.Done d) {
        int k = at[cur] == null ? cur : 1 - cur; if (vn != d.nx() || vh != d.ny() || vol[k] == 0) { if (vn != d.nx() || vh != d.ny()) { for (int i = 0; i < 2; i++) { if (vol[i] != 0) GL11.glDeleteTextures(vol[i]); vol[i] = 0; at[i] = null; } vn = d.nx(); vh = d.ny(); k = cur; } }
        GlStateManager._activeTexture(GL13.GL_TEXTURE5); GlStateManager._glBindBuffer(GL21.GL_PIXEL_UNPACK_BUFFER, 0); GL11.glPixelStorei(GL11.GL_UNPACK_ALIGNMENT, 1); GL11.glPixelStorei(GL11.GL_UNPACK_ROW_LENGTH, 0); GL11.glPixelStorei(GL11.GL_UNPACK_SKIP_ROWS, 0); GL11.glPixelStorei(GL11.GL_UNPACK_SKIP_PIXELS, 0); GL11.glPixelStorei(GL12.GL_UNPACK_IMAGE_HEIGHT, 0); GL11.glPixelStorei(GL12.GL_UNPACK_SKIP_IMAGES, 0);
        // порядок точек: x, z, y — поэтому в шейдере координаты xzy
        if (vol[k] == 0) { vol[k] = GL11.glGenTextures(); GL11.glBindTexture(GL12.GL_TEXTURE_3D, vol[k]); for (int q : new int[]{GL11.GL_TEXTURE_MIN_FILTER, GL11.GL_TEXTURE_MAG_FILTER}) GL11.glTexParameteri(GL12.GL_TEXTURE_3D, q, GL11.GL_LINEAR); for (int q : new int[]{GL11.GL_TEXTURE_WRAP_S, GL11.GL_TEXTURE_WRAP_T, GL12.GL_TEXTURE_WRAP_R}) GL11.glTexParameteri(GL12.GL_TEXTURE_3D, q, GL12.GL_CLAMP_TO_EDGE); GL12.glTexImage3D(GL12.GL_TEXTURE_3D, 0, GL30.GL_RG8, d.nx(), d.nz(), d.ny(), 0, GL30.GL_RG, GL11.GL_UNSIGNED_BYTE, d.data()); }
        else { GL11.glBindTexture(GL12.GL_TEXTURE_3D, vol[k]); GL12.glTexSubImage3D(GL12.GL_TEXTURE_3D, 0, 0, 0, 0, d.nx(), d.nz(), d.ny(), GL30.GL_RG, GL11.GL_UNSIGNED_BYTE, d.data()); }
        GL11.glPixelStorei(GL11.GL_UNPACK_ALIGNMENT, 4); MemoryUtil.memFree(d.data()); at[k] = new Volume.Done(d.x(), d.y(), d.z(), d.nx(), d.ny(), d.nz(), null); cur = k; flip = System.currentTimeMillis();
    }
    private static Buf buf(int w, int h, int fmt, boolean linear) {
        Buf t = new Buf(); t.w = Math.max(1, w); t.h = Math.max(1, h); t.tex = GlStateManager._genTexture(); GlStateManager._activeTexture(GL13.GL_TEXTURE0); GlStateManager._bindTexture(t.tex); GL11.glTexImage2D(GL11.GL_TEXTURE_2D, 0, fmt, t.w, t.h, 0, fmt == GL30.GL_R32F ? GL11.GL_RED : GL11.GL_RGBA, GL11.GL_FLOAT, (java.nio.ByteBuffer) null);
        int f = linear ? GL11.GL_LINEAR : GL11.GL_NEAREST; GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MIN_FILTER, f); GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MAG_FILTER, f); GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_WRAP_S, GL12.GL_CLAMP_TO_EDGE); GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_WRAP_T, GL12.GL_CLAMP_TO_EDGE);
        t.fbo = GlStateManager.glGenFramebuffers(); GlStateManager._glBindFramebuffer(GL30.GL_FRAMEBUFFER, t.fbo); GL30.glFramebufferTexture2D(GL30.GL_FRAMEBUFFER, GL30.GL_COLOR_ATTACHMENT0, GL11.GL_TEXTURE_2D, t.tex, 0); int s = GL30.glCheckFramebufferStatus(GL30.GL_FRAMEBUFFER); if (s != GL30.GL_FRAMEBUFFER_COMPLETE) throw new IllegalStateException("буфер " + s); return t;
    }
    private static void drop(Buf t) { if (t != null) { GlStateManager._deleteTexture(t.tex); GlStateManager._glDeleteFramebuffers(t.fbo); } }
    private static void size(int nw, int nh) { for (Buf t : new Buf[]{color, lin, a, b, g1, g2}) drop(t); w = nw; h = nh; color = buf(w, h, GL11.GL_RGBA8, true); lin = buf(w, h, GL30.GL_R32F, false); int k = StalRays.quality >= 2 ? 2 : 3; a = buf(w / k, h / k, GL30.GL_RGBA16F, true); b = buf(w / k, h / k, GL30.GL_RGBA16F, true); g1 = buf(w / 4, h / 4, GL30.GL_RGBA16F, true); g2 = buf(w / 4, h / 4, GL30.GL_RGBA16F, true); }
    static void free() { w = h = 0; }
    /** перечитать шейдеры (папка stalrays-dev в игре перекрывает вложенные) */
    static void reload() { broken = false; vao = 0; }

    private static void build() throws Exception { vao = GlStateManager._glGenVertexArrays(); depth = prog("depth"); march = prog("march"); blur = prog("blur"); bright = prog("bright"); soft = prog("soft"); fin = prog("final"); }
    private static String src(String n) throws Exception { var dev = net.minecraftforge.fml.loading.FMLPaths.GAMEDIR.get().resolve("stalrays-dev").resolve(n); if (java.nio.file.Files.exists(dev)) return java.nio.file.Files.readString(dev); try (var in = Post.class.getResourceAsStream("/assets/stalrays/glsl/" + n)) { return new String(in.readAllBytes(), StandardCharsets.UTF_8); } }
    private static Prog prog(String n) throws Exception {
        Prog p = new Prog(); int v = shader(GL20.GL_VERTEX_SHADER, src("full.vsh"), n), f = shader(GL20.GL_FRAGMENT_SHADER, src(n + ".fsh").replace("#include volume", src("volume.glsl")), n); p.id = GL20.glCreateProgram(); GL20.glAttachShader(p.id, v); GL20.glAttachShader(p.id, f); GL20.glLinkProgram(p.id); if (GL20.glGetProgrami(p.id, GL20.GL_LINK_STATUS) == 0) throw new IllegalStateException(n + ": " + GL20.glGetProgramInfoLog(p.id)); GL20.glDeleteShader(v); GL20.glDeleteShader(f); return p;
    }
    private static int shader(int t, String s, String n) { int id = GL20.glCreateShader(t); GL20.glShaderSource(id, s); GL20.glCompileShader(id); if (GL20.glGetShaderi(id, GL20.GL_COMPILE_STATUS) == 0) throw new IllegalStateException(n + ": " + GL20.glGetShaderInfoLog(id)); return id; }
}
