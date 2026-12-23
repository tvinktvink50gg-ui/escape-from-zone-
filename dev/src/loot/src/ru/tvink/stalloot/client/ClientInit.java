package ru.tvink.stalloot.client;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.client.event.*;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.*;
import ru.tvink.stalloot.*;

public final class ClientInit {
    public static void init(IEventBus b) {
        b.addListener((EntityRenderersEvent.RegisterRenderers e) -> { e.registerEntityRenderer(LootMod.LOOSE.get(), LooseRenderer::new); e.registerBlockEntityRenderer(LootMod.BE.get(), LootBoxRenderer::new); });
        b.addListener((ModelEvent.RegisterAdditional e) -> LootMod.BOXES.forEach((id, j) -> j.getAsJsonArray("parts").forEach(p -> e.register(new ResourceLocation(LootMod.ID, "box/" + id + "_" + p.getAsJsonObject().get("name").getAsString())))));
        b.addListener((ModelEvent.RegisterAdditional e) -> { e.register(LockClient.PAD); e.register(LockClient.READER); }); b.addListener((RegisterGuiOverlaysEvent e) -> { e.registerAboveAll("loot", LooseRenderer::hud); e.registerAboveAll("locks", LockClient::hud); }); MinecraftForge.EVENT_BUS.register(LockClient.class); MinecraftForge.EVENT_BUS.register(ClientInit.class);
    }
    static boolean tool() { Player p = Minecraft.getInstance().player; return p != null && p.isCreative() && p.getMainHandItem().is(LootMod.TOOL.get()); }
    @SubscribeEvent public static void scroll(InputEvent.MouseScrollingEvent e) { Minecraft mc = Minecraft.getInstance(); if (mc.screen != null || !tool() && !LockClient.tool()) return; boolean s = mc.player.isShiftKeyDown(), c = net.minecraft.client.gui.screens.Screen.hasControlDown(); if (!s && !c) return; CompoundTag t = new CompoundTag(); int d = e.getScrollDelta() > 0 ? 1 : -1; t.putInt("d", c ? d * 10 : -d); if (LockClient.tool()) { t.putInt("d", -d); Net.send("lock", t); } else Net.send(c ? "chance" : "cat", t); e.setCanceled(true); }
    public static void on(String a, CompoundTag t) { Minecraft mc = Minecraft.getInstance(); switch (a) { case "locks" -> LockClient.on(t); case "turn" -> LockClient.turn(t); case "rooms" -> { if (mc.screen instanceof RoomScreen s) s.data(t); else if (t.getBoolean("open")) mc.setScreen(new RoomScreen(t)); } } if (!a.equals("barter")) return; if (mc.screen instanceof BarterScreen s) s.data(t); else if (t.getBoolean("open")) mc.setScreen(new BarterScreen(t)); }
}
