package ru.tvink.stalpda;

import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.pipeline.TextureTarget;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.blaze3d.vertex.VertexSorting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.AbstractTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraftforge.client.event.ScreenEvent;
import org.joml.Matrix4f;
import org.joml.Vector4f;

/**
 * Экран КПК на самом КПК в руках (как в Gunslinger): интерфейс рисуется не поверх игры, а в текстуру,
 * которая натянута на экран устройства. Курсор и клики пересчитываются с плоскости устройства в координаты интерфейса.
 */
public final class Pda3D {
    private Pda3D() {}

    static final ResourceLocation TEX = new ResourceLocation("stalpda", "screen");
    static final ResourceLocation MASK = new ResourceLocation("stalpda", "textures/frame_mask.png");
    /** Картинка КПК campchat: размер и непрозрачная часть (по ней ищем рамку на экране), окно экрана и кнопка питания. */
    static final int TW = 1920, TH = 1200, OX0 = 57, OY0 = 36, OX1 = 1919, OY1 = 1199;
    static final int WX0 = 188, WY0 = 185, WX1 = 1772, WY1 = 996;
    static final int PX0 = 939, PY0 = 1032, PX1 = 1037, PY1 = 1102;

    /** Где картинка КПК целиком на экране игрока (пиксели окна): x, y, ширина, высота. */
    static float[] texRect() {
        float s = (float) bw / (OX1 - OX0 + 1);
        return new float[]{bx - OX0 * s, by - OY0 * s, TW * s, TH * s};
    }

    /** Точка картинки КПК (пиксели картинки) → координаты устройства (полуширина hw, полувысота hh). */
    static float dx(float tx, float hw) { return -hw + 2 * hw * (tx - OX0) / (OX1 - OX0 + 1); }
    static float dy(float ty, float hh) { return -hh + 2 * hh * (ty - OY0) / (OY1 - OY0 + 1); }

    /** Попал ли клик (координаты интерфейса) в кнопку питания. */
    static boolean onPower(double gx, double gy) {
        if (!ready()) return false;
        double sc = Minecraft.getInstance().getWindow().getGuiScale();
        double u = (gx * sc - bx) / bw, v = (gy * sc - by) / bh;
        double tx = OX0 + u * (OX1 - OX0 + 1), ty = OY0 + v * (OY1 - OY0 + 1);
        return tx >= PX0 && tx <= PX1 && ty >= PY0 && ty <= PY1;
    }

    /** Погасший экран: чёрное поверх окна, alpha 0..1. */
    static void dark(PoseStack ps, MultiBufferSource buf, float hw, float hh, float alpha) {
        if (alpha <= 0 || !ready()) return;
        VertexConsumer vc = buf.getBuffer(RenderType.text(TEX));
        Matrix4f m = ps.last().pose(); int a = (int) (Math.min(1, alpha) * 255), full = 0xF000F0;
        float x0 = dx(WX0, hw), x1 = dx(WX1, hw), y0 = dy(WY0, hh), y1 = dy(WY1, hh), z = -0.003f;
        float uu = (float) (bx + bw * 0.5) / fbo.width, vv = 1f - (float) (by + bh * 0.5) / fbo.height;   // любой непрозрачный пиксель
        vc.vertex(m, x0, y1, z).color(0, 0, 0, a).uv(uu, vv).uv2(full).endVertex();
        vc.vertex(m, x1, y1, z).color(0, 0, 0, a).uv(uu, vv).uv2(full).endVertex();
        vc.vertex(m, x1, y0, z).color(0, 0, 0, a).uv(uu, vv).uv2(full).endVertex();
        vc.vertex(m, x0, y0, z).color(0, 0, 0, a).uv(uu, vv).uv2(full).endVertex();
        vc.vertex(m, x0, y0, z).color(0, 0, 0, a).uv(uu, vv).uv2(full).endVertex();
        vc.vertex(m, x1, y0, z).color(0, 0, 0, a).uv(uu, vv).uv2(full).endVertex();
        vc.vertex(m, x1, y1, z).color(0, 0, 0, a).uv(uu, vv).uv2(full).endVertex();
        vc.vertex(m, x0, y1, z).color(0, 0, 0, a).uv(uu, vv).uv2(full).endVertex();
    }
    static RenderTarget fbo;
    static int frames;
    /** Область интерфейса с непрозрачной рамкой КПК, в пикселях окна (y сверху вниз). */
    static int bx, by, bw, bh;
    /** Углы экрана устройства на экране игрока в пикселях: (0,0) (1,0) (0,1) по UV области. */
    static float p00x, p00y, p10x, p10y, p01x, p01y;
    static boolean haveCorners;
    static boolean cursorHidden;

    static final class Tex extends AbstractTexture {
        @Override public void load(ResourceManager rm) {}
        void set(int id) { this.id = id; }
        @Override public void releaseId() {}
    }
    static Tex tex;

    static boolean active() {
        Minecraft mc = Minecraft.getInstance();
        return mc.options.getCameraType() == net.minecraft.client.CameraType.FIRST_PERSON && PdaClient.isPda(mc.screen);
    }

    static boolean ready() { return fbo != null && frames > 2 && bw > 0; }

    // ------------------------------------------------------------ интерфейс в текстуру
    /** Обычная отрисовка интерфейса поверх мира отменяется — он уже нарисован на КПК. */
    static boolean mute, inner;

    static void render(ScreenEvent.Render.Pre e) {
        if (inner) return;
        if (!active()) { cursor(false); return; }
        e.setCanceled(true);
        // слои других модов (панель заданий и т.п.) рисуются в Render.Post и поверх мира — глушим их, они уже на КПК
        RenderSystem.colorMask(false, false, false, false); RenderSystem.depthMask(false); mute = true;
    }

    static void post(ScreenEvent.Render.Post e) {
        if (inner || !mute) return;
        e.getGuiGraphics().flush();
        RenderSystem.colorMask(true, true, true, true); RenderSystem.depthMask(true); mute = false;
    }

    /**
     * В начале кадра, до мира: рисуем интерфейс КПК в главный буфер (как обычно — так его карта и прочие слои
     * попадают куда надо), копируем в нашу текстуру и очищаем главный буфер под мир.
     */
    static void frame(float partial) {
        Minecraft mc = Minecraft.getInstance();
        if (!active()) { cursor(false); return; }
        Screen s = mc.screen;
        int w = mc.getWindow().getWidth(), h = mc.getWindow().getHeight();
        if (fbo == null) { fbo = new TextureTarget(w, h, false, Minecraft.ON_OSX); fbo.setFilterMode(9729); frames = 0; }
        else if (fbo.width != w || fbo.height != h) { fbo.resize(w, h, Minecraft.ON_OSX); frames = 0; bw = 0; }
        if (tex == null) { tex = new Tex(); mc.getTextureManager().register(TEX, tex); }
        tex.set(fbo.getColorTextureId());
        cursor(true);

        RenderTarget main = mc.getMainRenderTarget();
        main.bindWrite(true);
        RenderSystem.clearColor(0, 0, 0, 0);
        RenderSystem.clear(16640, Minecraft.ON_OSX);
        var win = mc.getWindow();
        float gw = (float) (w / win.getGuiScale()), gh = (float) (h / win.getGuiScale());
        Matrix4f oldP = new Matrix4f(RenderSystem.getProjectionMatrix());
        VertexSorting oldS = RenderSystem.getVertexSorting();
        RenderSystem.setProjectionMatrix(new Matrix4f().setOrtho(0, gw, gh, 0, 1000, 21000), VertexSorting.ORTHOGRAPHIC_Z);
        PoseStack mv = RenderSystem.getModelViewStack();
        mv.pushPose(); mv.setIdentity(); mv.translate(0, 0, -11000); RenderSystem.applyModelViewMatrix();
        com.mojang.blaze3d.platform.Lighting.setupFor3DItems();
        try {
            double[] m = map(mc.mouseHandler.xpos(), mc.mouseHandler.ypos());
            int mx = (int) m[0], my = (int) m[1];
            GuiGraphics g = new NoDim(mc, w, h);
            s.render(g, mx, my, partial);
            inner = true;                                                     // панели других модов (задания) — тоже на КПК
            try { net.minecraftforge.common.MinecraftForge.EVENT_BUS.post(new ScreenEvent.Render.Post(s, g, mx, my, partial)); }
            finally { inner = false; }
            if (bw > 0) {                                                     // рамка поверх: содержимое не вылезает за экран КПК
                double sc = win.getGuiScale(); float[] r = texRect();
                RenderSystem.enableBlend(); RenderSystem.defaultBlendFunc();
                g.flush();
                g.pose().pushPose(); g.pose().translate(0, 0, 1500);
                g.blit(MASK, (int) Math.round(r[0] / sc), (int) Math.round(r[1] / sc), (int) Math.round(r[2] / sc), (int) Math.round(r[3] / sc),
                        0f, 0f, TW, TH, TW, TH);
                g.pose().popPose();
            }
            if (PdaClient.st == PdaClient.St.OPEN && haveCorners) {          // свой курсор на экране КПК — поверх всего
                g.flush();
                RenderSystem.disableDepthTest();
                g.pose().pushPose(); g.pose().translate(0, 0, 2000);
                for (int i = 0; i < 11; i++) g.fill(mx - 1, my + i - 1, mx + Math.max(1, 9 - i) + 1, my + i + 1, 0xFF151810);   // контур
                for (int i = 0; i < 9; i++) g.fill(mx, my + i, mx + Math.max(1, 8 - i), my + i + 1, 0xFFF0F6DC);
                g.pose().popPose();
                g.flush();
                RenderSystem.enableDepthTest();
            }
            g.flush();
        } catch (Exception ex) {
            org.slf4j.LoggerFactory.getLogger("stalpda").warn("КПК: ошибка отрисовки", ex);
        } finally {
            mv.popPose(); RenderSystem.applyModelViewMatrix();
            RenderSystem.setProjectionMatrix(oldP, oldS);
        }
        // главный буфер -> текстура КПК
        com.mojang.blaze3d.platform.GlStateManager._glBindFramebuffer(36008, main.frameBufferId);
        com.mojang.blaze3d.platform.GlStateManager._glBindFramebuffer(36009, fbo.frameBufferId);
        com.mojang.blaze3d.platform.GlStateManager._glBlitFrameBuffer(0, 0, w, h, 0, 0, w, h, 16384, 9728);
        main.bindWrite(true);
        RenderSystem.clear(16640, Minecraft.ON_OSX);
        if (++frames == 3 || frames == 30 || (frames > 3 && bw == 0 && frames % 20 == 0)) bounds(w, h);
    }

    /** Без затемнения фона на весь экран: на КПК нужна только сама рамка, иначе по краям тёмная кайма. */
    static final class NoDim extends GuiGraphics {
        final int gw, gh;
        NoDim(Minecraft mc, int w, int h) {
            super(mc, mc.renderBuffers().bufferSource());
            double sc = mc.getWindow().getGuiScale(); gw = (int) Math.floor(w / sc); gh = (int) Math.floor(h / sc);
        }
        @Override
        public void fillGradient(int x1, int y1, int x2, int y2, int c1, int c2) {
            if (x1 <= 0 && y1 <= 0 && x2 >= gw - 1 && y2 >= gh - 1) return;
            super.fillGradient(x1, y1, x2, y2, c1, c2);
        }
    }

    /** Где на текстуре сама рамка КПК (непрозрачные пиксели) — затемнение фона вокруг отбрасываем. */
    static void bounds(int w, int h) {
        try (NativeImage img = new NativeImage(w, h, false)) {
            RenderSystem.bindTexture(fbo.getColorTextureId());
            img.downloadTexture(0, false);
            int x0 = w, y0 = h, x1 = -1, y1 = -1;
            for (int y = 0; y < h; y += 2) for (int x = 0; x < w; x += 2) {
                int a = (img.getPixelRGBA(x, y) >>> 24) & 255;
                if (a > 245) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
            }
            if (x1 > x0 && y1 > y0) { bx = x0; bw = x1 - x0 + 1; bh = y1 - y0 + 1; by = h - 1 - y1; }   // строки текстуры идут снизу вверх
            else { bx = 0; by = 0; bw = w; bh = h; }
        } catch (Exception ex) { bx = 0; by = 0; bw = w; bh = h; }
    }

    static void cursor(boolean hide) {
        if (hide == cursorHidden) return;
        cursorHidden = hide;
        Minecraft mc = Minecraft.getInstance();
        // GLFW_CURSOR_HIDDEN = 0x34002, GLFW_CURSOR_NORMAL = 0x34001; позиция курсора не меняется
        com.mojang.blaze3d.platform.InputConstants.grabOrReleaseMouse(mc.getWindow().getWindow(), hide ? 0x34002 : 0x34001, mc.mouseHandler.xpos(), mc.mouseHandler.ypos());
    }

    // ------------------------------------------------------------ устройство в руках
    /** Соотношение сторон экрана (высота/ширина). */
    static float aspect() { return ready() ? (float) bh / bw : 0.62f; }

    /** Рисует экран КПК на плоскости z=0 размером 2hw×2hh (координаты устройства) и запоминает, где он на экране игрока. */
    static void screen(PoseStack ps, MultiBufferSource buf, float hw, float hh, int light, boolean track) {
        if (!ready()) return;
        float u0 = (float) bx / fbo.width, u1 = (float) (bx + bw) / fbo.width;
        float v0 = 1f - (float) by / fbo.height, v1 = 1f - (float) (by + bh) / fbo.height;     // текстура перевёрнута по вертикали
        slab(ps, buf, TEX, u0, v0, u1, v1, hw, hh, light, true);
        if (!track) return;
        Matrix4f full4 = new Matrix4f(RenderSystem.getProjectionMatrix()).mul(RenderSystem.getModelViewMatrix()).mul(ps.last().pose());
        float[] a = proj(full4, -hw, -hh), b = proj(full4, hw, -hh), c = proj(full4, -hw, hh);
        if (a == null || b == null || c == null) { haveCorners = false; return; }
        p00x = a[0]; p00y = a[1]; p10x = b[0]; p10y = b[1]; p01x = c[0]; p01y = c[1]; haveCorners = true;
    }

    /**
     * Объёмный КПК из плоской картинки: лицевая сторона + слои той же картинки вглубь (по её силуэту — прозрачное
     * отбрасывается), темнее к задней крышке. Получается корпус ровно по форме рамки.
     */
    static void slab(PoseStack ps, MultiBufferSource buf, ResourceLocation rl, float u0, float v0, float u1, float v1,
                     float hw, float hh, int light, boolean glow) {
        Matrix4f m = ps.last().pose(); org.joml.Matrix3f n = ps.last().normal();
        int ov = net.minecraft.client.renderer.texture.OverlayTexture.NO_OVERLAY;
        VertexConsumer side = buf.getBuffer(RenderType.entityCutoutNoCull(rl));
        int L = 12; float depth = hw * 0.11f;
        for (int k = L; k >= 1; k--) {
            float z = depth * k / L, sh = k == L ? 0.28f : 0.62f - 0.22f * k / L;
            int c = (int) (sh * 255);
            float nz = k == L ? 1 : 0;
            side.vertex(m, -hw, -hh, z).color(c, c, c, 255).uv(u0, v0).overlayCoords(ov).uv2(light).normal(n, 0, 0, nz == 0 ? -1 : 1).endVertex();
            side.vertex(m, hw, -hh, z).color(c, c, c, 255).uv(u1, v0).overlayCoords(ov).uv2(light).normal(n, 0, 0, nz == 0 ? -1 : 1).endVertex();
            side.vertex(m, hw, hh, z).color(c, c, c, 255).uv(u1, v1).overlayCoords(ov).uv2(light).normal(n, 0, 0, nz == 0 ? -1 : 1).endVertex();
            side.vertex(m, -hw, hh, z).color(c, c, c, 255).uv(u0, v1).overlayCoords(ov).uv2(light).normal(n, 0, 0, nz == 0 ? -1 : 1).endVertex();
        }
        float z = -0.0015f;
        if (glow) {                                                           // свой КПК: экран светится сам
            VertexConsumer vc = buf.getBuffer(RenderType.text(rl));
            int full = 0xF000F0;
            vc.vertex(m, -hw, hh, z).color(255, 255, 255, 255).uv(u0, v1).uv2(full).endVertex();
            vc.vertex(m, hw, hh, z).color(255, 255, 255, 255).uv(u1, v1).uv2(full).endVertex();
            vc.vertex(m, hw, -hh, z).color(255, 255, 255, 255).uv(u1, v0).uv2(full).endVertex();
            vc.vertex(m, -hw, -hh, z).color(255, 255, 255, 255).uv(u0, v0).uv2(full).endVertex();
            vc.vertex(m, -hw, -hh, z).color(255, 255, 255, 255).uv(u0, v0).uv2(full).endVertex();
            vc.vertex(m, hw, -hh, z).color(255, 255, 255, 255).uv(u1, v0).uv2(full).endVertex();
            vc.vertex(m, hw, hh, z).color(255, 255, 255, 255).uv(u1, v1).uv2(full).endVertex();
            vc.vertex(m, -hw, hh, z).color(255, 255, 255, 255).uv(u0, v1).uv2(full).endVertex();
        } else {
            side.vertex(m, -hw, -hh, z).color(255, 255, 255, 255).uv(u0, v0).overlayCoords(ov).uv2(light).normal(n, 0, 0, -1).endVertex();
            side.vertex(m, hw, -hh, z).color(255, 255, 255, 255).uv(u1, v0).overlayCoords(ov).uv2(light).normal(n, 0, 0, -1).endVertex();
            side.vertex(m, hw, hh, z).color(255, 255, 255, 255).uv(u1, v1).overlayCoords(ov).uv2(light).normal(n, 0, 0, -1).endVertex();
            side.vertex(m, -hw, hh, z).color(255, 255, 255, 255).uv(u0, v1).overlayCoords(ov).uv2(light).normal(n, 0, 0, -1).endVertex();
        }
    }

    /** КПК без живого экрана (со стороны, первые кадры): картинка КПК из мода campchat, тоже объёмная. */
    static final ResourceLocation STATIC = new ResourceLocation("campchat", "textures/gui/background.png");
    static void still(PoseStack ps, MultiBufferSource buf, float hw, int light) {
        slab(ps, buf, STATIC, 0, 0, 1, 1, hw, hw * 0.625f, light, false);
    }

    static float[] proj(Matrix4f m, float x, float y) {
        Vector4f v = m.transform(new Vector4f(x, y, -0.002f, 1f));
        if (v.w <= 1e-4f) return null;
        var win = Minecraft.getInstance().getWindow();
        return new float[]{(v.x / v.w * 0.5f + 0.5f) * win.getWidth(), (0.5f - v.y / v.w * 0.5f) * win.getHeight()};
    }

    // ------------------------------------------------------------ курсор и клики
    /** Точка окна (пиксели) → координаты интерфейса (GUI). */
    static double[] map(double px, double py) {
        var win = Minecraft.getInstance().getWindow();
        double sc = win.getGuiScale();
        if (!haveCorners || !ready()) return new double[]{px / sc, py / sc};
        double ax = p10x - p00x, ay = p10y - p00y, bxv = p01x - p00x, byv = p01y - p00y;
        double det = ax * byv - ay * bxv;
        if (Math.abs(det) < 1e-6) return new double[]{px / sc, py / sc};
        double dx = px - p00x, dy = py - p00y;
        double u = (dx * byv - dy * bxv) / det, v = (ax * dy - ay * dx) / det;
        u = Math.max(0, Math.min(1, u)); v = Math.max(0, Math.min(1, v));
        return new double[]{(bx + u * bw) / sc, (by + v * bh) / sc};
    }

    static double[] mapGui(double gx, double gy) {
        double sc = Minecraft.getInstance().getWindow().getGuiScale();
        return map(gx * sc, gy * sc);
    }

    static boolean input() { return active() && PdaClient.st == PdaClient.St.OPEN && haveCorners; }

    static void pressed(ScreenEvent.MouseButtonPressed.Pre e) {
        if (inner || !active()) return;
        e.setCanceled(true);
        if (!input()) return;
        double[] m = mapGui(e.getMouseX(), e.getMouseY());
        if (e.getButton() == 0 && onPower(m[0], m[1])) { PdaClient.powerOff(); return; }
        inner = true;
        boolean taken;
        try { taken = net.minecraftforge.common.MinecraftForge.EVENT_BUS.post(new ScreenEvent.MouseButtonPressed.Pre(e.getScreen(), m[0], m[1], e.getButton())); }
        finally { inner = false; }
        if (!taken) e.getScreen().mouseClicked(m[0], m[1], e.getButton());
    }

    static void released(ScreenEvent.MouseButtonReleased.Pre e) {
        if (inner || !active()) return;
        e.setCanceled(true);
        if (!input()) return;
        double[] m = mapGui(e.getMouseX(), e.getMouseY());
        e.getScreen().mouseReleased(m[0], m[1], e.getButton());
    }

    static void dragged(ScreenEvent.MouseDragged.Pre e) {
        if (inner || !active()) return;
        e.setCanceled(true);
        if (!input()) return;
        double[] a = mapGui(e.getMouseX() - e.getDragX(), e.getMouseY() - e.getDragY()), b = mapGui(e.getMouseX(), e.getMouseY());
        e.getScreen().mouseDragged(b[0], b[1], e.getMouseButton(), b[0] - a[0], b[1] - a[1]);
    }

    static void scrolled(ScreenEvent.MouseScrolled.Pre e) {
        if (inner || !active()) return;
        e.setCanceled(true);
        if (!input()) return;
        double[] m = mapGui(e.getMouseX(), e.getMouseY());
        inner = true;
        boolean taken;
        try { taken = net.minecraftforge.common.MinecraftForge.EVENT_BUS.post(new ScreenEvent.MouseScrolled.Pre(e.getScreen(), m[0], m[1], e.getScrollDelta())); }
        finally { inner = false; }
        if (!taken) e.getScreen().mouseScrolled(m[0], m[1], e.getScrollDelta());
    }

    static void closed() { cursor(false); haveCorners = false; }
}
