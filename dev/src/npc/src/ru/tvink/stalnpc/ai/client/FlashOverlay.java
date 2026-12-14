package ru.tvink.stalnpc.ai.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ClientPlayerNetworkEvent;
import net.minecraftforge.client.event.RenderGuiEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Светошумовая на стороне игрока:
 *  • белый экран поверх всего — сначала сплошной (≈ 40 % времени), потом плавно сходит;
 *  • звон в ушах (assets/stalnpc/sounds/flash_ring.ogg, синтезирован dev/src/npc/snd/ring.py);
 *  • «оглох»: общая громкость игры приглушается и возвращается вместе с белым экраном
 *    (только громкость звука в движке, настройки игрока не трогаются).
 * Сила k (0..1) и длительность считает сервер (FlashEntity).
 */
@Mod.EventBusSubscriber(modid = "stalnpc", value = Dist.CLIENT)
public final class FlashOverlay {
    private FlashOverlay() {}
    private static final ResourceLocation RING = new ResourceLocation("stalnpc", "flash_ring");
    private static int left, total;
    private static float power;
    private static boolean ducked;

    public static void flash(float k, int ticks) {
        if (ticks * k >= left * power) { left = ticks; total = ticks; power = k; }
        Minecraft mc = Minecraft.getInstance();
        mc.getSoundManager().play(new SimpleSoundInstance(RING, SoundSource.MASTER, 0.35f + 0.65f * k, 0.95f + 0.1f * mc.level.random.nextFloat(),
                RandomSource.create(), false, 0, SoundInstance.Attenuation.NONE, 0, 0, 0, true));
        duck();
    }

    private static float base() { return Minecraft.getInstance().options.getSoundSourceVolume(SoundSource.MASTER); }

    private static void duck() {
        Minecraft mc = Minecraft.getInstance();
        if (left <= 0 || total <= 0) {
            if (ducked) { mc.getSoundManager().updateSourceVolume(SoundSource.MASTER, base()); ducked = false; }
            return;
        }
        float f = (float) left / total;                                  // 1 → 0
        float deaf = power * 0.75f * Math.min(1f, f * 1.4f);
        mc.getSoundManager().updateSourceVolume(SoundSource.MASTER, base() * (1f - deaf));
        ducked = true;
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return;
        if (left > 0) { left--; duck(); }
        else if (ducked) duck();
    }

    @SubscribeEvent
    public static void logout(ClientPlayerNetworkEvent.LoggingOut e) { left = 0; duck(); }

    @SubscribeEvent
    public static void draw(RenderGuiEvent.Post e) {
        if (left <= 0 || total <= 0) return;
        float t = (left - e.getPartialTick()) / total;                // 1 → 0
        float a = t > 0.6f ? 1f : t / 0.6f;
        a = Math.min(1f, a * (0.7f + power * 0.5f));
        if (a <= 0.01f) return;
        Minecraft mc = Minecraft.getInstance();
        int w = mc.getWindow().getGuiScaledWidth(), h = mc.getWindow().getGuiScaledHeight();
        int alpha = (int) (a * 255) << 24;
        e.getGuiGraphics().fill(0, 0, w, h, alpha | 0xFFFFFF);
    }
}
