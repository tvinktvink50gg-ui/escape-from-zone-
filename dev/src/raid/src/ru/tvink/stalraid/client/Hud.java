package ru.tvink.stalraid.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.*;
import net.minecraftforge.client.gui.overlay.ForgeGui;

/** В рейде: заставка при входе, список выходов (клавиша N), отсчёт выхода, граница локации, итог. */
final class Hud {
    static int color(int st) { return switch (st) { case 0 -> Gui.DIM; case 2 -> Gui.RED; case 3 -> Gui.AMBER; default -> Gui.GREEN; }; }
    static String state(CompoundTag e) { return switch (e.getString("type")) { case "pay" -> "платный: " + money(e.getInt("param")); case "crate" -> "оранжевый дым, вскрывать долго"; case "chance" -> e.getInt("st") == 1 ? "открыт, зелёный дым" : "сегодня закрыт"; case "switch" -> e.getInt("st") == 1 ? "питание есть" : "нужно включить питание"; default -> "открыт"; }; }
    static String money(int v) { return String.format("%,d", v).replace(',', ' ').replace('\u00a0', ' ') + " ₽"; }
    static int alpha(double a, int c) { return (Math.max(4, Math.min(255, (int) (a * 255))) << 24) | (c & 0xFFFFFF); }

    /** полоса выброса: сколько осталось, укрылся ли, куда бежать */
    static void blow(GuiGraphics g, CompoundTag b, int W, long now) {
        Minecraft mc = Minecraft.getInstance(); int ph = b.getInt("phase"), e = b.getInt("e"), left = Math.max(0, b.getInt("left") - (int) ((now - ClientData.blowAt) / 50)); double pulse = .5 + .5 * Math.sin(now / (ph == 2 ? 170.0 : 420.0)); for (int i = 0; i < 48; i++) { int a = (int) ((ph == 2 ? 120 + 40 * pulse : 55) * (1 - i / 48.0)) << 24 | 0x1A0004; g.fill(0, i, W, i + 1, a); g.fill(0, g.guiHeight() - i - 1, W, g.guiHeight() - i, a); g.fill(i, 0, i + 1, g.guiHeight(), a); g.fill(W - i - 1, 0, W - i, g.guiHeight(), a); } int w = 210, x = W / 2 - w / 2, y = 34, c = e == 0 ? Gui.GREEN : e == 1 ? Gui.AMBER : Gui.RED;
        g.fill(x, y, x + w, y + 38, 0xD0101415); g.fill(x, y, x + 2, y + 38, alpha(.55 + .45 * pulse, ph == 2 ? Gui.RED : Gui.AMBER)); Gui.text(g, ph == 2 ? "Выброс" : "Приближается выброс", x + 10, y + 6, Gui.TEXT, Gui.BOLD); String t = Gui.time(left); Gui.text(g, t, x + w - 9 - Gui.w(t, Gui.BOLD), y + 6, ph == 2 ? Gui.RED : Gui.AMBER, Gui.BOLD);
        String s = e == 0 ? "Ты в укрытии" : e == 1 ? "Отойди от проёма вглубь" : ph == 2 ? "Ты под открытым небом!" : "Нужна крыша над головой"; Gui.text(g, s, x + 10, y + 18, c, Gui.UI); if (e > 0 && b.contains("p")) { BlockPos p = BlockPos.of(b.getLong("p")); String d = "укрытие " + (int) Math.sqrt(p.distSqr(mc.player.blockPosition())) + " м " + dir(mc, p); Gui.text(g, d, x + w - 9 - Gui.w(d, Gui.UI), y + 18, Gui.TEXT, Gui.UI); }
        double k = left / (ph == 2 ? 900.0 : 1500.0); g.fill(x + 10, y + 31, x + w - 9, y + 33, 0xFF2B3133); g.fill(x + 10, y + 31, x + 10 + (int) ((w - 19) * Math.min(1, k)), y + 33, ph == 2 ? Gui.RED : Gui.AMBER);
    }
    /** метка ближайшей крыши, пока игрок под небом */
    static void world(com.mojang.blaze3d.vertex.PoseStack ps, net.minecraft.client.Camera cam) {
        CompoundTag b = ClientData.blow; if (b == null || !b.contains("p") || System.currentTimeMillis() - ClientData.blowAt > 2500) return; var c = cam.getPosition(); ps.pushPose(); ps.translate(-c.x, -c.y, -c.z); com.mojang.blaze3d.systems.RenderSystem.disableDepthTest(); var bs = Minecraft.getInstance().renderBuffers().bufferSource(); Tool.name(ps, cam, bs, net.minecraft.world.phys.Vec3.atCenterOf(BlockPos.of(b.getLong("p"))).add(0, 1.2, 0), "▼ Укрытие", 0xFFFFD27A); bs.endBatch(); com.mojang.blaze3d.systems.RenderSystem.enableDepthTest(); ps.popPose();
    }

    static void render(ForgeGui gui, GuiGraphics g, float pt, int W, int H) {
        Minecraft mc = Minecraft.getInstance(); if (mc.player == null || mc.options.hideGui) return; long now = System.currentTimeMillis(); CompoundTag r = ClientData.raid; Tool.hud(g, W, H); Boards.hud(g, W, H);
        if (r != null) {
            long e = now - ClientData.enterAt; if (e < 6500) { double b = 1 - Math.max(0, Math.min(1, (e - 700) / 1600.0)); if (b > .01) g.fill(0, 0, W, H, alpha(b, 0)); double a = e < 5200 ? Math.min(1, e / 500.0) : 1 - (e - 5200) / 1300.0; if (a > .03) { g.fill(0, (int) (H * .36) - 10, W, (int) (H * .36) + 44, alpha(a * .55, 0x0B0D0E)); g.pose().pushPose(); g.pose().translate(W / 2f, H * .36f, 0); g.pose().scale(2, 2, 1); Gui.mid(g, r.getString("loc"), 0, 0, alpha(a, Gui.TEXT), Gui.BIG); g.pose().popPose(); Gui.mid(g, (r.getBoolean("pvp") ? "ПвП" : "ПвЕ") + " · " + Gui.time(ClientData.leftTicks()) + " до конца", W / 2, (int) (H * .36) + 28, alpha(a, r.getBoolean("pvp") ? Gui.RED : Gui.GREEN), Gui.BOLD); } }
            if (now < ClientData.listUntil && mc.screen == null) list(g, r, W, H, Math.min(1, (ClientData.listUntil - now) / 400.0));
            if (ClientData.blow != null && now - ClientData.blowAt < 2500) blow(g, ClientData.blow, W, now);
            if (ClientData.out != null) { g.fill(0, 0, W, H, alpha(.10 + .06 * Math.sin(now / 140.0), Gui.RED)); int s = ClientData.out.getInt("s"); g.fill(W / 2 - 150, H / 4 - 7, W / 2 + 150, H / 4 + 29, 0xC0101415); Gui.mid(g, "Ты уходишь с локации", W / 2, H / 4, Gui.RED, Gui.BIG); Gui.mid(g, s > 0 ? "Вернись: снайперы откроют огонь через " + s : "Снайперы стреляют. Вернись", W / 2, H / 4 + 16, Gui.TEXT, Gui.UI); }
            CompoundTag h = ClientData.hold; if (h != null && now - ClientData.holdAt < 1500) hold(g, h, W, H, now);
        }
        CompoundTag e = ClientData.end; if (e != null && !(mc.screen instanceof net.minecraft.client.gui.screens.DeathScreen)) { long t = now - ClientData.endAt; if (t > 7000) ClientData.end = null; else { double a = t < 6000 ? 1 : 1 - (t - 6000) / 1000.0, b = t < 900 ? 1 - t / 1800.0 : Math.max(0, .5 - (t - 900) / 2400.0); if (b > .01) g.fill(0, 0, W, H, alpha(b, 0)); if (a > .03) { int c = e.getBoolean("ok") ? Gui.GREEN : Gui.RED; g.fill(0, H / 3 - 14, W, H / 3 + 40, alpha(a * .6, 0x0B0D0E)); g.pose().pushPose(); g.pose().translate(W / 2f, H / 3f - 4, 0); g.pose().scale(1.6f, 1.6f, 1); Gui.mid(g, e.getString("title"), 0, 0, alpha(a, c), Gui.BIG); g.pose().popPose(); Gui.mid(g, e.getString("text"), W / 2, H / 3 + 22, alpha(a, Gui.TEXT), Gui.UI); } } }
    }
    static void list(GuiGraphics g, CompoundTag r, int W, int H, double a) {
        Minecraft mc = Minecraft.getInstance(); ListTag l = r.getList("exits", 10); if (ClientData.mark != null) { l = l.copy(); CompoundTag q = ClientData.mark.copy(); q.putInt("st", 3); q.putString("type", "crate"); l.add(q); } int w = 190, x = W - w - 8, y = 30, h = 30 + l.size() * 24; g.fill(x, y, x + w, y + h, alpha(a * .82, 0x101415)); g.fill(x, y, x + 2, y + h, alpha(a, Gui.AMBER)); Gui.text(g, "Выходы", x + 9, y + 7, alpha(a, Gui.TEXT), Gui.BOLD); String t = Gui.time(ClientData.leftTicks()); Gui.text(g, t, x + w - 8 - Gui.w(t, Gui.BOLD), y + 7, alpha(a, ClientData.leftTicks() < 6000 ? Gui.RED : Gui.AMBER), Gui.BOLD); y += 23;
        for (Tag q : l) { CompoundTag e = (CompoundTag) q; BlockPos p = BlockPos.of(e.getLong("p")); int d = (int) Math.sqrt(p.distSqr(mc.player.blockPosition())); Gui.text(g, e.getString("name"), x + 9, y, alpha(a, Gui.TEXT), Gui.UI); String s = d + " м " + dir(mc, p); Gui.text(g, s, x + w - 8 - Gui.w(s, Gui.UI), y, alpha(a, Gui.DIM), Gui.UI); Gui.text(g, state(e), x + 9, y + 10, alpha(a, color(e.getInt("st"))), Gui.UI); y += 24; }
    }
    static final String[] SIDE = {"Ю", "ЮЗ", "З", "СЗ", "С", "СВ", "В", "ЮВ"};
    static String dir(Minecraft mc, BlockPos p) { double a = Math.toDegrees(Math.atan2(-(p.getX() - mc.player.getX()), p.getZ() - mc.player.getZ())); return SIDE[(int) Math.floor(((a + 360 + 22.5) % 360) / 45)]; }
    static void hold(GuiGraphics g, CompoundTag h, int W, int H, long now) {
        int w = 190, x = W / 2 - w / 2, y = H / 2 + 34; String why = h.getString("why"); g.fill(x, y, x + w, y + 30, 0xD0101415); if (!why.isEmpty()) { g.fill(x, y, x + 2, y + 30, Gui.RED); Gui.mid(g, h.getString("name"), W / 2, y + 5, Gui.TEXT, Gui.BOLD); Gui.mid(g, why, W / 2, y + 17, Gui.RED, Gui.UI); return; }
        double t = Math.min(h.getInt("max"), h.getInt("t") + (now - ClientData.holdAt) / 50.0), k = t / h.getInt("max"); g.fill(x, y, x + 2, y + 30, Gui.GREEN); Gui.mid(g, h.getString("name"), W / 2, y + 4, Gui.TEXT, Gui.BOLD); String s = h.getString("note").isEmpty() ? String.format(java.util.Locale.ROOT, "%.1f", (h.getInt("max") - t) / 20) : h.getString("note") + " · " + String.format(java.util.Locale.ROOT, "%.1f", (h.getInt("max") - t) / 20); Gui.mid(g, s, W / 2, y + 15, Gui.GREEN, Gui.UI); g.fill(x + 8, y + 26, x + w - 8, y + 28, 0xFF2B3133); g.fill(x + 8, y + 26, x + 8 + (int) ((w - 16) * k), y + 28, Gui.GREEN);
    }
}
