package ru.stalker.stalinv;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraftforge.client.event.ComputeFovModifierEvent;
import net.minecraftforge.client.event.MovementInputUpdateEvent;
import net.minecraftforge.client.gui.overlay.ForgeGui;

/** Груз на клиенте: гиря с килограммами на экране, запрет бега при перегрузе, обзор не сужается от медленного шага */
final class CarryHud {
    private CarryHud() {}
    private static float shown;

    static void draw(ForgeGui gui, GuiGraphics g, float pt, int w, int h) {
        Minecraft mc = Minecraft.getInstance(); LocalPlayer p = mc.player;
        if (p == null || mc.options.hideGui || p.isCreative() || p.isSpectator() || !Carry.on) return;
        Carry.Load l = Carry.mine; double pen = Carry.penalty(l.kg(), l.bonus()), max = Carry.max(l.bonus());
        shown += ((pen > 0.02 ? 1 : 0) - shown) * 0.1f;
        if (shown < 0.03f) return;
        int a = (int) (shown * 255) << 24, c = l.kg() > max ? 0xE05A4C : pen > 0.14 ? 0xE0A340 : 0xC9CCC4;
        if (l.kg() > max && (mc.level.getGameTime() / 8 & 1) == 0) c = 0xFF8A7A;                       // перегруз — мигает
        int x = 8, y = h - 38;                                       // между чатом и полосой здоровья
        weight(g, x, y, c | a);
        String s = Weights.fmt(l.kg()) + " / " + Math.round(max) + " кг";
        g.drawString(mc.font, s, x + 14, y + 2, c | a, true);
        int bw = 60, fill = (int) (bw * Mth.clamp(l.kg() / max, 0, 1)), fr = (int) (bw * Carry.free(l.bonus()) / max);
        g.fill(x + 14, y + 12, x + 14 + bw, y + 13, 0x202020 | (int) (shown * 150) << 24); g.fill(x + 14, y + 12, x + 14 + fill, y + 13, c | a); g.fill(x + 14 + fr, y + 11, x + 15 + fr, y + 14, 0xFFFFFF | (int) (shown * 120) << 24);
    }
    /** гиря 10×12 */
    static void weight(GuiGraphics g, int x, int y, int c) {
        g.fill(x + 3, y, x + 8, y + 1, c); g.fill(x + 2, y + 1, x + 4, y + 4, c); g.fill(x + 7, y + 1, x + 9, y + 4, c);
        g.fill(x + 3, y + 4, x + 8, y + 5, c); g.fill(x + 1, y + 5, x + 10, y + 11, c); g.fill(x + 2, y + 11, x + 9, y + 12, c);
    }
    static void input(MovementInputUpdateEvent e) {
        if (!(e.getEntity() instanceof LocalPlayer p) || Carry.over(p) <= 0 || p.isPassenger()) return;
        e.getInput().forwardImpulse = Math.min(e.getInput().forwardImpulse, 0.79f);                    // меньше 0,8 — игра не даёт начать бег
        if (p.isSprinting()) p.setSprinting(false);
    }
    static void fov(ComputeFovModifierEvent e) {
        var at = e.getPlayer().getAttribute(Attributes.MOVEMENT_SPEED); AttributeModifier m = at == null ? null : at.getModifier(StalInv.WEIGHT_MOD);
        if (m == null || m.getAmount() <= -0.99) return;
        float ws = e.getPlayer().getAbilities().getWalkingSpeed(); if (ws <= 0) return;
        double s = at.getValue(), s0 = s / (1 + m.getAmount());
        e.setNewFovModifier((float) (e.getNewFovModifier() * (s0 / ws + 1) / (s / ws + 1)));
    }
}
