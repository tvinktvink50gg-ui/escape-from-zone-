package ru.tvink.stalunder.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.AbstractSliderButton;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import ru.tvink.stalunder.StalUnder;
import ru.tvink.stalunder.StalUnder.EmitterBE;
import java.util.function.DoubleConsumer;
import java.util.function.DoubleFunction;

/** Окно настройки источника звука: какой звук, радиус слышимости, громкость, паузы между звуками, тон и его разброс. */
public class EmitterScreen extends Screen {
    final EmitterBE be; final CompoundTag orig; boolean cancel;
    EmitterScreen(EmitterBE be) { super(Component.literal("Источник звука")); this.be = be; orig = be.cfg(); }

    class Sl extends AbstractSliderButton {
        final double lo, hi; final String name; final DoubleConsumer set; final DoubleFunction<String> fmt;
        Sl(int x, int y, String name, double lo, double hi, double v, DoubleConsumer set, DoubleFunction<String> fmt) {
            super(x, y, 200, 20, Component.empty(), (v - lo) / (hi - lo)); this.lo = lo; this.hi = hi; this.name = name; this.set = set; this.fmt = fmt; updateMessage();
        }
        double val() { return lo + value * (hi - lo); }
        @Override protected void updateMessage() { setMessage(Component.literal(name + ": " + fmt.apply(val()))); }
        @Override protected void applyValue() { set.accept(val()); }
    }

    @Override protected void init() {
        int x = width / 2 - 100, y = height / 2 - 104; boolean loop = StalUnder.LOOP[be.snd];
        addRenderableWidget(Button.builder(Component.literal("<"), b -> setSnd(be.snd - 1)).bounds(x, y, 20, 20).build());
        addRenderableWidget(Button.builder(Component.literal(StalUnder.SND_RU[be.snd] + (loop ? " (непрерывно)" : "")), b -> test()).bounds(x + 22, y, 156, 20)
                .tooltip(net.minecraft.client.gui.components.Tooltip.create(Component.literal("Нажми, чтобы прослушать"))).build());
        addRenderableWidget(Button.builder(Component.literal(">"), b -> setSnd(be.snd + 1)).bounds(x + 180, y, 20, 20).build());
        y += 26;
        addRenderableWidget(new Sl(x, y, "Слышно на", 1, 96, be.radius, v -> be.radius = (float) Math.round(v), v -> Math.round(v) + " бл")); y += 22;
        addRenderableWidget(new Sl(x, y, "Громкость", 0, 1, be.volume, v -> be.volume = (float) v, v -> Math.round(v * 100) + "%")); y += 22;
        if (!loop) {
            addRenderableWidget(new Sl(x, y, "Пауза от", 0, 120, be.minD, v -> { be.minD = (float) (Math.round(v * 2) / 2.0); if (be.maxD < be.minD) be.maxD = be.minD; }, v -> sec(v))); y += 22;
            addRenderableWidget(new Sl(x, y, "Пауза до", 0, 300, be.maxD, v -> be.maxD = (float) Math.max(be.minD, Math.round(v * 2) / 2.0), v -> sec(v))); y += 22;
        }
        addRenderableWidget(new Sl(x, y, "Тон", .5, 2, be.pitch, v -> be.pitch = (float) (Math.round(v * 20) / 20.0), v -> Math.round(v * 100) + "%")); y += 22;
        addRenderableWidget(new Sl(x, y, "Разброс тона", 0, .5, be.pvar, v -> be.pvar = (float) (Math.round(v * 100) / 100.0), v -> "±" + Math.round(v * 100) + "%")); y += 26;
        addRenderableWidget(Button.builder(Component.literal(be.on ? "Включён" : "Выключен"), b -> { be.on = !be.on; b.setMessage(Component.literal(be.on ? "Включён" : "Выключен")); })
                .bounds(x, y, 98, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Как было"), b -> { be.readCfg(orig); rebuildWidgets(); }).bounds(x + 102, y, 98, 20).build()); y += 24;
        addRenderableWidget(Button.builder(Component.literal("Отмена"), b -> { cancel = true; be.readCfg(orig); onClose(); }).bounds(x, y, 98, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Готово"), b -> onClose()).bounds(x + 102, y, 98, 20).build());
    }
    static String sec(double v) { return (v == Math.floor(v) ? String.valueOf((int) v) : String.valueOf(v)) + " с"; }
    void setSnd(int i) {
        int n = StalUnder.SND.length; be.snd = ((i % n) + n) % n; float[] p = StalUnder.PRESET[be.snd];
        be.minD = p[0]; be.maxD = p[1]; be.radius = p[2]; be.volume = p[3]; rebuildWidgets();
    }
    void test() {
        Minecraft.getInstance().getSoundManager().play(SimpleSoundInstance.forUI(StalUnder.SEV.get(be.snd).get(), be.pitch, Math.max(.1f, be.volume)));
    }
    @Override public void onClose() {
        if (!cancel) StalUnder.NET.sendToServer(new StalUnder.SetMsg(be.getBlockPos(), be.cfg()));
        super.onClose();
    }
    @Override public boolean isPauseScreen() { return false; }
    @Override public void render(GuiGraphics g, int mx, int my, float pt) {
        renderBackground(g);
        g.drawCenteredString(font, title, width / 2, height / 2 - 122, 0xFFFFFF);
        g.drawCenteredString(font, Component.literal("Чем дальше от источника, тем тише; за радиусом — тишина"), width / 2, height / 2 + 118, 0xA0A0A0);
        super.render(g, mx, my, pt);
    }
}
