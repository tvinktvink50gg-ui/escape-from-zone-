package ru.tvink.stalkeys;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.IExtensionPoint;
import net.minecraftforge.fml.ModLoadingContext;
import net.minecraftforge.fml.common.Mod;
import java.nio.file.Files;
import java.nio.file.Path;

/** Один раз снимает с клавиши R «Перезагрузить шейдеры» (Oculus), чтобы R была только перезарядкой. */
@Mod("stalkeys")
public class StalKeys {
    public StalKeys() {
        ModLoadingContext.get().registerExtensionPoint(IExtensionPoint.DisplayTest.class,
            () -> new IExtensionPoint.DisplayTest(() -> IExtensionPoint.DisplayTest.IGNORESERVERONLY, (a, b) -> true));
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> MinecraftForge.EVENT_BUS.addListener(Client::tick));
    }

    /** Только клиент: на сервере этот класс не загружается. */
    static class Client {
    static boolean done;

    static void tick(TickEvent.ClientTickEvent e) {
        if (done || e.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.options == null) return;
        done = true;
        try {
            Path mark = mc.gameDirectory.toPath().resolve(".stalkeys-r");
            if (Files.exists(mark)) return;
            boolean changed = false;
            for (KeyMapping k : mc.options.keyMappings)
                if (k.getName().equals("iris.keybind.reload") && "key.keyboard.r".equals(k.saveString())) {
                    k.setKey(InputConstants.UNKNOWN); changed = true;
                }
            if (changed) { KeyMapping.resetMapping(); mc.options.save(); }
            Files.writeString(mark, "1");
        } catch (Exception ignored) {}
    }
    }
}
