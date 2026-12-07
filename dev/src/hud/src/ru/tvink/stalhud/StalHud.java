package ru.tvink.stalhud;

import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;

@Mod("stalhud")
public class StalHud {
    public StalHud() { if (FMLEnvironment.dist == Dist.CLIENT) Hud.init(); }
}
