package ru.tvink.stalgraf;

import com.mojang.brigadier.arguments.FloatArgumentType;
import com.mojang.logging.LogUtils;
import net.minecraft.client.Minecraft;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RegisterClientCommandsEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.*;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;
import org.slf4j.Logger;

/** Картинка Зоны: земля с плавными переходами, мокрые поверхности и отражения, воздух и небо, пыль и листья. Всё в обычной отрисовке, без шейдер-пака. Только клиент. */
@Mod("stalgraf")
public final class StalGraf {
    public static final Logger LOG = LogUtils.getLogger();
    public StalGraf() {
        ModLoadingContext.get().registerExtensionPoint(IExtensionPoint.DisplayTest.class, () -> new IExtensionPoint.DisplayTest(() -> "any", (a, b) -> true));
        if (FMLEnvironment.dist == Dist.CLIENT) Client.init();
    }
    static final class Client {
        static void init() { Cfg.load(); Tex.load(); MinecraftForge.EVENT_BUS.register(Air.class); MinecraftForge.EVENT_BUS.register(Meter.class); MinecraftForge.EVENT_BUS.register(Client.class); }
        @net.minecraftforge.eventbus.api.SubscribeEvent public static void cmd(RegisterClientCommandsEvent e) {
            var r = Commands.literal("graf");
            for (String k : Cfg.KEYS) r.then(Commands.literal(k).then(Commands.argument("v", FloatArgumentType.floatArg(0, 2)).executes(c -> { Cfg.set(k, FloatArgumentType.getFloat(c, "v")); Cfg.save(); if (k.equals("ground")) Minecraft.getInstance().levelRenderer.allChanged(); return 1; })));
            r.then(Commands.literal("off").executes(c -> all(false))); r.then(Commands.literal("on").executes(c -> all(true)));
            r.then(Commands.literal("test").executes(c -> Meter.start())); r.executes(c -> { Minecraft.getInstance().gui.getChat().addMessage(Component.literal(Cfg.text())); return 1; }); e.getDispatcher().register(r);
        }
        static int all(boolean on) { Cfg.off = !on; Minecraft.getInstance().levelRenderer.allChanged(); return 1; }
    }
}
