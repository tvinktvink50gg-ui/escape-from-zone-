package ru.tvink.stalface;

import net.minecraftforge.fml.common.Mod;

/** «Лица Зоны»: реалистичные головы вместо кубика скина и там, где маска снята. */
@Mod("stalface")
public class StalFace {
    public static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("stalface");
    public StalFace() { if (net.minecraftforge.fml.loading.FMLEnvironment.dist.isClient()) ru.tvink.stalface.client.Reload.init(); }
}
