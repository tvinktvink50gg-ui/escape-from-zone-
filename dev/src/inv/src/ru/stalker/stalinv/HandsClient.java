package ru.stalker.stalinv;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.event.InputEvent;
import net.minecraftforge.client.gui.overlay.ForgeGui;
import net.minecraftforge.event.TickEvent;

/** Клавиши 1–9 и колесо: что нельзя держать, то не выбирается, а сразу используется. */
final class HandsClient {
    private HandsClient() {}
    private static LocalPlayer me() { Minecraft mc = Minecraft.getInstance(); LocalPlayer p = mc.player; return p == null || mc.screen != null || Hands.free(p) || !ClientInit.serverHasMod() ? null : p; }
    static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return; LocalPlayer p = me(); if (p == null) return; Inventory v = p.getInventory(); var k = Minecraft.getInstance().options.keyHotbarSlots;
        for (int i = 0; i < 9; i++) { ItemStack t = v.getItem(i); if (Hands.hand(t)) continue; boolean hit = false; while (k[i].consumeClick()) hit = true; if (!hit) continue; if (Hands.quick(t)) StalInv.NET.sendToServer(new Hands.Use(i)); else p.displayClientMessage(Component.literal("В руки не взять"), true); }
        if (!Hands.hand(v.getSelected())) { int n = Hands.next(v, v.selected, 0); if (n >= 0) v.selected = n; }
    }
    static void wheel(InputEvent.MouseScrollingEvent e) {
        LocalPlayer p = me(); double d = e.getScrollDelta(); if (p == null || d == 0) return; Inventory v = p.getInventory(); int dir = d > 0 ? -1 : 1; if (Hands.hand(v.getItem(Math.floorMod(v.selected + dir, 9)))) return; int n = Hands.next(v, v.selected, dir); if (n >= 0) v.selected = n; e.setCanceled(true);
    }
    static void draw(ForgeGui gui, GuiGraphics g, float pt, int w, int h) {
        int all = Hands.all; if (all <= 0) return; float u = (System.currentTimeMillis() - Hands.since) / 50f / all; if (u >= 1.05f) { Hands.all = 0; return; } u = Mth.clamp(u, 0, 1); ItemStack t = Hands.item; var f = Minecraft.getInstance().font;
        int x = w / 2 - 50, y = h - 66; g.fill(x - 23, y - 10, x + 104, y + 10, 0xA0101315); g.renderItem(t, x - 20, y - 8); String n = f.plainSubstrByWidth(t.getHoverName().getString(), 98); g.drawString(f, n, x, y - 7, 0xFFD8D4C8, false); g.fill(x, y + 4, x + 100, y + 6, 0xFF2A2F31); g.fill(x, y + 4, x + Math.round(100 * u), y + 6, 0xFFD9A441);
    }
}
