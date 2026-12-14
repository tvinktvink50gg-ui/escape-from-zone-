package ru.tvink.stalnpc.ai.client;

import net.minecraft.client.Minecraft;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RenderGuiEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Ослепление светошумовой: белый экран поверх всего, сначала сплошной (≈ треть времени), потом плавно сходит.
 * Сила задаёт и яркость, и длительность (её считает сервер — FlashEntity).
 */
@Mod.EventBusSubscriber(modid = "stalnpc", value = Dist.CLIENT)
public final class FlashOverlay {
    private FlashOverlay() {}
    private static int left, total;
    private static float power;

    public static void flash(float k, int ticks) {
        if (ticks * k >= left * power) { left = ticks; total = ticks; power = k; }
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase == TickEvent.Phase.END && left > 0) left--;
    }

    @SubscribeEvent
    public static void draw(RenderGuiEvent.Post e) {
        if (left <= 0 || total <= 0) return;
        float t = (left - e.getPartialTick()) / total;                // 1 → 0
        float a = t > 0.65f ? 1f : t / 0.65f;
        a = Math.min(1f, a * (0.55f + power * 0.6f));
        if (a <= 0.01f) return;
        Minecraft mc = Minecraft.getInstance();
        int w = mc.getWindow().getGuiScaledWidth(), h = mc.getWindow().getGuiScaledHeight();
        int alpha = (int) (a * 255) << 24;
        e.getGuiGraphics().fill(0, 0, w, h, alpha | 0xFFFFFF);
    }
}
