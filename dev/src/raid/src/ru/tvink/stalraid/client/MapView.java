package ru.tvink.stalraid.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.*;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.resources.ResourceLocation;
import ru.tvink.stalraid.StalRaid;

/** Топографическая карта: двигать мышью, колесо — приблизить. 1 точка картинки = 1 блок, −1024…1023. */
final class MapView {
    static final ResourceLocation HI = new ResourceLocation(StalRaid.ID, "textures/gui/map.png"), LO = new ResourceLocation(StalRaid.ID, "textures/gui/map_s.png"), QU = new ResourceLocation(StalRaid.ID, "textures/gui/map_quarry.png");
    /** карьер лежит далеко (X 6144…7167), на карте он — отдельный лист справа: 1084…2107 */
    static final int SH = 5060; static double vx(double v) { return v > 5000 && v < 8000 ? v - SH : v; }
    double cx, cz, zoom = 0; int x, y, w, h; boolean drag; private boolean tuned;
    void area(int x, int y, int w, int h) { this.x = x; this.y = y; this.w = w; this.h = h; double min = Math.min(w / 3140.0, h / 2048.0); if (zoom < min) zoom = min; clamp(); }
    void clamp() { double a = Math.max(0, 1024 - w / 2.0 / zoom), b = Math.max(0, 1024 - h / 2.0 / zoom), a2 = Math.max(a, 2108 - w / 2.0 / zoom); if (free) { a = a2 = b = 30000; } cx = Math.max(-a, Math.min(a2, cx)); cz = Math.max(-b, Math.min(b, cz)); }
    boolean free;                                                          // редактор может уходить за край картинки
    int sx(double v) { return (int) Math.round(x + w / 2.0 + (vx(v) - cx) * zoom); } int sy(double v) { return (int) Math.round(y + h / 2.0 + (v - cz) * zoom); }
    private double raw(double v) { return (v - x - w / 2.0) / zoom + cx; } double wx(double v) { double a = raw(v); return a >= 1084 && a < 2108 ? a + SH : a; } double wz(double v) { return (v - y - h / 2.0) / zoom + cz; }
    boolean in(double a, double b) { return a >= x && b >= y && a < x + w && b < y + h; }
    void fit(int x0, int z0, int x1, int z1, double k) { cx = (vx(x0) + vx(x1)) / 2.0; cz = (z0 + z1) / 2.0; zoom = Math.min(w / (double) Math.max(20, x1 - x0), h / (double) Math.max(20, z1 - z0)) * k; clamp(); }
    void begin(GuiGraphics g) {
        g.fill(x, y, x + w, y + h, 0xFF0D1011); g.enableScissor(x, y, x + w, y + h); double px = zoom * Minecraft.getInstance().getWindow().getGuiScale(); ResourceLocation t = px < .75 ? LO : HI;
        if (!tuned) { tuned = true; Minecraft.getInstance().getTextureManager().getTexture(LO).setFilter(true, false); } Minecraft.getInstance().getTextureManager().getTexture(HI).setFilter(px < 1.5, false);
        sheet(g, t, -1024, -1024, 2048); Minecraft.getInstance().getTextureManager().getTexture(QU).setFilter(px < 1.5, false); sheet(g, QU, 1084, 0, 1024);
    }
    private void sheet(GuiGraphics g, ResourceLocation t, int X, int Z, int size) {
        RenderSystem.setShaderTexture(0, t); RenderSystem.setShader(GameRenderer::getPositionTexShader); RenderSystem.enableBlend(); var m = g.pose().last().pose(); BufferBuilder b = Tesselator.getInstance().getBuilder(); float a0 = (float) (x + w / 2.0 + (X - cx) * zoom), b0 = (float) (y + h / 2.0 + (Z - cz) * zoom), s = (float) (size * zoom);
        b.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_TEX); b.vertex(m, a0, b0 + s, 0).uv(0, 1).endVertex(); b.vertex(m, a0 + s, b0 + s, 0).uv(1, 1).endVertex(); b.vertex(m, a0 + s, b0, 0).uv(1, 0).endVertex(); b.vertex(m, a0, b0, 0).uv(0, 0).endVertex(); BufferUploader.drawWithShader(b.end());
    }
    void end(GuiGraphics g) { g.disableScissor(); Gui.frame(g, x, y, w, h, Gui.LINE); }
    void rect(GuiGraphics g, int x0, int z0, int x1, int z1, int fill, int line) { int a = sx(x0), b = sy(z0), c = sx(x1 + 1), d = sy(z1 + 1); if (fill != 0) g.fill(a, b, c, d, fill); Gui.frame(g, a, b, Math.max(2, c - a), Math.max(2, d - b), line); }
    void scroll(double mx, double my, double d) { double a = raw(mx), b = wz(my), min = free ? .05 : Math.min(w / 3140.0, h / 2048.0); zoom = Math.max(min, Math.min(8, zoom * Math.pow(1.25, d))); cx = a - (mx - x - w / 2.0) / zoom; cz = b - (my - y - h / 2.0) / zoom; clamp(); }
    void move(double dx, double dy) { cx -= dx / zoom; cz -= dy / zoom; clamp(); }
    /** значок: круг из полосок */
    static void dot(GuiGraphics g, int x, int y, int r, int c) { for (int i = -r; i <= r; i++) { int k = (int) Math.round(Math.sqrt(r * r + .4 * r - i * i)); g.fill(x - k, y + i, x + k + 1, y + i + 1, c); } }
    static void arrow(GuiGraphics g, int x, int y, float yaw, int c) {
        var p = g.pose(); p.pushPose(); p.translate(x + .5f, y + .5f, 0); p.mulPose(com.mojang.math.Axis.ZP.rotationDegrees(yaw + 180)); p.scale(.5f, .5f, 1);
        for (int k = 0; k < 2; k++) for (int i = -10; i <= 8; i++) { int r = (i + 10) * 7 / 18, q = i > 3 ? (i - 3) * r / 7 : -1, e = k == 0 ? 2 : 0; int col = k == 0 ? 0xFF0B0D0E : c; if (q < 0 || k == 0) g.fill(-r - e, i - e, r + 1 + e, i + 1 + e, col); else { g.fill(-r, i, -q, i + 1, col); g.fill(q, i, r + 1, i + 1, col); } } p.popPose();
    }
}
