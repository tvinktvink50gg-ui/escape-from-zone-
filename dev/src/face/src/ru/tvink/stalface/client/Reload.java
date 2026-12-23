package ru.tvink.stalface.client;

import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraftforge.client.event.RegisterClientReloadListenersEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

/** F3+T — перечитать лица */
public final class Reload {
    private Reload() {}
    public static void init() { net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(net.minecraftforge.eventbus.api.EventPriority.HIGHEST, false, net.minecraftforge.client.event.RenderLivingEvent.Pre.class, e -> Faces.pre(e)); FMLJavaModLoadingContext.get().getModEventBus().addListener((RegisterClientReloadListenersEvent e) -> e.registerReloadListener((ResourceManagerReloadListener) m -> Head.clear())); }
}
