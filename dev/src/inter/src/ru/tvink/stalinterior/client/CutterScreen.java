package ru.tvink.stalinterior.client;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.AbstractSliderButton;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.CycleButton;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import ru.tvink.stalinterior.Reg;
import ru.tvink.stalinterior.Tools;

/** Настройки стенореза: форма (панель / угол / столбик) и толщина. */
public class CutterScreen extends Screen {
    final InteractionHand hand; final CompoundTag tag;
    public CutterScreen(InteractionHand h, CompoundTag t) { super(Component.literal("Стенорез")); hand = h; tag = t.copy(); }
    public static void open(InteractionHand h, CompoundTag t) { net.minecraft.client.Minecraft.getInstance().setScreen(new CutterScreen(h, t)); }

    @Override protected void init() {
        if (!tag.contains("thick")) tag.putInt("thick", 4);
        int cx = width / 2, y = height / 2 - 40;
        addRenderableWidget(CycleButton.<Integer>builder(i -> Component.literal(Tools.WallCutter.SHAPES[i]))
                .withValues(0, 1, 2).withInitialValue(tag.getInt("shape") % 3)
                .create(cx - 100, y, 200, 20, Component.literal("Форма"), (b, v) -> tag.putInt("shape", v)));
        addRenderableWidget(new AbstractSliderButton(cx - 100, y + 26, 200, 20, Component.empty(), (tag.getInt("thick") - 1) / 14.0) {
            { updateMessage(); }
            int val() { return 1 + (int) Math.round(value * 14); }
            @Override protected void updateMessage() { setMessage(Component.literal("Толщина: " + val() + " px из 16")); }
            @Override protected void applyValue() { tag.putInt("thick", val()); }
        });
        addRenderableWidget(Button.builder(Component.literal("Готово"), b -> onClose()).bounds(cx - 100, y + 60, 200, 20).build());
    }

    @Override public void render(GuiGraphics g, int mx, int my, float pt) {
        renderBackground(g);
        g.drawCenteredString(font, title, width / 2, height / 2 - 60, 0xFFFFFF);
        g.drawCenteredString(font, "Угол и столбик ставятся в ту сторону, ближе к которой кликнул", width / 2, height / 2 + 48, 0xAAAAAA);
        super.render(g, mx, my, pt);
    }

    @Override public void onClose() {
        Reg.NET.sendToServer(new Reg.SetTag(hand == InteractionHand.MAIN_HAND, tag));
        if (minecraft.player != null) minecraft.player.getItemInHand(hand).setTag(tag.copy());
        super.onClose();
    }
}
