package ru.tvink.stalnpc.client;

import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.ConfigScreenHandler;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;

/** Кнопка «Настройки» у мода в списке модов открывает меню боевого ИИ. */
@Mod.EventBusSubscriber(modid = "stalnpc", bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class AiClient {
    private AiClient() {}

    @SubscribeEvent
    public static void setup(FMLClientSetupEvent e) {
        ModList.get().getModContainerById("stalnpc").ifPresent(c -> c.registerExtensionPoint(
                ConfigScreenHandler.ConfigScreenFactory.class,
                () -> new ConfigScreenHandler.ConfigScreenFactory((mc, parent) -> new AiScreen(parent))));
    }
}
