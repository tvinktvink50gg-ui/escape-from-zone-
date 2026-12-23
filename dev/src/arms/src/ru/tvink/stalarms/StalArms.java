package ru.tvink.stalarms;

import net.minecraftforge.fml.common.Mod;

/** «Руки Зоны»: руки и движения от первого лица (бег, присед, лёжа, прыжок — Motion). Только клиент. */
@Mod("stalarms")
public final class StalArms {
    public StalArms() {
        if (net.minecraftforge.fml.loading.FMLEnvironment.dist.isClient() && net.minecraftforge.fml.ModList.get().isLoaded("tacz")) Tacz.init();
    }
}
