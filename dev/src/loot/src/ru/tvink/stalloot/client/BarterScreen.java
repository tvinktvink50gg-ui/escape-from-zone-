package ru.tvink.stalloot.client;

import java.util.*;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.ItemStack;
import ru.stalker.stalinv.*;
import ru.tvink.stalloot.*;

/** Бартер: слева торговцы, справа сделки — что отдать и что получить */
public class BarterScreen extends Screen {
    static final int PANEL = 0xF2141819, LINE = 0xFF2B3133, AMBER = 0xFFD2A94E, GREEN = 0xFF7DBE6A, RED = 0xFFCF5A43, TXT = 0xFFE4E1D6, DIM = 0xFF8B8F88; static final Style UI = LooseRenderer.UI, BOLD = LooseRenderer.BOLD, TITLE = Style.EMPTY.withFont(new ResourceLocation("stalinv", "title")), SMALL = Style.EMPTY.withFont(new ResourceLocation("stalinv", "small"));
    static class Row { int i; String t; List<ItemStack> g = new ArrayList<>(); int[] n, h; ItemStack r; int rn; boolean ok, b; } record Hit(int x, int y, int w, int h, Runnable r) { }
    final List<Row> rows = new ArrayList<>(); final List<String> traders = new ArrayList<>(); final List<Hit> hits = new ArrayList<>(); String sel = ""; int scroll, max, rev; boolean op, only; String msg = ""; boolean good; long at; EditBox name; ItemStack tip = ItemStack.EMPTY;
    BarterScreen(CompoundTag t) { super(Component.literal("Бартер")); sel = t.getString("trader"); data(t); }
    void data(CompoundTag t) {
        rows.clear(); traders.clear(); rev = t.getInt("rev"); op = t.getBoolean("op"); int k = 0; for (Tag e : t.getList("l", 10)) { CompoundTag c = (CompoundTag) e; Row r = new Row(); r.i = k++; r.t = c.getString("t"); r.b = c.getBoolean("b"); if (!traders.contains(r.t)) traders.add(r.t); ListTag g = c.getList("g", 10); r.n = new int[g.size()]; r.h = c.getIntArray("h"); r.ok = true; for (int i = 0; i < g.size(); i++) { r.g.add(ItemStack.of(g.getCompound(i))); r.n[i] = g.getCompound(i).getInt("n"); r.ok &= r.h[i] >= r.n[i]; } r.r = ItemStack.of(c.getCompound("r")); r.rn = c.getCompound("r").getInt("n"); rows.add(r); }
        if (!traders.contains(sel) && !traders.isEmpty()) sel = traders.get(0); if (t.contains("msg") || t.contains("ok")) { good = t.contains("ok"); msg = good ? t.getString("ok") : t.getString("msg"); at = System.currentTimeMillis(); }
    }
    @Override protected void init() { name = new EditBox(font, 0, 0, 90, 12, Component.empty()); name.setBordered(false); name.setMaxLength(24); name.setValue(sel); name.setFormatter((s, i) -> net.minecraft.util.FormattedCharSequence.forward(s, UI)); addWidget(name); }
    @Override public boolean isPauseScreen() { return false; }
    int text(GuiGraphics g, String s, Style f, int x, int y, int c) { return g.drawString(font, Component.literal(s).withStyle(f), x, y, c, false); } int w(String s, Style f) { return font.width(Component.literal(s).withStyle(f)); } void mid(GuiGraphics g, String s, Style f, int x, int y, int c) { text(g, s, f, x - w(s, f) / 2, y, c); }
    static void box(GuiGraphics g, int x, int y, int w, int h, int f, int l) { g.fill(x, y, x + w, y + h, f); g.renderOutline(x, y, w, h, l); }
    void btn(GuiGraphics g, int x, int y, int w, int h, String s, boolean on, int col, int mx, int my, Runnable r) { boolean o = r != null && mx >= x && my >= y && mx < x + w && my < y + h; box(g, x, y, w, h, on ? col & 0xFFFFFF | 0x38000000 : o ? 0xFF232A2C : 0xFF1A1F21, on || o ? col : LINE); mid(g, s, UI, x + w / 2, y + (h - 9) / 2 + 1, r == null ? 0xFF5B605C : TXT); if (r != null) hits.add(new Hit(x, y, w, h, r)); }
    void send(String a, Row r) { CompoundTag t = new CompoundTag(); if (r != null) { t.putInt("i", r.i); t.putInt("rev", rev); } else t.putString("trader", name.getValue()); Net.send(a, t); }

    /** плитка предмета: до 62×44, крупнее для больших */
    void item(GuiGraphics g, ItemStack t, int x, int y, int W, int H, int n, int have, int mx, int my) {
        boolean need = have >= 0, ok = have >= n; box(g, x, y, W, H, 0xFF14181A, need ? ok ? 0xFF4C6B45 : 0xFF6B3A32 : 0xFF6B5A2E); int[] v = Sizes.of(t); float c = Math.min((W - 6f) / v[0], (H - 12f) / v[1]); c = Math.min(c, 24); int iw = Math.round(v[0] * c), ih = Math.round(v[1] * c); Art.item(g, t, x + (W - iw) / 2, y + (H - 9 - ih) / 2 + 1, iw, ih, false);
        g.pose().pushPose(); g.pose().translate(0, 0, 220); String s = need ? Math.min(have, 999) + " / " + n : "×" + n; if (need || n > 1) text(g, s, SMALL, x + W - 3 - w(s, SMALL), y + H - 9, need ? ok ? GREEN : RED : TXT); g.pose().popPose(); if (mx >= x && my >= y && mx < x + W && my < y + H) tip = t;
    }
    @Override public void render(GuiGraphics g, int mx, int my, float pt) {
        renderBackground(g); hits.clear(); tip = ItemStack.EMPTY; int W = Math.min(width - 16, 560), H = Math.min(height - 16, 330), x = (width - W) / 2, y = (height - H) / 2, L = 118; box(g, x, y, W, 24, PANEL, LINE); text(g, "Бартер", TITLE, x + 10, y + 7, TXT); text(g, "вещь на вещь — из рюкзака и личного склада", SMALL, x + 20 + w("Бартер", TITLE), y + 10, DIM); btn(g, x + W - 128, y + 4, 120, 16, "Только доступные", only, GREEN, mx, my, () -> { only = !only; scroll = 0; });
        box(g, x, y + 28, L, H - 28, PANEL, LINE); int ty = y + 36; for (String t : traders) { int n = 0, a = 0; for (Row r : rows) if (r.t.equals(t)) { n++; if (r.ok) a++; } boolean on = t.equals(sel); if (on) g.fill(x + 4, ty - 2, x + L - 4, ty + 22, 0x40D2A94E); if (on) g.fill(x + 4, ty - 2, x + 6, ty + 22, AMBER); text(g, t, BOLD, x + 12, ty + 1, on ? TXT : 0xFFB9BBB0); text(g, a > 0 ? "можно обменять: " + a : "сделок: " + n, SMALL, x + 12, ty + 12, a > 0 ? GREEN : DIM); hits.add(new Hit(x + 4, ty - 2, L - 8, 24, () -> { sel = t; name.setValue(t); scroll = 0; })); ty += 28; }
        if (op) { int by = y + H - 62; text(g, "Новая сделка", SMALL, x + 10, by - 2, AMBER); box(g, x + 8, by + 8, L - 16, 16, 0xFF0F1213, name.isFocused() ? AMBER : LINE); name.setX(x + 12); name.setY(by + 12); name.setWidth(L - 24); name.render(g, mx, my, pt); btn(g, x + 8, by + 28, L - 16, 16, "+ из слотов 1–4 и 9", false, GREEN, mx, my, () -> send("add", null)); text(g, "1–4 отдать, 9 получить", SMALL, x + 10, by + 48, DIM); }
        int X = x + L + 4, RW = W - L - 4, Y = y + 28, RH = H - 28; box(g, X, Y, RW, RH, PANEL, LINE); g.enableScissor(X + 1, Y + 1, X + RW - 1, Y + RH - 1); int ry = Y + 6 - scroll, cnt = 0; rows.sort((a, b) -> a.b != b.b ? a.b ? -1 : 1 : a.b ? Boolean.compare(b.ok, a.ok) : 0);                       // сборка из частей — первой
        for (Row r : rows) {
            if (!r.t.equals(sel) || only && !r.ok) continue; cnt++; if (ry > Y - 60 && ry < Y + RH) {
                box(g, X + 6, ry, RW - 16, 52, 0xFF101314, r.ok ? 0xFF3C4A3A : LINE); int ix = X + 10, q = Math.min(62, (RW - 16 - 176) / Math.max(3, r.g.size())); boolean vis = my > Y && my < Y + RH; for (int i = 0; i < r.g.size(); i++) { item(g, r.g.get(i), ix, ry + 4, q - 3, 44, r.n[i], r.h[i], vis ? mx : -1, my); ix += q; }
                int rx = X + RW - 16 - 160; mid(g, "→", TITLE, rx - 4, ry + 20, r.ok ? AMBER : DIM); item(g, r.r, rx + 6, ry + 4, 84, 44, r.rn, -1, vis ? mx : -1, my); if (ry + 18 > Y && ry + 34 < Y + RH) btn(g, rx + 96, ry + 17, 62, 18, r.b ? "Собрать" : "Обменять", false, GREEN, mx, my, r.ok ? () -> send("deal", r) : null); if (op && !r.b && ry + 12 < Y + RH && ry > Y) btn(g, rx + 148, ry + 3, 11, 11, "×", false, RED, mx, my, () -> send("del", r)); }
            ry += 56; }
        g.disableScissor(); max = Math.max(0, cnt * 56 + 12 - RH); if (scroll > max) scroll = max; if (cnt == 0) mid(g, only ? "Пока нечего обменять" : "Сделок нет", UI, X + RW / 2, Y + RH / 2, DIM); if (max > 0) { int k = Math.max(16, RH * RH / (max + RH)); g.fill(X + RW - 6, Y + 4, X + RW - 4, Y + RH - 4, 0x20FFFFFF); int sy = Y + 4 + (RH - 8 - k) * scroll / max; g.fill(X + RW - 6, sy, X + RW - 4, sy + k, AMBER); }
        if (System.currentTimeMillis() - at < 3500 && !msg.isEmpty()) { int mw = w(msg, BOLD) + 20; g.pose().pushPose(); g.pose().translate(0, 0, 300); box(g, X + RW / 2 - mw / 2, Y + RH - 26, mw, 18, 0xF00B0D0E, good ? GREEN : RED); mid(g, msg, BOLD, X + RW / 2, Y + RH - 21, TXT); g.pose().popPose(); }
        if (!tip.isEmpty()) g.renderTooltip(font, tip, mx, my);
    }
    @Override public boolean mouseClicked(double x, double y, int b) { if (super.mouseClicked(x, y, b)) return true; setFocused(null); if (b == 0) for (int i = hits.size() - 1; i >= 0; i--) { Hit h = hits.get(i); if (x >= h.x && y >= h.y && x < h.x + h.w && y < h.y + h.h) { minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK.value(), 1.3f, .35f)); h.r.run(); return true; } } return false; }
    @Override public boolean mouseScrolled(double x, double y, double d) { scroll = Math.max(0, Math.min(max, scroll - (int) (d * 28))); return true; }
}
