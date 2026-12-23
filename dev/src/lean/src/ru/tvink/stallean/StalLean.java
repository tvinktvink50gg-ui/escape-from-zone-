package ru.tvink.stallean;

import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;

/** «Выглядывание Зоны»: нужен и игроку, и серверу */
@Mod("stallean")
public final class StalLean {
    public StalLean() {
        Net.init();
        MinecraftForge.EVENT_BUS.register(Net.class);
        if (FMLEnvironment.dist.isClient()) ru.tvink.stallean.client.Keys.init();
    }
}
