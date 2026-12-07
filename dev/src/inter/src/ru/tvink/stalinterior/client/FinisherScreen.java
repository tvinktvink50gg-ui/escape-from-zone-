package ru.tvink.stalinterior.client;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.AbstractSliderButton;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.CycleButton;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import ru.tvink.stalinterior.Finisher;
import ru.tvink.stalinterior.Reg;

/** Настройки набора отделочника: режим, что расставлять, какие следы времени. */
public class FinisherScreen extends Screen {
    final InteractionHand hand; final CompoundTag tag;
    public FinisherScreen(InteractionHand hand, CompoundTag tag) { super(Component.literal("Набор отделочника")); this.hand = hand; this.tag = tag.copy(); }

    public static void open(InteractionHand hand, CompoundTag tag) { net.minecraft.client.Minecraft.getInstance().setScreen(new FinisherScreen(hand, tag)); }

    @Override protected void init() {
        Finisher.defaults(tag);
        int cx = width / 2, y = 30;
        addRenderableWidget(CycleButton.<Integer>builder(i -> Component.literal(Finisher.MODES[i]))
                .withValues(0, 1, 2).withInitialValue(tag.getInt("mode"))
                .create(cx - 155, y, 310, 20, Component.literal("Режим"), (b, v) -> tag.putInt("mode", v)));
        y += 28;
        String[][] place = {{"plinth", "Плинтус (и угловой)"}, {"cornice", "Карниз"}, {"outlet", "Розетки"}, {"switch", "Выключатели у дверей"}, {"pipe", "Трубы в углах"}, {"decal", "Следы времени"}};
        for (int i = 0; i < place.length; i++) toggle(place[i][0], place[i][1], cx - 155 + (i % 2) * 160, y + (i / 2) * 22);
        y += 3 * 22;
        toggle("sameFloor", "Только тот же пол", cx - 155, y);
        toggle("doorways", "Не выходить за проёмы", cx + 5, y);
        y += 24;
        slider("density", "Следы", cx - 155, y, 0.0f, 0.4f, 150, false);
        slider("outletChance", "Розетки", cx + 5, y, 0.0f, 0.3f, 150, false);
        y += 22;
        slider("pipeChance", "Трубы в углах", cx - 155, y, 0.0f, 1.0f, 150, false);
        slider("maxCells", "Размер комнаты", cx + 5, y, 20, 2500, 150, true);
        y += 22;
        slider("radius", "Радиус (состарить/убрать)", cx - 155, y, 1, 16, 310, true);
        y += 26;
        for (int i = 0; i < Finisher.KINDS.length; i++) {
            final int bit = i;
            int x = cx - 155 + (i % 2) * 160, yy = y + (i / 2) * 22;
            addRenderableWidget(CycleButton.onOffBuilder((tag.getInt("kinds") >> i & 1) == 1)
                    .create(x, yy, 150, 20, Component.literal(Finisher.KINDS[i]), (b, v) -> tag.putInt("kinds", v ? tag.getInt("kinds") | 1 << bit : tag.getInt("kinds") & ~(1 << bit))));
        }
        addRenderableWidget(Button.builder(Component.literal("Готово"), b -> onClose()).bounds(cx - 100, height - 28, 200, 20).build());
    }

    void toggle(String key, String name, int x, int y) {
        addRenderableWidget(CycleButton.onOffBuilder(tag.getBoolean(key)).create(x, y, 150, 20, Component.literal(name), (b, v) -> tag.putBoolean(key, v)));
    }

    void slider(String key, String name, int x, int y, float lo, float hi, int w, boolean integer) {
        float cur = integer ? tag.getInt(key) : tag.getFloat(key);
        addRenderableWidget(new AbstractSliderButton(x, y, w, 20, Component.empty(), (cur - lo) / (hi - lo)) {
            { updateMessage(); }
            float val() { return (float) (lo + value * (hi - lo)); }
            @Override protected void updateMessage() {
                setMessage(Component.literal(name + ": " + (integer ? String.valueOf(Math.round(val())) : Math.round(val() * 100) + "%")));
            }
            @Override protected void applyValue() { if (integer) tag.putInt(key, Math.round(val())); else tag.putFloat(key, val()); }
        });
    }

    @Override public void render(GuiGraphics g, int mx, int my, float pt) {
        renderBackground(g);
        g.drawCenteredString(font, title, width / 2, 10, 0xFFFFFF);
        g.drawString(font, "Что ставить / что убирать:", width / 2 - 155, 50, 0xAAAAAA);
        super.render(g, mx, my, pt);
    }

    @Override public void onClose() {
        Reg.NET.sendToServer(new Reg.SetTag(hand == InteractionHand.MAIN_HAND, tag));
        if (minecraft.player != null) minecraft.player.getItemInHand(hand).setTag(tag.copy());
        super.onClose();
    }
}
