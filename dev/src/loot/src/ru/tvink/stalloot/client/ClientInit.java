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
        b.addListener((net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent e) -> e.enqueueWork(() -> { java.util.List<String> ids = new java.util.ArrayList<>(ru.tvink.stalloot.Parts.GUNS.keySet());   // какая пушка — номер модели
            ru.tvink.stalloot.Parts.ITEMS.values().forEach(i -> net.minecraft.client.renderer.item.ItemProperties.register(i.get(), new ResourceLocation(LootMod.ID, "gun"), (t, w, p, n) -> (ids.indexOf(ru.tvink.stalloot.GunPart.gun(t)) + 1) / 100f + .001f)); }));
        b.addListener(GateRenderer::shaders);
        Reach.pose();                                                          // поза руки — до первой отрисовки людей: потом перечисление уже не расширить
        b.addListener((RegisterShadersEvent e) -> GateRenderer.shaders(e));
        b.addListener((EntityRenderersEvent.RegisterRenderers e) -> { e.registerEntityRenderer(LootMod.LOOSE.get(), LooseRenderer::new); e.registerBlockEntityRenderer(LootMod.BE.get(), LootBoxRenderer::new); e.registerBlockEntityRenderer(ru.tvink.stalloot.gate.Gates.GATE_BE.get(), GateRenderer::new); e.registerBlockEntityRenderer(ru.tvink.stalloot.gate.Gates.PANEL_BE.get(), GateRenderer.Panel::new); });
        b.addListener((ModelEvent.RegisterAdditional e) -> LootMod.BOXES.forEach((id, j) -> j.getAsJsonArray("parts").forEach(p -> e.register(new ResourceLocation(LootMod.ID, "box/" + id + "_" + p.getAsJsonObject().get("name").getAsString())))));
        b.addListener((ModelEvent.RegisterAdditional e) -> { e.register(LockClient.BODY); e.register(LockClient.ARC); e.register(LockClient.HASP); e.register(LockClient.READER); e.register(LockClient.PLATE); e.register(LockClient.LEVER); }); MinecraftForge.EVENT_BUS.register(Swing.class); b.addListener((RegisterGuiOverlaysEvent e) -> { e.registerAboveAll("loot", LooseRenderer::hud); e.registerAboveAll("locks", LockClient::hud); e.registerAboveAll("gate", Reach::hud); }); MinecraftForge.EVENT_BUS.register(LockClient.class); MinecraftForge.EVENT_BUS.register(Reach.class); MinecraftForge.EVENT_BUS.register(GateRenderer.class); MinecraftForge.EVENT_BUS.register(ClientInit.class);
    }
    static boolean tool() { Player p = Minecraft.getInstance().player; return p != null && p.isCreative() && p.getMainHandItem().is(LootMod.TOOL.get()); }
    @SubscribeEvent public static void scroll(InputEvent.MouseScrollingEvent e) { Minecraft mc = Minecraft.getInstance(); if (mc.screen != null || !tool() && !LockClient.tool()) return; boolean s = mc.player.isShiftKeyDown(), c = net.minecraft.client.gui.screens.Screen.hasControlDown(); if (!s && !c) return; CompoundTag t = new CompoundTag(); int d = e.getScrollDelta() > 0 ? 1 : -1; t.putInt("d", c ? d * 10 : -d); if (LockClient.tool()) { t.putInt("d", -d); Net.send("lock", t); } else Net.send(c ? "chance" : "cat", t); e.setCanceled(true); }
    public static void on(String a, CompoundTag t) { Minecraft mc = Minecraft.getInstance(); switch (a) { case "locks" -> LockClient.on(t); case "reach" -> Reach.on(t); case "gate" -> { if (mc.screen instanceof GateScreen s) s.data(t); else mc.setScreen(new GateScreen(t)); } case "rooms" -> { if (mc.screen instanceof RoomScreen s) s.data(t); else if (t.getBoolean("open")) mc.setScreen(new RoomScreen(t)); } } if (!a.equals("barter")) return; if (mc.screen instanceof BarterScreen s) s.data(t); else if (t.getBoolean("open")) mc.setScreen(new BarterScreen(t)); }
}
