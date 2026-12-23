package ru.tvink.stalloot.client;

import java.util.*;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.*;
import net.minecraft.sounds.SoundEvents;
import ru.tvink.stalloot.Net;

/** Настройка шлюза и пульта: название, ключ, автозакрытие, сирена, привязка. Сохраняется сразу */
public class GateScreen extends Screen {
    record Hit(int x, int y, int w, int h, Runnable r) { } final List<Hit> hits = new ArrayList<>(); CompoundTag d; EditBox name; int mx, my;
    static final int W = 236; GateScreen(CompoundTag t) { super(Component.literal("Шлюз")); d = t; }
    void data(CompoundTag t) { d = t; rebuildWidgets(); } boolean gate() { return d.contains("gate"); } boolean panel() { return d.contains("panel"); }
    @Override public boolean isPauseScreen() { return false; }
    int X() { return width / 2 - W / 2; } int H() { return (gate() ? 164 : 34) + (panel() ? 42 : 0); } int Y() { return Math.max(6, height / 2 - H() / 2); }
    @Override protected void init() { name = null; if (!gate()) return; name = new EditBox(font, X() + 66, Y() + 30, W - 80, 12, Component.empty()); name.setBordered(false); name.setMaxLength(32); name.setValue(d.getString("name")); name.setTextColor(0xE4E1D6); name.setFormatter((s, i) -> net.minecraft.util.FormattedCharSequence.forward(s, LooseRenderer.UI)); name.setResponder(s -> { d.putString("name", s); push(); }); addRenderableWidget(name); }
    CompoundTag ref() { CompoundTag t = new CompoundTag(); for (String k : new String[]{"gate", "panel"}) if (d.contains(k)) t.putLong(k, d.getLong(k)); return t; }
    void push() { CompoundTag t = ref(); t.putString("name", d.getString("name")); t.putString("key", d.getString("key")); t.putInt("auto", d.getInt("auto")); t.putBoolean("siren", d.getBoolean("siren")); Net.send("g_set", t); }
    void send(String a, String kind) { CompoundTag t = ref(); if (kind != null) t.putString("kind", kind); Net.send(a, t); }
    void text(GuiGraphics g, String s, int x, int y, int c, Style f) { g.drawString(font, Component.literal(s).withStyle(f), x, y, c, false); }
    void btn(GuiGraphics g, int x, int y, int w, int h, String s, boolean on, int c, Runnable r) { boolean o = mx >= x && my >= y && mx < x + w && my < y + h; g.fill(x, y, x + w, y + h, on || o ? c : 0xFF2B3133); g.fill(x + 1, y + 1, x + w - 1, y + h - 1, on ? 0xFF000000 | (c >> 2 & 0x3F3F3F) + 0x0E1112 : o ? 0xFF232A2C : 0xFF1A1F21); Component t = Component.literal(s).withStyle(LooseRenderer.UI); g.drawString(font, t, x + w / 2 - font.width(t) / 2, y + (h - 8) / 2, on ? 0xFFFFFFFF : 0xFFE4E1D6, false); hits.add(new Hit(x, y, w, h, r)); }
    void key(int k) { ListTag l = d.getList("keys", 10); int n = l.size() + 1, i = 0; for (int q = 0; q < l.size(); q++) if (l.getCompound(q).getString("id").equals(d.getString("key"))) i = q + 1; i = ((i + k) % n + n) % n; d.putString("key", i == 0 ? "" : l.getCompound(i - 1).getString("id")); push(); }
    @Override public void render(GuiGraphics g, int a, int b, float pt) {
        renderBackground(g); hits.clear(); mx = a; my = b; int x = X(), y = Y(), h = H(); g.fill(x - 1, y - 1, x + W + 1, y + h + 1, 0xFF2B3133); g.fill(x, y, x + W, y + h, 0xF2141819); text(g, gate() ? "Шлюз" : "Пульт шлюза", x + 12, y + 9, 0xFFE4E1D6, LooseRenderer.BOLD);
        if (gate()) {
            btn(g, x + W - 84, y + 6, 72, 15, d.getBoolean("open") ? "Закрыть" : "Открыть", false, 0xFFD2A94E, () -> { send("g_test", null); d.putBoolean("open", !d.getBoolean("open")); }); y += 27; text(g, "Название", x + 12, y + 3, 0xFF8B8F88, LooseRenderer.UI); g.fill(x + 62, y - 1, x + W - 12, y + 14, 0xFF2B3133); g.fill(x + 63, y, x + W - 13, y + 13, 0xFF0F1213); y += 21; String k = "без ключа", t = ""; for (Tag q : d.getList("keys", 10)) if (((CompoundTag) q).getString("id").equals(d.getString("key"))) { k = ((CompoundTag) q).getString("n"); t = ((CompoundTag) q).getString("t"); } boolean has = !d.getString("key").isEmpty(); text(g, "Ключ", x + 12, y + 4, 0xFF8B8F88, LooseRenderer.UI); btn(g, x + 62, y, 16, 15, "‹", false, 0xFFD2A94E, () -> key(-1)); btn(g, x + W - 28, y, 16, 15, "›", false, 0xFFD2A94E, () -> key(1)); Component c = Component.literal(font.plainSubstrByWidth(k, W - 124)).withStyle(LooseRenderer.UI); g.drawString(font, c, x + 62 + (W - 74) / 2 - font.width(c) / 2, y + 4, has ? 0xFFF2C866 : 0xFFE4E1D6, false); y += 19;
            int w = (W - 24 - 8) / 3; btn(g, x + 12, y, w, 15, "+ карта", false, 0xFF6FA8C9, () -> send("g_key", "card")); btn(g, x + 16 + w, y, w, 15, "+ ключ", false, 0xFF6FA8C9, () -> send("g_key", "steel")); btn(g, x + 20 + 2 * w, y, w, 15, "Дать мне", false, 0xFF7DBE6A, () -> send("g_give", null)); y += 23; int s = d.getInt("auto"); text(g, "Закрывается сам", x + 12, y + 4, 0xFF8B8F88, LooseRenderer.UI); btn(g, x + W - 98, y, 16, 15, "−", false, 0xFFD2A94E, () -> { d.putInt("auto", Math.max(0, s - 5)); push(); }); btn(g, x + W - 28, y, 16, 15, "+", false, 0xFFD2A94E, () -> { d.putInt("auto", Math.min(600, s + 5)); push(); }); Component v = Component.literal(s == 0 ? "нет" : "через " + s + " с").withStyle(LooseRenderer.UI); g.drawString(font, v, x + W - 55 - font.width(v) / 2, y + 4, 0xFFE4E1D6, false); y += 19; btn(g, x + 12, y, W - 24, 15, d.getBoolean("siren") ? "Сирена: есть" : "Сирена: нет", d.getBoolean("siren"), 0xFFD2A94E, () -> { d.putBoolean("siren", !d.getBoolean("siren")); push(); }); y += 19; for (var q : font.split(Component.literal("Где попадается ключ — «Набор слесаря», ПКМ в воздух, «Ключи». Рычаг у рамы тоже открывает.").withStyle(LooseRenderer.UI), W - 24)) { g.drawString(font, q, x + 12, y, 0xFF6B706B, false); y += 10; } y = Y() + 164;
        } else y += 24;
        if (panel()) { text(g, gate() ? "Пульт привязан, до шлюза " + d.getInt("dist") + " м" : d.getInt("near") > 0 ? "Пульт ни к чему не привязан" : "Рядом нет ни одного шлюза", x + 12, y + 2, gate() ? 0xFFA6E08F : 0xFFF0A08C, LooseRenderer.UI); if (d.getInt("near") > 0) btn(g, x + 12, y + 14, W - 24, 15, gate() ? "Другой шлюз (рядом их " + d.getInt("near") + ")" : "Привязать ближайший", false, 0xFFD2A94E, () -> send("g_link", null)); } super.render(g, a, b, pt);
    }
    @Override public void renderBackground(GuiGraphics g) { g.fill(0, 0, width, height, 0x70000000); }
    @Override public boolean mouseClicked(double x, double y, int b) { if (super.mouseClicked(x, y, b)) return true; for (Hit h : new ArrayList<>(hits)) if (x >= h.x && y >= h.y && x < h.x + h.w && y < h.y + h.h) { minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK.value(), 1.3f, .35f)); h.r.run(); return true; } return false; }
}
