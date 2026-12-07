package ru.tvink.stalbubble.client;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import ru.tvink.stalbubble.BubbleBE;
import ru.tvink.stalbubble.StalBubble;

/** Выбор точки, куда переносит пузырь. */
public class BubbleScreen extends Screen {
    final BubbleBE be;
    EditBox x, y, z;
    public BubbleScreen(BubbleBE be) { super(Component.literal("Гравитационный пузырь")); this.be = be; }

    @Override protected void init() {
        int cx = width / 2, cy = height / 2;
        BlockPos t = be.target() != null ? be.target() : minecraft.player.blockPosition();
        x = box(cx - 95, cy - 20, t.getX(), "X"); y = box(cx - 30, cy - 20, t.getY(), "Y"); z = box(cx + 35, cy - 20, t.getZ(), "Z");
        addRenderableWidget(Button.builder(Component.literal("Моя позиция"), b -> {
            BlockPos p = minecraft.player.blockPosition(); x.setValue("" + p.getX()); y.setValue("" + p.getY()); z.setValue("" + p.getZ());
        }).bounds(cx - 95, cy + 6, 190, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Сохранить"), b -> send(true)).bounds(cx - 95, cy + 30, 92, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Сбросить"), b -> send(false)).bounds(cx + 3, cy + 30, 92, 20).build());
    }

    EditBox box(int px, int py, int v, String hint) {
        EditBox b = new EditBox(font, px, py, 60, 20, Component.literal(hint));
        b.setValue("" + v); b.setFilter(s -> s.matches("-?\\d{0,8}")); addRenderableWidget(b); return b;
    }

    void send(boolean has) {
        try {
            BlockPos to = has ? new BlockPos(Integer.parseInt(x.getValue()), Integer.parseInt(y.getValue()), Integer.parseInt(z.getValue())) : BlockPos.ZERO;
            StalBubble.NET.sendToServer(new StalBubble.SetTarget(be.getBlockPos(), has, to));
            onClose();
        } catch (NumberFormatException ignored) {}
    }

    @Override public void render(GuiGraphics g, int mx, int my, float pt) {
        renderBackground(g);
        g.drawCenteredString(font, title, width / 2, height / 2 - 56, 0xC8E6FF);
        g.drawCenteredString(font, be.target() != null ? "Сейчас ведёт в " + be.target().toShortString() : "Цель не задана — пузырь не переносит",
                width / 2, height / 2 - 40, 0xA0A0A0);
        g.drawString(font, "X", width / 2 - 95, height / 2 - 30, 0x808080); g.drawString(font, "Y", width / 2 - 30, height / 2 - 30, 0x808080);
        g.drawString(font, "Z", width / 2 + 35, height / 2 - 30, 0x808080);
        super.render(g, mx, my, pt);
    }
    @Override public boolean isPauseScreen() { return false; }
}
