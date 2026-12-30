package ru.tvink.staledit.client;

import net.minecraft.client.*;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.PauseScreen;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraftforge.client.event.*;
import net.minecraftforge.client.gui.overlay.VanillaGuiOverlay;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.*;
import ru.tvink.staledit.*;

public final class ClientInit {
    static final KeyMapping KEY = new KeyMapping("Редактор карты", 295, "Редактор карты");
    public static void init(IEventBus b) { b.addListener((RegisterKeyMappingsEvent e) -> e.register(KEY)); b.addListener((RegisterGuiOverlaysEvent e) -> e.registerAboveAll("editor", Hud::render)); MinecraftForge.EVENT_BUS.register(Ed.class); MinecraftForge.EVENT_BUS.register(ClientInit.class); }
    /** кнопка в меню паузы */
    @SubscribeEvent public static void pause(ScreenEvent.Init.Post e) {
        var p = Minecraft.getInstance().player; if (!(e.getScreen() instanceof PauseScreen s) || p == null || !p.hasPermissions(2) || s.children().isEmpty()) return; int y = 0; for (var c : s.children()) if (c instanceof net.minecraft.client.gui.components.AbstractWidget w) y = Math.max(y, w.getY() + w.getHeight());
        e.addListener(Button.builder(Component.literal(Ed.on ? "Выйти из редактора" : "Редактор карты"), q -> { Minecraft.getInstance().setScreen(null); Net.send(Ed.on ? "exit" : "enter", new CompoundTag()); }).bounds(s.width / 2 - 102, Math.min(y + 4, s.height - 24), 204, 20).build());
    }
    @SubscribeEvent public static void overlay(RenderGuiOverlayEvent.Pre e) { if (Ed.on && (e.getOverlay() == VanillaGuiOverlay.HOTBAR.type() || e.getOverlay() == VanillaGuiOverlay.ITEM_NAME.type() || e.getOverlay() == VanillaGuiOverlay.EXPERIENCE_BAR.type() || e.getOverlay().id().getNamespace().equals("stalloot"))) e.setCanceled(true); }
}
