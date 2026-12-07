package ru.stalker.stalneck;

import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLEnvironment;

/** Тянущаяся «шея» маскхалатов: связывает капюшон (кость головы) с накидкой (кость тела). */
@Mod(StalNeck.MODID)
public class StalNeck {
    public static final String MODID = "stalneck";

    public StalNeck() {
        if (FMLEnvironment.dist.isClient()) NeckClient.init(FMLJavaModLoadingContext.get().getModEventBus());
    }
}
