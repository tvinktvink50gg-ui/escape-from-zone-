package ru.tvink.stalraid.client;

import java.util.*;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.nbt.*;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.*;

/** Итоги рейда: чем кончилось, убитые, что вынес (или потерял) и сколько это стоит */
public class EndScreen extends Gui {
    final CompoundTag d; final long born = System.currentTimeMillis(); final List<ItemStack> it = new ArrayList<>(); final boolean ok, dead; int row, ticked;
    public EndScreen(CompoundTag d) { super("Итоги рейда"); this.d = d; String h = d.getString("how"); ok = h.equals("out"); dead = h.equals("dead"); for (Tag t : d.getList("got", 10)) { ItemStack s = ItemStack.of(((CompoundTag) t).getCompound("i")); s.setCount(1); it.add(s); } }
    static double ease(double t) { t = Math.max(0, Math.min(1, t)); return 1 - Math.pow(1 - t, 3); }
    static String money(long v) { return String.format("%,d", v).replace(',', ' ').replace('\u00a0', ' ') + " ₽"; }

    @Override public void render(GuiGraphics g, int a, int b, float pt) {
        begin(g, a, b); long t = System.currentTimeMillis() - born; int c = ok ? GREEN : RED; g.fill(0, 0, width, height, Hud.alpha(Math.min(1, .75 + t / 1600.0) * .97, 0x0B0D0E)); g.fillGradient(0, 0, width, 70, (c & 0xFFFFFF) | 0x2C000000, c & 0xFFFFFF);
        int W = Math.min(width - 24, 460), x = width / 2 - W / 2, y = 16; double q = ease(t / 500.0); g.pose().pushPose(); g.pose().translate(x - (1 - q) * 30, y, 0); g.pose().scale(2, 2, 1); text(g, ok ? "Вышел живым" : dead ? "Погиб" : "Пропал без вести", 0, 0, Hud.alpha(q, c), BIG); g.pose().popPose();
        String loc = d.getString("loc") + " · " + (d.getBoolean("pvp") ? "ПвП" : "ПвЕ") + " · в рейде " + time(d.getInt("sec") * 20); text(g, loc, x, y + 25, Hud.alpha(q, TEXT), UI); if (dead && !d.getString("by").isEmpty()) text(g, "Причина: " + d.getString("by"), x, y + 37, Hud.alpha(q, 0xFFF0A08C), UI);
        CompoundTag me = d.getCompound("me"); y = 68; int lw = (int) (W * .43), rx = x + lw + 10, rw = W - lw - 10, bot = height - 44;
        // ---- слева: бой
        box(g, x, y, lw, bot - y, PANEL, LINE); String[][] s = {{"Убито", "" + d.getInt("all")}, {"В голову", "" + d.getInt("heads")}, {"Нанёс урона", "" + Math.round(d.getFloat("dealt"))}, {"Получил", "" + Math.round(d.getFloat("taken"))}, {"Прошёл", d.getInt("walk") >= 1000 ? String.format(Locale.ROOT, "%.1f км", d.getInt("walk") / 1000.0) : d.getInt("walk") + " м"}, {"Дальний выстрел", d.getInt("far") + " м"}};
        for (int i = 0; i < s.length; i++) { double k = ease((t - 250 - i * 70) / 350.0); int cx = x + 9 + i % 2 * (lw / 2 - 2), cy = y + 8 + i / 2 * 26; if (k <= 0) continue; text(g, s[i][0], cx, cy, Hud.alpha(k, DIM), UI); text(g, s[i][1], cx, cy + 10, Hud.alpha(k, i == 0 ? AMBER : TEXT), BIG); }
        int ky = y + 90; g.fill(x + 9, ky - 4, x + lw - 9, ky - 3, LINE); ListTag kl = d.getList("kills", 10); if (kl.isEmpty()) text(g, "Никого не убил", x + 9, ky + 2, DIM, UI); for (int i = 0; i < kl.size() && ky < bot - 12; i++) { CompoundTag k = kl.getCompound(i); double z = ease((t - 700 - i * 90) / 300.0); if (z <= 0) break; text(g, font.plainSubstrByWidth(k.getString("n"), lw - 50), x + 9, ky + 2, Hud.alpha(z, TEXT), UI); String n = "×" + k.getInt("c"); text(g, n, x + lw - 9 - w(n, UI), ky + 2, Hud.alpha(z, AMBER), UI); ky += 12; }
        // ---- справа: добыча
        box(g, rx, y, rw, bot - y, PANEL, LINE); text(g, ok ? "Вынес" : "Потерял найденное", rx + 9, y + 8, TEXT, BOLD); long sum = (long) (d.getLong("sum") * ease((t - 500) / 1400.0)); String m = money(sum); text(g, m, rx + rw - 9 - w(m, BIG), y + 7, ok ? GREEN : RED, BIG); if (d.getBoolean("record") && t > 1900) { double z = ease((t - 1900) / 300.0); text(g, "Личный рекорд!", rx + rw - 9 - w("Личный рекорд!", UI), y + 19, Hud.alpha(z, AMBER), UI); }
        ListTag gl = d.getList("got", 10); int cell = 34, cols = Math.max(1, (rw - 14) / cell), rows = Math.max(1, (bot - y - 36) / cell), gy = y + 31; row = Math.max(0, Math.min(row, (it.size() + cols - 1) / cols - rows)); if (it.isEmpty()) text(g, "Пустые карманы", rx + 9, gy + 2, DIM, UI); int from = row * cols;
        for (int i = from; i < it.size() && i < from + rows * cols; i++) { CompoundTag e = gl.getCompound(i); double z = ease((t - 600 - (i - from) * 55) / 260.0); if (z <= 0) break; int ix = rx + 8 + (i - from) % cols * cell, iy = gy + (i - from) / cols * cell; box(g, ix, iy, cell - 2, cell - 2, over(ix, iy, cell - 2, cell - 2) ? HOVER : 0xFF1A1F21, LINE); g.pose().pushPose(); float sc = (float) (1.35 * z); g.pose().translate(ix + 16, iy + 13, 0); g.pose().scale(sc, sc, 1); g.renderItem(it.get(i), -8, -8); g.pose().popPose(); g.pose().pushPose(); g.pose().translate(0, 0, 250); if (e.getInt("n") > 1) { String n = e.getInt("n") + ""; text(g, n, ix + cell - 5 - w(n, UI), iy + 2, TEXT, UI); } String v = small(e.getLong("v")); text(g, v, ix + cell - 5 - w(v, UI), iy + cell - 11, ok ? 0xFFA6E08F : 0xFFF08A72, UI); g.pose().popPose(); if (over(ix, iy, cell - 2, cell - 2)) tip = it.get(i).getHoverName().copy().append(" · " + money(e.getLong("v"))); }
        if (it.size() > rows * cols) { String n = "колесо — ещё " + Math.max(0, it.size() - from - rows * cols); text(g, n, rx + rw - 9 - w(n, UI), bot - 11, DIM, UI); }
        // ---- внизу: всего
        int r = Math.max(1, me.getInt("raids")); String all = "Рейдов " + me.getInt("raids") + "   Выжил " + me.getInt("out") * 100 / r + " %   Подряд " + me.getInt("row") + "   Вынес всего " + money(me.getLong("money")); text(g, all, x, height - 32, Hud.alpha(ease((t - 900) / 500.0), DIM), UI); btn(g, x + W - 90, height - 37, 90, 18, "Готово", true, c, this::onClose);
        if (t > 500 && t < 1900 && t / 90 > ticked && d.getLong("sum") > 0) { ticked = (int) (t / 90); minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.EXPERIENCE_ORB_PICKUP, .8f + (t - 500) / 1400f * .7f, .08f)); } super.render(g, a, b, pt); if (tip != null) g.renderTooltip(font, tip, a, b);
    }
    static String small(long v) { return v >= 1000000 ? String.format(Locale.ROOT, "%.1fм", v / 1e6) : v >= 10000 ? v / 1000 + "к" : v >= 1000 ? String.format(Locale.ROOT, "%.1fк", v / 1e3) : v + ""; }
    @Override public boolean mouseScrolled(double x, double y, double s) { row -= (int) Math.signum(s); return true; }
}
