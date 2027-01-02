package ru.stalker.stalinv;

import com.mojang.blaze3d.systems.RenderSystem;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.*;
import net.minecraft.network.chat.*;
import net.minecraft.resources.ResourceLocation;

/** Рисование окон: рамки из картинок (ui.py), значки, подписи. Единица окна — 4 точки картинки. */
public final class Ui {
    private Ui() {}
    static final int TXT = 0xFFE4E3DA, DIM = 0xFF8D9593, FAINT = 0xFF5D6668, ACCENT = 0xFFD6A654, GOOD = 0xFF8DBB6B, BAD = 0xFFDB6152, MONEY = 0xFFE9C86A;
    static final Style BODY = font("ui"), SMALL = font("small"), BOLD = font("bold"), TITLE = font("title"), HEAD = font("head");
    private static Style font(String n) { return Style.EMPTY.withFont(new ResourceLocation("stalinv", n)); }
    private static final Map<String, ResourceLocation> T = new HashMap<>(); private static int reload = -1;
    static ResourceLocation tex(String n) { return T.computeIfAbsent(n, k -> { ResourceLocation r = new ResourceLocation("stalinv", "textures/ui/" + k + ".png"); Minecraft.getInstance().getTextureManager().getTexture(r).setFilter(true, false); return r; }); }
    /** после смены наборов картинок сглаживание ставится заново */
    static void fresh() { T.clear(); }

    private static Font nice, bold; private static java.lang.reflect.Method sets;
    /** шрифт игры, подменённый нашим: числа на вещах и подсказки рисуют чужие методы */
    static Font nice(boolean b) {
        Font f = Minecraft.getInstance().font; if (nice == null) { nice = over(f, "ui"); bold = over(f, "bold"); } return b ? bold : nice;
    }
    private static Font over(Font f, String n) {
        try { if (sets == null) sets = net.minecraftforge.fml.util.ObfuscationReflectionHelper.findMethod(Font.class, "m_92863_", ResourceLocation.class); ResourceLocation our = new ResourceLocation("stalinv", n); return new Font(id -> { try { return (net.minecraft.client.gui.font.FontSet) sets.invoke(f, id.equals(Style.DEFAULT_FONT) ? our : id); } catch (ReflectiveOperationException e) { throw new IllegalStateException(e); } }, false); } catch (RuntimeException e) { com.mojang.logging.LogUtils.getLogger().warn("[stalinv] шрифт", e); return f; }
    }
    static void color(GuiGraphics g, int c) { g.setColor((c >> 16 & 255) / 255f, (c >> 8 & 255) / 255f, (c & 255) / 255f, (c >>> 24) / 255f); }
    /** рамка из девяти кусков: tw, th — размер картинки в единицах, c — угол */
    static void nine(GuiGraphics g, String n, int x, int y, int w, int h, int tw, int th, int c, int col) {
        ResourceLocation t = tex(n); c = Math.min(c, Math.min(w, h) / 2); int[] X = {x, x + c, x + w - c, x + w}, Y = {y, y + c, y + h - c, y + h}, U = {0, c, tw - c, tw}, V = {0, c, th - c, th}; RenderSystem.enableBlend(); color(g, col);
        for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) if (X[i + 1] > X[i] && Y[j + 1] > Y[j]) g.blit(t, X[i], Y[j], X[i + 1] - X[i], Y[j + 1] - Y[j], U[i] * 4, V[j] * 4, (U[i + 1] - U[i]) * 4, (V[j + 1] - V[j]) * 4, tw * 4, th * 4); g.setColor(1, 1, 1, 1);
    }
    static void panel(GuiGraphics g, int x, int y, int w, int h) { nine(g, "panel", x, y, w, h, 48, 48, 14, -1); }
    static void slot(GuiGraphics g, int x, int y, int w, int h) { nine(g, "slot", x, y, w, h, 28, 28, 6, -1); }
    static void glow(GuiGraphics g, int x, int y, int w, int h, int col) { nine(g, "glow", x, y, w, h, 28, 28, 11, col); }
    static void hover(GuiGraphics g, int x, int y, int w, int h, int col) { nine(g, "hover", x, y, w, h, 24, 24, 10, col); }
    static void tile(GuiGraphics g, int x, int y, int w, int h, int col) { nine(g, "tile", x, y, w, h, 24, 24, 8, col); }
    static void image(GuiGraphics g, String n, int x, int y, int w, int h, int tw, int th, int col) { RenderSystem.enableBlend(); color(g, col); g.blit(tex(n), x, y, w, h, 0, 0, tw, th, tw, th); g.setColor(1, 1, 1, 1); }
    static void icon(GuiGraphics g, String n, int x, int y, int s, int col) { image(g, "i_" + n, x, y, s, s, 64, 64, col); }
    static void hatch(GuiGraphics g, int x, int y, int w, int h, int col) { ResourceLocation t = tex("hatch"); RenderSystem.enableBlend(); color(g, col); for (int a = 0; a < w; a += 16) for (int b = 0; b < h; b += 16) { int p = Math.min(16, w - a), q = Math.min(16, h - b); g.blit(t, x + a, y + b, p, q, 0, 0, p * 4, q * 4, 64, 64); } g.setColor(1, 1, 1, 1); }

    static MutableComponent t(String s, Style f) { return Component.literal(s).setStyle(f); }
    static int width(String s, Style f) { return Minecraft.getInstance().font.width(t(s, f)); }
    static int text(GuiGraphics g, String s, Style f, int x, int y, int c) { return g.drawString(Minecraft.getInstance().font, t(s, f), x, y, c, false); }
    static void right(GuiGraphics g, String s, Style f, int x, int y, int c) { text(g, s, f, x - width(s, f), y, c); }
    static void center(GuiGraphics g, String s, Style f, int x, int y, int c) { text(g, s, f, x - width(s, f) / 2, y, c); }
    static String fit(String s, Style f, int w) { if (width(s, f) <= w) return s; while (s.length() > 1 && width(s + "…", f) > w) s = s.substring(0, s.length() - 1); return s.stripTrailing() + "…"; }
    /** заголовок участка: значок, название, линия и число справа */
    static void head(GuiGraphics g, String ico, String s, int x, int y, int w, String r, int rc) {
        icon(g, ico, x, y, 9, ACCENT); text(g, s, HEAD, x + 13, y + 2, TXT); int a = x + 17 + width(s, HEAD), b = x + w; if (r != null) { right(g, r, SMALL, b, y + 2, rc); b -= width(r, SMALL) + 4; } if (b > a) { g.fillGradient(a, y + 5, a + (b - a) / 2, y + 6, 0x40FFFFFF, 0x40FFFFFF); g.fill(a + (b - a) / 2, y + 5, b, y + 6, 0x1CFFFFFF); }
    }
    static boolean in(double mx, double my, int x, int y, int w, int h) { return mx >= x && my >= y && mx < x + w && my < y + h; }
    static void button(GuiGraphics g, int x, int y, int w, String ico, String s, boolean on, int mx, int my) {
        boolean o = in(mx, my, x, y, w, 13); nine(g, "button", x, y, w, 13, 24, 16, 4, on ? 0xFFFFD79A : o ? 0xFFFFFFFF : 0xFFC4CACB); if (o || on) nine(g, "glow", x, y, w, 13, 28, 28, 6, on ? ACCENT : 0x70D6A654); int tw = s.isEmpty() ? 0 : width(s, SMALL), iw = ico == null ? 0 : 9, x0 = x + (w - tw - iw) / 2; if (ico != null) icon(g, ico, x0 - (tw > 0 ? 1 : 0), y + 3, 8, o || on ? ACCENT : DIM); if (tw > 0) text(g, s, SMALL, x0 + iw, y + 4, o || on ? TXT : 0xFFAFB6B4);
    }
    /** полоса: доля, цвет и метка */
    static void bar(GuiGraphics g, int x, int y, int w, double k, int col, double mark) { g.fill(x, y, x + w, y + 3, 0xFF0A0C0D); int f = (int) Math.round(w * Math.max(0, Math.min(1, k))); g.fillGradient(x, y, x + f, y + 3, col, col & 0xFFFFFF | 0xB0000000); g.fill(x, y + 3, x + w, y + 4, 0x18FFFFFF); if (mark > 0) { int m = x + (int) (w * mark); g.fill(m, y - 1, m + 1, y + 4, 0xFFE4E3DA); } }
}
