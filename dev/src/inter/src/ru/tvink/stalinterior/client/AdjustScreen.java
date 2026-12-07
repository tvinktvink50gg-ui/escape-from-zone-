package ru.tvink.stalinterior.client;

import com.mojang.blaze3d.platform.Lighting;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.block.state.BlockState;
import ru.tvink.stalinterior.Adjust;
import ru.tvink.stalinterior.MimicBE;
import ru.tvink.stalinterior.Reg;

import java.util.ArrayList;
import java.util.List;

/** Окно точной установки: 3D-превью, сдвиг по пикселю относительно взгляда, поворот, высота. Мир виден за окном. */
public class AdjustScreen extends Screen {
    int id;
    static final int[] STEPS = {1, 2, 4, 8};
    int step = 1, hIdx = 0;
    float yaw = 30, pitch = 25;
    boolean dragging, sent;
    int px0, py0, pw = 170, ph = 130;

    AdjustScreen(int id) { super(Component.literal("Точная установка")); this.id = id; }

    public static void open(int id) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.screen instanceof AdjustScreen a) { a.id = id; return; }
        mc.setScreen(new AdjustScreen(id));
    }
    ru.tvink.stalinterior.DecorEntity ent() { return minecraft.level != null && minecraft.level.getEntity(id) instanceof ru.tvink.stalinterior.DecorEntity d ? d : null; }

    @Override public boolean isPauseScreen() { return false; }

    Direction fwd() { return Direction.fromYRot(minecraft.player == null ? 0 : minecraft.player.getYRot()); }
    void send(int op, int a) { Reg.NET.sendToServer(new Adjust.Op(op, a)); }
    void move(Direction d) { send(0, (d.get3DDataValue() << 4) | STEPS[step]); }

    @Override protected void init() {
        px0 = width - pw - 10; py0 = 22;
        int x = px0, y = py0 + ph + 8, w3 = (pw - 4) / 3;
        addRenderableWidget(Button.builder(Component.literal("◀ Влево"), b -> move(fwd().getCounterClockWise())).bounds(x, y, w3, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Дальше ▲"), b -> move(fwd())).bounds(x + w3 + 2, y, w3, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Вправо ▶"), b -> move(fwd().getClockWise())).bounds(x + 2 * (w3 + 2), y, w3, 20).build());
        y += 22;
        addRenderableWidget(Button.builder(Component.literal("Ниже"), b -> move(Direction.DOWN)).bounds(x, y, w3, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Ближе ▼"), b -> move(fwd().getOpposite())).bounds(x + w3 + 2, y, w3, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Выше"), b -> move(Direction.UP)).bounds(x + 2 * (w3 + 2), y, w3, 20).build());
        y += 26;
        int w2 = (pw - 2) / 2;
        addRenderableWidget(Button.builder(stepTxt(), b -> { step = (step + 1) % STEPS.length; b.setMessage(stepTxt()); }).bounds(x, y, w2, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Повернуть ⟳"), b -> send(1, 0)).bounds(x + w2 + 2, y, w2, 20).build());
        y += 22;
        addRenderableWidget(Button.builder(hTxt(), b -> { hIdx = (hIdx + 1) % Adjust.SY.length; b.setMessage(hTxt()); send(2, hIdx); }).bounds(x, y, pw, 20).build());
        y += 26;
        addRenderableWidget(Button.builder(Component.literal("§aГотово"), b -> done()).bounds(x, y, w2, 20).build());
        addRenderableWidget(Button.builder(Component.literal("§cОтмена"), b -> { sent = true; send(4, 0); minecraft.setScreen(null); }).bounds(x + w2 + 2, y, w2, 20).build());
    }

    Component stepTxt() { return Component.literal("Шаг: " + STEPS[step] + " px"); }
    Component hTxt() { return Component.literal("Высота: " + Adjust.SY_NAMES[hIdx]); }
    void done() { sent = true; send(3, 0); minecraft.setScreen(null); }

    @Override public void onClose() { if (!sent) { sent = true; send(3, 0); } super.onClose(); }
    @Override public void removed() { if (!sent) { sent = true; send(3, 0); } }

    @Override public boolean keyPressed(int k, int sc, int mod) {
        switch (k) {
            case 87, 265 -> { move(fwd()); return true; }
            case 83, 264 -> { move(fwd().getOpposite()); return true; }
            case 65, 263 -> { move(fwd().getCounterClockWise()); return true; }
            case 68, 262 -> { move(fwd().getClockWise()); return true; }
            case 69, 266 -> { move(Direction.UP); return true; }
            case 81, 267 -> { move(Direction.DOWN); return true; }
            case 82 -> { send(1, 0); return true; }
            case 257, 335 -> { done(); return true; }
            case 261, 259 -> { sent = true; send(4, 0); minecraft.setScreen(null); return true; }
            default -> { return super.keyPressed(k, sc, mod); }
        }
    }

    boolean inPreview(double mx, double my) { return mx >= px0 && mx < px0 + pw && my >= py0 && my < py0 + ph; }
    @Override public boolean mouseClicked(double mx, double my, int b) { if (inPreview(mx, my)) { dragging = true; return true; } return super.mouseClicked(mx, my, b); }
    @Override public boolean mouseReleased(double mx, double my, int b) { dragging = false; return super.mouseReleased(mx, my, b); }
    @Override public boolean mouseDragged(double mx, double my, int b, double dx, double dy) {
        if (dragging) { yaw += (float) dx * 1.5f; pitch = Math.max(-80, Math.min(80, pitch + (float) dy * 1.5f)); return true; }
        return super.mouseDragged(mx, my, b, dx, dy);
    }

    @Override public void renderBackground(GuiGraphics g) {
        g.fill(px0 - 6, 6, width - 4, height - 6, 0xB0101010);
    }

    @Override public void render(GuiGraphics g, int mx, int my, float pt) {
        renderBackground(g);
        g.drawCenteredString(font, title, px0 + pw / 2, 10, 0xFFD27F);
        g.fill(px0, py0, px0 + pw, py0 + ph, 0xFF1C1C1C);
        renderPreview(g);
        int[] o = offset();
        g.drawString(font, "Позиция в клетке: " + o[0] + ", " + o[1] + ", " + o[2] + " px", px0 + 3, py0 + ph - 10, 0xAAAAAA);
        super.render(g, mx, my, pt);
        int y = height - 56;
        g.drawString(font, "WASD/стрелки — двигать, Q/E — вниз/вверх", px0, y, 0x888888);
        g.drawString(font, "R — повернуть, Enter — готово", px0, y + 10, 0x888888);
        g.drawString(font, "Del — отмена, тяни превью мышью", px0, y + 20, 0x888888);
        g.drawString(font, "Потом: удар — сломать, Shift+ПКМ — это окно", px0, y + 30, 0x888888);
    }

    int[] offset() {
        var e = ent(); if (e == null) return new int[3];
        return new int[]{px(e.getX()), px(e.getY()), px(e.getZ())};
    }
    static int px(double v) { return (int) Math.round((v - Math.floor(v + 1e-6)) * 16) % 16; }

    void renderPreview(GuiGraphics g) {
        var e = ent(); if (e == null) return;
        var bb = e.getBoundingBox();
        float size = (float) Math.max(1.2, Math.max(bb.getYsize(), Math.max(bb.getXsize(), bb.getZsize())) * 1.25);
        float s = (ph - 14) / size;
        g.enableScissor(px0, py0, px0 + pw, py0 + ph);
        var pose = g.pose();
        pose.pushPose();
        pose.translate(px0 + pw / 2f, py0 + ph / 2f, 200);
        pose.scale(s, -s, -s);
        pose.mulPose(Axis.XP.rotationDegrees(pitch));
        pose.mulPose(Axis.YP.rotationDegrees(yaw));
        var c = bb.getCenter();
        pose.translate(-(c.x - e.getX()), -(c.y - e.getY()), -(c.z - e.getZ()));
        Lighting.setupFor3DItems();
        DecorRenderer.drawOld(e, pose, g.bufferSource(), 0xF000F0);
        g.flush();
        pose.popPose();
        Lighting.setupForFlatItems();
        g.disableScissor();
    }
}
