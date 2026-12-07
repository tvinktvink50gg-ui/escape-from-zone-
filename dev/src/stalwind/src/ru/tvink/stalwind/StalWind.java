package ru.tvink.stalwind;

import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Mod("stalwind")
public class StalWind {
    public static final Logger LOG = LoggerFactory.getLogger("stalwind");
    public StalWind() {
        Weather.register();
        Marker.register(net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext.get().getModEventBus());
        MinecraftForge.EVENT_BUS.addListener(Weather::serverTick);
        MinecraftForge.EVENT_BUS.addListener(Zones::commands);
        MinecraftForge.EVENT_BUS.addListener(Zones::started);
        MinecraftForge.EVENT_BUS.addListener(Zones::login);
        if (FMLEnvironment.dist == Dist.CLIENT) WindClient.init();
    }
}
