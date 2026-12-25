package ru.tvink.stalrefit;

import com.tacz.guns.client.gui.GunRefitScreen;
import net.minecraft.client.Minecraft;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ScreenEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.IExtensionPoint;
import net.minecraftforge.fml.ModLoadingContext;
import net.minecraftforge.fml.common.Mod;

/** Свой экран модификации оружия TACZ (клавиша Z): пушку можно вращать мышью и приближать колесом,
 *  места для обвеса отмечены прямо на модели, по клику — список подходящих деталей из инвентаря. Фонари и ЛЦУ — Lamp, client/Spot, client/Glow.
 *  На сервере нужен, чтобы фонарь видели другие и чтобы его установка не разряжала пушку; без него всё работает у себя. */
@Mod("stalrefit")
public class StalRefit {
    public StalRefit() {
        ModLoadingContext.get().registerExtensionPoint(IExtensionPoint.DisplayTest.class,
            () -> new IExtensionPoint.DisplayTest(() -> IExtensionPoint.DisplayTest.IGNORESERVERONLY, (a, b) -> true));
        LampNet.init();
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> { MinecraftForge.EVENT_BUS.addListener(Client::open); Client.hands(); ru.tvink.stalrefit.client.Glow.init(); });
    }

    public static class Client {
        /** переключить фонарь и луч на пушке в руке: новое положение или -1, если на ней ничего нет */
        public static int flip(net.minecraft.world.item.ItemStack gun) {
            if (!Lamp.ours(gun)) return -1; int m = Lamp.next(gun); if (m < 0) return -1; Lamp.set(gun, m); if (LampNet.CH.isRemotePresent(Minecraft.getInstance().getConnection().getConnection())) LampNet.CH.sendToServer(new LampNet.Mode(m)); return m;
        }

        /** true — следующий экран TACZ открыть как есть (кнопка «Стандартный экран») */
        static boolean passThrough;

        /** пока рисуются руки, у пушки свой ровный свет (GunGpu.hand) */
        static void hands() {
            var b = MinecraftForge.EVENT_BUS; var top = net.minecraftforge.eventbus.api.EventPriority.HIGHEST;
            b.addListener(top, false, net.minecraftforge.client.event.RenderHandEvent.class, e -> GunGpu.hand = true);
            b.addListener(top, false, net.minecraftforge.client.event.RenderGuiEvent.Pre.class, e -> GunGpu.hand = false);
            b.addListener(top, false, ScreenEvent.Render.Pre.class, e -> GunGpu.hand = false);
            b.addListener(top, false, net.minecraftforge.event.TickEvent.RenderTickEvent.class, e -> GunGpu.hand = false);
        }
        static void open(ScreenEvent.Opening e) {
            if (!(e.getNewScreen() instanceof GunRefitScreen)) return;
            if (passThrough) { passThrough = false; return; }
            if (Minecraft.getInstance().player == null) return;
            e.setNewScreen(new RefitScreen());
        }
    }
}
