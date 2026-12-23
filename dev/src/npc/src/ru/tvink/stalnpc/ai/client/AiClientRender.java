package ru.tvink.stalnpc.ai.client;

import net.minecraft.client.renderer.entity.ThrownItemRenderer;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import ru.tvink.stalnpc.ai.AiRegistry;

/** Граната в полёте рисуется своим предметом (как снежок). */
@Mod.EventBusSubscriber(modid = "stalnpc", bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class AiClientRender {
    private AiClientRender() {}
    @SubscribeEvent
    public static void renderers(EntityRenderersEvent.RegisterRenderers e) {
        e.registerEntityRenderer(AiRegistry.GRENADE_TYPE, ThrownItemRenderer::new);
        e.registerEntityRenderer(AiRegistry.FLASH_TYPE, ThrownItemRenderer::new);
        e.registerEntityRenderer(AiRegistry.SMOKE_TYPE, ThrownItemRenderer::new);
        e.registerEntityRenderer(AiRegistry.TRIP_TYPE, c -> new ThrownItemRenderer<>(c, 0.7f, true));
    }
    @SubscribeEvent
    public static void done(net.minecraftforge.fml.event.lifecycle.FMLLoadCompleteEvent e) {
        if (net.minecraftforge.fml.ModList.get().isLoaded("corpse")) e.enqueueWork(CorpseSkin::register);
    }
}
