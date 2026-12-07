package zz_backport;

import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.fml.ModLoadingContext;
import net.minecraftforge.fml.config.IConfigSpec;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

public final class Bp {
    private Bp() {}
    public static ResourceLocation rl_fromNamespaceAndPath(String ns, String path) { return new ResourceLocation(ns, path); }
    public static ResourceLocation rl_parse(String s) { return new ResourceLocation(s); }
    public static ResourceLocation rl_withDefaultNamespace(String p) { return new ResourceLocation("minecraft", p); }
    public static void registerConfig(FMLJavaModLoadingContext ctx, ModConfig.Type t, IConfigSpec<?> spec) {
        ModLoadingContext.get().registerConfig(t, spec);
    }
}
