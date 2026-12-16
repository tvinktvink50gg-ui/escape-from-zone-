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
    static int t;

    /** Каждые 5 с: если перезагрузка шейдеров (Oculus/Iris) стоит на той же клавише, что перезарядка TACZ, или на R — снять.
     *  Раньше это делалось один раз (метка .stalkeys-r), но Oculus возвращал привязку. */
    static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END || ++t % 100 != 1) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.options == null) return;
        try {
            String reloadKey = "key.keyboard.r";
            for (KeyMapping k : mc.options.keyMappings) if (k.getName().equals("key.tacz.reload.desc")) reloadKey = k.saveString();
            boolean changed = false;
            for (KeyMapping k : mc.options.keyMappings) {
                String n = k.getName().toLowerCase();
                if ((n.startsWith("iris.") || n.startsWith("oculus.")) && n.contains("reload")
                        && (k.saveString().equals(reloadKey) || k.saveString().equals("key.keyboard.r"))) {
                    k.setKey(InputConstants.UNKNOWN); changed = true;
                }
            }
            if (changed) { KeyMapping.resetMapping(); mc.options.save(); }
        } catch (Exception ignored) {}
    }
    }
}
