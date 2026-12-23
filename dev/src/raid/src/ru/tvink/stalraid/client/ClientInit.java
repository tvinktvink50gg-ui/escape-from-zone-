package ru.tvink.stalraid.client;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraftforge.client.event.*;
import net.minecraftforge.client.gui.overlay.VanillaGuiOverlay;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.*;
import ru.tvink.stalraid.*;

public final class ClientInit {
    static final KeyMapping MAP = new KeyMapping("key.stalraid.map", 74, "key.categories.stalraid"), EXITS = new KeyMapping("key.stalraid.exits", 78, "key.categories.stalraid");
    public static void init(IEventBus b) { b.addListener((RegisterKeyMappingsEvent e) -> { e.register(MAP); e.register(EXITS); }); b.addListener((RegisterGuiOverlaysEvent e) -> e.registerAbove(VanillaGuiOverlay.CHAT_PANEL.id(), "raid", Hud::render)); MinecraftForge.EVENT_BUS.register(ClientInit.class); }
    @SubscribeEvent public static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return; Minecraft mc = Minecraft.getInstance(); if (mc.player == null) return;
        while (MAP.consumeClick()) { if (ClientData.raid == null) Net.send("poll", new CompoundTag()); mc.setScreen(new MapScreen()); } while (EXITS.consumeClick()) if (ClientData.raid != null) ClientData.listUntil = System.currentTimeMillis() + 7000; if (!Tool.held()) Tool.asked = false;
    }
    @SubscribeEvent public static void out(ClientPlayerNetworkEvent.LoggingOut e) { ClientData.reset(); }
    @SubscribeEvent public static void scroll(InputEvent.MouseScrollingEvent e) { Minecraft mc = Minecraft.getInstance(); if (mc.player != null && mc.screen == null && mc.player.isShiftKeyDown() && Tool.held() && StalRaid.editor(mc.player)) { Tool.cycle(e.getScrollDelta() > 0 ? -1 : 1); e.setCanceled(true); } }
    @SubscribeEvent public static void click(InputEvent.InteractionKeyMappingTriggered e) { if (e.isAttack() && Tool.attack()) { e.setSwingHand(false); e.setCanceled(true); } }
    @SubscribeEvent public static void world(RenderLevelStageEvent e) { if (e.getStage() == RenderLevelStageEvent.Stage.AFTER_PARTICLES) Tool.world(e.getPoseStack(), e.getCamera()); }
}
