package ru.tvink.stalrefit;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RenderGuiEvent;
import net.minecraftforge.client.event.ScreenEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.io.BufferedReader;
import java.util.Optional;

/** Номер тестовой версии в углу. MOD поднимать вместе с gunkit.TEST_VERSION (assets/zone/test_version.txt в Zone-Guns.zip);
 *  если пак и мод разные — видно оба. Перед выкладкой игрокам убрать. */
@Mod.EventBusSubscriber(modid = "stalrefit", value = Dist.CLIENT)
public final class Ver {
    static final String MOD = "0.09";
    private static String text; private static long last;

    private static String read() {
        String p = "?";
        try {
            Optional<Resource> r = Minecraft.getInstance().getResourceManager().getResource(new ResourceLocation("zone", "test_version.txt"));
            if (r.isPresent()) try (BufferedReader b = r.get().openAsReader()) { String s = b.readLine(); if (s != null) p = s.trim(); }
        } catch (Throwable e) { p = "?"; }
        return "v" + p;                                    // номер берётся из пака пушек (растёт при каждой сборке)
    }
    @SubscribeEvent public static void hud(RenderGuiEvent.Post e) { draw(e.getGuiGraphics()); }
    @SubscribeEvent public static void screen(ScreenEvent.Render.Post e) { draw(e.getGuiGraphics()); }
    private static void draw(GuiGraphics g) {
        long now = System.currentTimeMillis();
        if (text == null || now - last > 10000) { text = read(); last = now; }   // перечитывать: пак могли обновить
        PoseStack ps = g.pose(); ps.pushPose(); ps.scale(0.5f, 0.5f, 0.5f);
        g.drawString(Minecraft.getInstance().font, text, 3, 3, 0xFF9A9A9A, false);
        ps.popPose();
    }
}
