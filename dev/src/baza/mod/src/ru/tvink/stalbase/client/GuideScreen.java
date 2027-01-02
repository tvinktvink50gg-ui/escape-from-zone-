package ru.tvink.stalbase.client;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.nbt.CompoundTag;

/** Проводник: что здесь к чему, паёк новичка и доска рейдов. */
final class GuideScreen extends Kit {
    static final String[][] W = {{"Рейд", "Доска за спиной у Лиса. Выбираешь место, заходишь, собираешь, что унесёшь, и ищешь выход: N покажет, где он. Не успел — всё потеряно."}, {"Погиб", "Очнёшься в медпункте. Вещи останутся на теле, но сумка и камера хранения — твои всегда."}, {"Камера хранения", "Южная стена цеха, железные шкафы. Личный склад, чужой туда не заглянет."}, {"Убежище", "Круглая гермодверь в западной стене. Дверь одна на всех, а комната за ней у каждого своя."}, {"Торговцы", "Снабжение и механик — в конце цеха, скупщик — в вагоне, буфет — за цехом, врач и учёный — северные двери, охотник — сторожка во дворе."}, {"Стрельбище", "Во дворе у восточного забора. Проверь ствол до рейда, а не во время."}};
    boolean kit;
    GuideScreen(CompoundTag t) { super("Проводник"); id = "guide"; data(t); }
    void data(CompoundTag t) { say = t.getString("say"); kit = t.getBoolean("kit"); }
    @Override public void render(GuiGraphics g, int a, int b, float pt) {
        renderBackground(g); hits.clear(); mx = a; my = b; int w = Math.min(width - 16, 520), h = Math.min(height - 16, 290), x = (width - w) / 2, y = (height - h) / 2, L = 140; box(g, x, y, L, h, PANEL, LINE); int ph = Math.min(130, h - 130); face(g, x + 6, y + 6, L - 12, ph); int ty = y + ph + 12; text(g, "Лис", x + 8, ty, TXT, BIG); text(g, "Проводник", x + 8, ty + 13, AMBER, UI); wrap(g, "«" + say + "»", x + 8, ty + 28, L - 16, 0xFFB9BBB0);
        btn(g, x + 6, y + h - 44, L - 12, 17, kit ? "Взять паёк новичка" : "Паёк уже взят", kit, GREEN, kit ? () -> send("kit", id, null) : null); btn(g, x + 6, y + h - 24, L - 12, 17, "Доска рейдов", false, AMBER, () -> send("raid", id, null));
        int X = x + L + 4, R = w - L - 4; box(g, X, y, R, h, PANEL, LINE); text(g, "База «Депо»", X + 10, y + 9, TXT, BIG); int cy = y + 27; for (String[] q : W) { text(g, q[0], X + 10, cy, AMBER, BOLD); cy = wrap(g, q[1], X + 10, cy + 11, R - 20, 0xFFCFCDC2) + 4; }
    }
}
