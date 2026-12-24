package ru.tvink.stalraid.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.*;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.resources.ResourceLocation;
import ru.tvink.stalraid.StalRaid;

/** Топографическая карта: двигать мышью, колесо — приблизить. Листы: старая большая карта и отдельные карты (карьер, Зона, лагерь), 1 точка картинки = 1 блок. */
final class MapView {
    /** лист: где лежит в мире (x — свой промежуток у каждого, z от z0), какого размера и где нарисован на общей плоскости */
    record Sheet(ResourceLocation hi, ResourceLocation lo, int x0, int z0, int size, int vx) { boolean has(double x) { return x >= x0 - 512 && x < x0 + size + 512; } }
    private static ResourceLocation tex(String n) { return new ResourceLocation(StalRaid.ID, "textures/gui/" + n + ".png"); }
    static final Sheet[] SHEETS = {new Sheet(tex("map"), tex("map_s"), -1024, -1024, 2048, -1024), new Sheet(tex("map_quarry"), null, 6144, 0, 1024, 1084), new Sheet(tex("map_zona"), null, 9216, 0, 1024, 2168), new Sheet(tex("map_lager"), null, 11264, 0, 512, 3252)};
    static double vx(double v) { for (int i = 1; i < SHEETS.length; i++) if (SHEETS[i].has(v)) return v - SHEETS[i].x0 + SHEETS[i].vx; return v; }
    double cx, cz, zoom = 0; int x, y, w, h; boolean drag; private final boolean[] on = new boolean[SHEETS.length]; private boolean any; private double ax, az, bx, bz;
    boolean free;                                                          // редактор: все листы и можно уходить за край картинки
    /** показать только листы, где есть локации; a — их границы {x0, z0, x1, z1} */
    void show(java.util.List<int[]> a) { any = false; for (int i = 0; i < on.length; i++) { on[i] = false; for (int[] r : a) if (r.length == 4 && r[2] > r[0] && (i == 0 ? vx(r[0]) == r[0] : SHEETS[i].has(r[0]))) on[i] = true; any |= on[i]; } }
    private boolean on(int i) { return free || !any || on[i]; }
    private void bounds() { ax = az = 1e9; bx = bz = -1e9; for (int i = 0; i < SHEETS.length; i++) if (on(i)) { Sheet s = SHEETS[i]; ax = Math.min(ax, s.vx); az = Math.min(az, s.z0); bx = Math.max(bx, s.vx + s.size); bz = Math.max(bz, s.z0 + s.size); } }
    double min() { bounds(); return free ? .05 : Math.min(w / (bx - ax + 40), h / (bz - az + 40)); }
    /** всё, что показано, целиком */
    void whole() { zoom = min(); bounds(); cx = (ax + bx) / 2; cz = (az + bz) / 2; clamp(); }
    void area(int x, int y, int w, int h) { this.x = x; this.y = y; this.w = w; this.h = h; double m = Math.min(w / 3140.0, h / 2048.0); if (!free) m = min(); if (zoom < m) zoom = m; clamp(); }
    void clamp() { if (free) { cx = Math.max(-30000, Math.min(30000, cx)); cz = Math.max(-30000, Math.min(30000, cz)); return; } bounds(); cx = lim(cx, ax, bx, w / 2.0 / zoom); cz = lim(cz, az, bz, h / 2.0 / zoom); }
    private static double lim(double c, double a, double b, double half) { return b - a <= half * 2 ? (a + b) / 2 : Math.max(a + half, Math.min(b - half, c)); }
    int sx(double v) { return (int) Math.round(x + w / 2.0 + (vx(v) - cx) * zoom); } int sy(double v) { return (int) Math.round(y + h / 2.0 + (v - cz) * zoom); }
    private double raw(double v) { return (v - x - w / 2.0) / zoom + cx; } double wz(double v) { return (v - y - h / 2.0) / zoom + cz; }
    double wx(double v) { double a = raw(v); for (int i = 1; i < SHEETS.length; i++) if (a >= SHEETS[i].vx && a < SHEETS[i].vx + SHEETS[i].size) return a - SHEETS[i].vx + SHEETS[i].x0; return a; }
    boolean in(double a, double b) { return a >= x && b >= y && a < x + w && b < y + h; }
    void fit(int x0, int z0, int x1, int z1, double k) { cx = (vx(x0) + vx(x1)) / 2.0; cz = (z0 + z1) / 2.0; zoom = Math.min(w / (double) Math.max(20, x1 - x0), h / (double) Math.max(20, z1 - z0)) * k; clamp(); }
    private static final java.util.Set<ResourceLocation> TUNED = new java.util.HashSet<>();
    void begin(GuiGraphics g) {
        g.fill(x, y, x + w, y + h, 0xFF0D1011); g.enableScissor(x, y, x + w, y + h); double px = zoom * Minecraft.getInstance().getWindow().getGuiScale();
        for (int i = 0; i < SHEETS.length; i++) if (on(i)) { Sheet s = SHEETS[i]; boolean lo = px < .75 && s.lo != null; ResourceLocation t = lo ? s.lo : s.hi; var tx = Minecraft.getInstance().getTextureManager().getTexture(t); if (lo) { if (TUNED.add(t)) tx.setFilter(true, false); } else tx.setFilter(px < 1.5, false); sheet(g, t, s.vx, s.z0, s.size); }
    }
    private void sheet(GuiGraphics g, ResourceLocation t, int X, int Z, int size) {
        RenderSystem.setShaderTexture(0, t); RenderSystem.setShader(GameRenderer::getPositionTexShader); RenderSystem.enableBlend(); var m = g.pose().last().pose(); BufferBuilder b = Tesselator.getInstance().getBuilder(); float a0 = (float) (x + w / 2.0 + (X - cx) * zoom), b0 = (float) (y + h / 2.0 + (Z - cz) * zoom), s = (float) (size * zoom);
        b.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_TEX); b.vertex(m, a0, b0 + s, 0).uv(0, 1).endVertex(); b.vertex(m, a0 + s, b0 + s, 0).uv(1, 1).endVertex(); b.vertex(m, a0 + s, b0, 0).uv(1, 0).endVertex(); b.vertex(m, a0, b0, 0).uv(0, 0).endVertex(); BufferUploader.drawWithShader(b.end());
    }
    void end(GuiGraphics g) { g.disableScissor(); Gui.frame(g, x, y, w, h, Gui.LINE); }
    void rect(GuiGraphics g, int x0, int z0, int x1, int z1, int fill, int line) { int a = sx(x0), b = sy(z0), c = sx(x1 + 1), d = sy(z1 + 1); if (fill != 0) g.fill(a, b, c, d, fill); Gui.frame(g, a, b, Math.max(2, c - a), Math.max(2, d - b), line); }
    void scroll(double mx, double my, double d) { double a = raw(mx), b = wz(my), min = min(); zoom = Math.max(min, Math.min(8, zoom * Math.pow(1.25, d))); cx = a - (mx - x - w / 2.0) / zoom; cz = b - (my - y - h / 2.0) / zoom; clamp(); }
    void move(double dx, double dy) { cx -= dx / zoom; cz -= dy / zoom; clamp(); }
    /** значок: круг из полосок */
    static void dot(GuiGraphics g, int x, int y, int r, int c) { for (int i = -r; i <= r; i++) { int k = (int) Math.round(Math.sqrt(r * r + .4 * r - i * i)); g.fill(x - k, y + i, x + k + 1, y + i + 1, c); } }
    static void arrow(GuiGraphics g, int x, int y, float yaw, int c) {
        var p = g.pose(); p.pushPose(); p.translate(x + .5f, y + .5f, 0); p.mulPose(com.mojang.math.Axis.ZP.rotationDegrees(yaw + 180)); p.scale(.5f, .5f, 1);
        for (int k = 0; k < 2; k++) for (int i = -10; i <= 8; i++) { int r = (i + 10) * 7 / 18, q = i > 3 ? (i - 3) * r / 7 : -1, e = k == 0 ? 2 : 0; int col = k == 0 ? 0xFF0B0D0E : c; if (q < 0 || k == 0) g.fill(-r - e, i - e, r + 1 + e, i + 1 + e, col); else { g.fill(-r, i, -q, i + 1, col); g.fill(q, i, r + 1, i + 1, col); } } p.popPose();
    }
}
