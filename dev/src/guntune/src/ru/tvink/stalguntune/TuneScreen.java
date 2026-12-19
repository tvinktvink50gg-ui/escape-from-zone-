package ru.tvink.stalguntune;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;

import java.util.Locale;

/** Окно настройки: шесть полей с «−/+», Применить, Сброс к паку. */
public class TuneScreen extends Screen {
    final String gun; final Component title2;
    final EditBox[] box = new EditBox[Values.N];
    static final float[] STEP = {1f, 25f, 0.1f, 0.1f, 0.25f, 0.05f};
    String status = "";

    TuneScreen(String gun, Component name) { super(Component.literal("Настройка оружия")); this.gun = gun; this.title2 = name; }

    @Override protected void init() {
        int x = width / 2 - 40, y = height / 2 - 78;
        for (int i = 0; i < Values.N; i++) {
            final int k = i; int yy = y + i * 24;
            box[i] = new EditBox(font, x, yy, 80, 18, Component.literal(Values.NAMES[i]));
            box[i].setMaxLength(12); addRenderableWidget(box[i]);
            addRenderableWidget(Button.builder(Component.literal("−"), b -> step(k, -1)).bounds(x + 84, yy, 20, 18).build());
            addRenderableWidget(Button.builder(Component.literal("+"), b -> step(k, 1)).bounds(x + 106, yy, 20, 18).build());
        }
        int by = y + Values.N * 24 + 8;
        addRenderableWidget(Button.builder(Component.literal("Применить"), b -> send((byte) 0)).bounds(width / 2 - 154, by, 100, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Сброс к паку"), b -> send((byte) 1)).bounds(width / 2 - 50, by, 100, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Закрыть"), b -> onClose()).bounds(width / 2 + 54, by, 100, 20).build());
        load();
    }

    void load() {
        var d = TuneClient.client(gun);
        if (d == null) { status = "нет данных пушки"; return; }
        float[] v = Values.read(d);
        for (int i = 0; i < Values.N; i++) box[i].setValue(fmt(i, v[i]));
    }

    static String fmt(int i, float v) { return i == 1 ? String.valueOf(Math.round(v)) : String.format(Locale.ROOT, "%.3f", v).replaceAll("0+$", "").replaceAll("\\.$", ""); }

    float val(int i) { try { return Float.parseFloat(box[i].getValue().replace(',', '.').trim()); } catch (Exception e) { return Float.NaN; } }

    void step(int i, int s) {
        float v = val(i); if (Float.isNaN(v)) return;
        box[i].setValue(fmt(i, Math.max(0, v + s * STEP[i] * (hasShiftDown() ? 10 : 1))));
    }

    void send(byte op) {
        float[] v = new float[Values.N];
        for (int i = 0; i < Values.N; i++) { v[i] = val(i); if (Float.isNaN(v[i]) || v[i] < 0) { status = "неверное число: " + Values.NAMES[i]; return; } }
        StalGunTune.CH.sendToServer(new StalGunTune.Tune(gun, op, v));
        status = op == 1 ? "сброшено к значениям пака" : "применено — стреляй";
    }

    @Override public boolean keyPressed(int key, int sc, int mod) {
        if (key == 257 || key == 335) { send((byte) 0); return true; }   // Enter — применить
        return super.keyPressed(key, sc, mod);
    }

    @Override public void render(GuiGraphics g, int mx, int my, float pt) {
        renderBackground(g);
        int x = width / 2 - 40, y = height / 2 - 78;
        g.drawCenteredString(font, Component.literal("Настройка: ").append(title2).append(" (" + gun + ")"), width / 2, y - 28, 0xFFFFFF);
        float[] o = TuneClient.ORIG.get(gun);
        for (int i = 0; i < Values.N; i++) {
            g.drawString(font, Values.NAMES[i], x - 8 - font.width(Values.NAMES[i]), y + i * 24 + 5, 0xE0E0E0);
            if (o != null) g.drawString(font, "в паке " + fmt(i, o[i]), x + 132, y + i * 24 + 5, 0x909090);
        }
        g.drawCenteredString(font, "Shift + «−/+» — шаг ×10, Enter — применить", width / 2, y - 14, 0x909090);
        super.render(g, mx, my, pt);
        g.drawCenteredString(font, status, width / 2, y + Values.N * 24 + 34, 0x80FF80);
    }

    @Override public boolean isPauseScreen() { return false; }
}
