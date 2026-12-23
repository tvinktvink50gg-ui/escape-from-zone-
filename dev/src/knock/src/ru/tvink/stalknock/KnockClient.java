package ru.tvink.stalknock;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import net.minecraftforge.client.event.MovementInputUpdateEvent;
import net.minecraftforge.client.event.RegisterGuiOverlaysEvent;
import net.minecraftforge.client.gui.overlay.ForgeGui;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import team.creative.playerrevive.PlayerRevive;
import team.creative.playerrevive.api.IBleeding;
import team.creative.playerrevive.packet.GiveUpPacket;
import team.creative.playerrevive.server.PlayerReviveServer;

/** Раненый у себя на экране: красные края вместо размытия, сколько осталось, сам достаёт пистолет, сдаться — держать пробел */
final class KnockClient {
    private KnockClient() {}
    static final int GIVE_UP = 50;                                                // тиков держать
    static int downTicks, hold, maxLeft = 1200; static float show;

    static void init() {
        FMLJavaModLoadingContext.get().getModEventBus().addListener((RegisterGuiOverlaysEvent e) -> e.registerBelowAll("knock", KnockClient::draw));
        MinecraftForge.EVENT_BUS.addListener(KnockClient::tick); MinecraftForge.EVENT_BUS.addListener(KnockClient::input);
    }
    static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return;
        Minecraft mc = Minecraft.getInstance(); LocalPlayer p = mc.player;
        if (p == null) { downTicks = 0; return; }
        boolean d = StalKnock.down(p); show += ((d ? 1 : 0) - show) * 0.12f;
        if (!d) { downTicks = hold = 0; return; }
        StalKnock.rules();
        if (downTicks++ == 0) maxLeft = Math.max(1, PlayerReviveServer.getBleeding(p).timeLeft());
        if (downTicks == 14 && !StalKnock.pistol(p.getMainHandItem())) for (int i = 0; i < 9; i++) if (StalKnock.pistol(p.getInventory().getItem(i))) { p.getInventory().selected = i; break; }   // упал — рука тянется к кобуре
        if (mc.screen == null && mc.options.keyJump.isDown()) { if (++hold == GIVE_UP) PlayerRevive.NETWORK.sendToServer(new GiveUpPacket()); } else hold = 0;
    }
    static void input(MovementInputUpdateEvent e) { if (e.getEntity() instanceof LocalPlayer p && StalKnock.down(p)) e.getInput().jumping = false; }

    static void draw(ForgeGui gui, GuiGraphics g, float pt, int w, int h) {
        Minecraft mc = Minecraft.getInstance(); LocalPlayer p = mc.player;
        if (p == null || show < 0.02f || mc.options.hideGui) return;
        float beat = 0.5f + 0.5f * Mth.sin((p.tickCount + pt) * 0.22f); int a = (int) (show * (120 + 45 * beat)), c = a << 24 | 0x5A0606, z = 0x5A0606;
        int bw = w / 5, bh = h / 4;                                                 // края темнеют красным, середина чистая
        g.fillGradient(0, 0, w, bh, c, z); g.fillGradient(0, h - bh, w, h, z, c); side(g, 0, bw, h, c, true); side(g, w - bw, bw, h, c, false);
        if (!StalKnock.down(p) || mc.screen != null) return;
        IBleeding b = PlayerReviveServer.getBleeding(p); int s = Math.max(0, b.timeLeft() / 20), x = w / 2, y = h / 2 + 46; Font f = mc.font;
        text(g, f, "ТЫ РАНЕН · " + s / 60 + ":" + (s % 60 < 10 ? "0" : "") + s % 60, x, y, s < 15 ? 0xFFFF6A55 : 0xFFE8E2D6);
        g.fill(x - 61, y + 12, x + 61, y + 16, 0xB0101010); g.fill(x - 60, y + 13, x - 60 + (int) (120f * Mth.clamp((float) b.timeLeft() / maxLeft, 0, 1)), y + 15, 0xFFC23B2C);
        float pr = b.getProgress() / PlayerRevive.CONFIG.revive.requiredReviveProgress;
        if (pr > 0.001f) { g.fill(x - 60, y + 13, x - 60 + (int) (120 * Math.min(1, pr)), y + 15, 0xFF7DBE6A); text(g, f, "Тебя поднимают", x, y + 21, 0xFF9FD18C); return; }
        boolean gun = StalKnock.pistol(p.getMainHandItem());
        text(g, f, gun ? "Отстреливайся" : "Лёжа стреляет только пистолет", x, y + 21, gun ? 0xFFD2A94E : 0xFF9A9A92);
        text(g, f, "Держи пробел — сдаться", x, y + 32, 0xFF7E7E78);
        if (hold > 0) g.fill(x - 60, y + 43, x - 60 + 120 * Math.min(hold, GIVE_UP) / GIVE_UP, y + 44, 0xFFE8E2D6);
    }
    /** боковой край: полосами, от края к середине прозрачнее */
    static void side(GuiGraphics g, int x, int bw, int h, int c, boolean left) {
        int n = 24, a = c >>> 24;
        for (int i = 0; i < n; i++) { float k = 1 - (i + .5f) / n; int q = (int) (a * k * k) << 24 | c & 0xFFFFFF, x0 = x + (left ? i * bw / n : bw - (i + 1) * bw / n), x1 = x + (left ? (i + 1) * bw / n : bw - i * bw / n); g.fill(x0, 0, x1, h, q); }
    }
    static void text(GuiGraphics g, Font f, String s, int x, int y, int c) { g.drawCenteredString(f, Component.literal(s), x, y, c); }
}
