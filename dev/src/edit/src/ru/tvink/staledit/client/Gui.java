package ru.tvink.staledit.client;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import ru.tvink.staledit.StalEdit;

/** Общий вид окон (тот же, что у рейдов): панели, кнопки, текст. Кнопки собираются прямо при рисовании. */
abstract class Gui extends Screen {
    static final int BG = 0xF20B0D0E, PANEL = 0xF2141819, LINE = 0xFF2B3133, HOVER = 0xFF232A2C, AMBER = 0xFFD9A441, GREEN = 0xFF7DBE6A, RED = 0xFFCF5A43, BLUE = 0xFF6FA8C9, TEXT = 0xFFE4E1D6, DIM = 0xFF8B8F88;
    static final ResourceLocation UI = new ResourceLocation(StalEdit.ID, "ui"), BOLD = new ResourceLocation(StalEdit.ID, "bold"), BIG = new ResourceLocation(StalEdit.ID, "big");
    record Hit(int x, int y, int w, int h, Runnable run) { boolean in(double a, double b) { return a >= x && b >= y && a < x + w && b < y + h; } }
    final List<Hit> hits = new ArrayList<>(); int mx, my; boolean dirty; Component tip;
    Gui(String t) { super(Component.literal(t)); }
    @Override public boolean isPauseScreen() { return false; }

    static Component t(String s, ResourceLocation f) { return Component.literal(s).withStyle(Style.EMPTY.withFont(f)); }
    static Font font() { return Minecraft.getInstance().font; }
    static int w(String s, ResourceLocation f) { return font().width(t(s, f)); }
    static void text(GuiGraphics g, String s, int x, int y, int c, ResourceLocation f) { g.drawString(font(), t(s, f), x, y, c, false); }
    static void mid(GuiGraphics g, String s, int x, int y, int c, ResourceLocation f) { text(g, s, x - w(s, f) / 2, y, c, f); }
    static int wrap(GuiGraphics g, String s, int x, int y, int w, int c) { for (var l : font().split(t(s, UI), w)) { g.drawString(font(), l, x, y, c, false); y += 11; } return y; }
    static void box(GuiGraphics g, int x, int y, int w, int h, int fill, int line) { g.fill(x, y, x + w, y + h, fill); if (line != 0) frame(g, x, y, w, h, line); }
    static void frame(GuiGraphics g, int x, int y, int w, int h, int c) { g.fill(x, y, x + w, y + 1, c); g.fill(x, y + h - 1, x + w, y + h, c); g.fill(x, y + 1, x + 1, y + h - 1, c); g.fill(x + w - 1, y + 1, x + w, y + h - 1, c); }
    boolean over(int x, int y, int w, int h) { return mx >= x && my >= y && mx < x + w && my < y + h; }
    void btn(GuiGraphics g, int x, int y, int w, int h, String s, boolean on, int accent, Runnable r) {
        boolean o = r != null && over(x, y, w, h); box(g, x, y, w, h, on ? (accent & 0xFFFFFF) | 0x38000000 : o ? HOVER : 0xFF1A1F21, on || o ? accent : LINE); mid(g, s, x + w / 2, y + (h - 8) / 2, r == null ? 0xFF5B605C : on ? 0xFFFFFFFF : TEXT, UI); if (r != null) hits.add(new Hit(x, y, w, h, r));
    }
    void begin(GuiGraphics g, int a, int b) { mx = a; my = b; hits.clear(); tip = null; }
    @Override public boolean mouseClicked(double x, double y, int b) {
        if (super.mouseClicked(x, y, b)) return true; if (b != 0) return false;
        for (int i = hits.size() - 1; i >= 0; i--) if (hits.get(i).in(x, y)) { Minecraft.getInstance().getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK.value(), 1.3f, .35f)); hits.get(i).run.run(); return true; } return false;
    }
    static String time(int ticks) { int s = ticks / 20; return String.format("%d:%02d", s / 60, s % 60); }
}
