package ru.tvink.stalpoly.client;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

public final class PolyClient {
    private PolyClient() {}
    static final KeyMapping MENU = new KeyMapping("key.stalpoly.menu", 296, "key.categories.stalpoly");              // F7
    public static void init() {
        FMLJavaModLoadingContext.get().getModEventBus().addListener((RegisterKeyMappingsEvent e) -> e.register(MENU));
        MinecraftForge.EVENT_BUS.addListener((TickEvent.ClientTickEvent e) -> { if (e.phase == TickEvent.Phase.END) while (MENU.consumeClick()) { var mc = Minecraft.getInstance(); if (mc.player != null && mc.player.hasPermissions(2)) open(); else if (mc.player != null) mc.player.displayClientMessage(net.minecraft.network.chat.Component.literal("Полигон — только для операторов"), true); } });
    }
    public static void open() { Minecraft.getInstance().setScreen(new PolyScreen()); }
}
