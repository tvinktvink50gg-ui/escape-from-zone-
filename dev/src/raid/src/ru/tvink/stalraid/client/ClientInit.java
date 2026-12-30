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
        if (e.phase != TickEvent.Phase.END) return; Minecraft mc = Minecraft.getInstance(); if (mc.player == null) return; if (!mc.isPaused()) Heli.tick(); Boards.tick(mc);
        while (MAP.consumeClick()) { Boards.open(mc); } while (EXITS.consumeClick()) if (ClientData.raid != null) ClientData.listUntil = System.currentTimeMillis() + 7000; if (!Tool.held()) Tool.asked = false;
    }
    /** у stalarts своя надпись о выбросе — в рейде вместо неё наша полоса */
    @SubscribeEvent public static void overlay(RenderGuiOverlayEvent.Pre e) { if (ClientData.blow != null && ClientData.raid != null && e.getOverlay().id().toString().equals("stalarts:emission")) e.setCanceled(true); }
    @SubscribeEvent public static void out(ClientPlayerNetworkEvent.LoggingOut e) { ClientData.reset(); }
    @SubscribeEvent public static void scroll(InputEvent.MouseScrollingEvent e) { Minecraft mc = Minecraft.getInstance(); if (mc.player != null && mc.screen == null && mc.player.isShiftKeyDown() && Tool.held() && StalRaid.editor(mc.player)) { Tool.cycle(e.getScrollDelta() > 0 ? -1 : 1); e.setCanceled(true); } else if (mc.player != null && mc.screen == null && net.minecraft.client.gui.screens.Screen.hasControlDown() && Tool.held() && StalRaid.editor(mc.player) && ClientData.loc() != null) { int n = Foes.WHAT.length; Tool.foe = (Tool.foe + (e.getScrollDelta() > 0 ? n - 1 : 1)) % n; Tool.mode = 5; e.setCanceled(true); } }
    @SubscribeEvent public static void highlight(RenderHighlightEvent.Block e) { if (Minecraft.getInstance().level.getBlockState(e.getTarget().getBlockPos()).getBlock() instanceof StalRaid.Board) e.setCanceled(true); }
    @SubscribeEvent public static void click(InputEvent.InteractionKeyMappingTriggered e) { if (e.isUseItem() && Boards.use(e.getHand())) { e.setCanceled(true); return; } if (e.isAttack() && Tool.attack()) { e.setSwingHand(false); e.setCanceled(true); } }
    @SubscribeEvent public static void world(RenderLevelStageEvent e) { if (e.getStage() == RenderLevelStageEvent.Stage.AFTER_PARTICLES) { Tool.world(e.getPoseStack(), e.getCamera()); Hud.world(e.getPoseStack(), e.getCamera()); Exits.world(e.getPoseStack(), e.getCamera()); } if (e.getStage() == RenderLevelStageEvent.Stage.AFTER_ENTITIES) Heli.render(e.getPoseStack(), e.getCamera(), e.getPartialTick()); }
}
