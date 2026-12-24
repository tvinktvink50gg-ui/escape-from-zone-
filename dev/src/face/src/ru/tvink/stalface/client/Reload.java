package ru.tvink.stalface.client;

import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraftforge.client.event.RegisterClientReloadListenersEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

/** F3+T — перечитать лица */
public final class Reload {
    private Reload() {}
    public static void init() { net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(net.minecraftforge.eventbus.api.EventPriority.HIGHEST, false, net.minecraftforge.client.event.RenderLivingEvent.Pre.class, e -> { Faces.pre(e); if (e.getEntity().deathTime > 0 && Faces.human(e.getEntity())) { PlayerAnim.died(e.getEntity()); if (PlayerAnim.laid(e.getEntity())) { Faces.done(); e.setCanceled(true); } } }); net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(net.minecraftforge.eventbus.api.EventPriority.LOWEST, true, net.minecraftforge.client.event.RenderLivingEvent.Post.class, e -> Faces.done()); PlayerAnim.init(); Gpu.init(FMLJavaModLoadingContext.get().getModEventBus()); FirstPerson.init(); FMLJavaModLoadingContext.get().getModEventBus().addListener((RegisterClientReloadListenersEvent e) -> e.registerReloadListener((ResourceManagerReloadListener) m -> { Head.clear(); Body.clear(); })); }
}
