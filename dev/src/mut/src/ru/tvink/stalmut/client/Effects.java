package ru.tvink.stalmut.client;

import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.*;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraftforge.client.event.*;
import net.minecraftforge.client.gui.overlay.ForgeGui;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import ru.tvink.stalmut.*;

/** Что чувствует игрок: пси-удар (темнеет, двоится, тянет взгляд, голоса), тряска, страх */
public final class Effects {
    static float psi, psi0, goal, shake, fear, fear0; static int psiT, src = -1, voice, t; static final ResourceLocation VIG = new ResourceLocation(StalMut.MODID, "textures/gui/psi.png");
    public static void on(StalMut.Fx m) { switch (m.type()) { case "psi" -> { goal = Math.max(psiT > 0 ? goal : 0, m.power()); if (m.power() < goal) goal = m.power(); psiT = m.ticks(); src = m.entity(); } case "shake" -> shake = Math.max(shake, m.power()); case "fear" -> fear = Math.max(fear, m.power()); } }
    @SubscribeEvent public static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return; var mc = Minecraft.getInstance(); if (mc.level == null || mc.player == null) { psi = goal = shake = fear = 0; psiT = 0; return; } if (mc.isPaused()) return; t++; psi0 = psi; fear0 = fear; if (psiT > 0) psiT--; else goal = 0; psi += Mth.clamp(goal - psi, -.05f, .09f); shake *= .84f; fear = Math.max(0, fear - .022f); if (!mc.player.isAlive()) { goal = 0; psiT = 0; }
        if (psi > .12f && --voice <= 0) { voice = 46 + mc.level.random.nextInt(40); mc.getSoundManager().play(SimpleSoundInstance.forUI(ru.tvink.stalmut.Sounds.get("voices"), .85f + mc.level.random.nextFloat() * .25f, Math.min(.9f, psi * .9f))); } if (psi > .4f && t % 18 == 0) mc.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.WARDEN_HEARTBEAT, 1.1f, psi * .8f));
        Entity s = mc.level.getEntity(src); if (psi > .45f && s != null && mc.screen == null) { double dx = s.getX() - mc.player.getX(), dz = s.getZ() - mc.player.getZ(), dy = s.getEyeY() - mc.player.getEyeY(); float y = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90, p = (float) -(Mth.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG), k = (psi - .45f) * .13f; mc.player.setYRot(mc.player.getYRot() + Mth.wrapDegrees(y - mc.player.getYRot()) * k); mc.player.setXRot(mc.player.getXRot() + (p - mc.player.getXRot()) * k); }
    }
    @SubscribeEvent public static void cam(ViewportEvent.ComputeCameraAngles e) { float p = (float) e.getPartialTick(), a = t + p, k = Mth.lerp(p, psi0, psi), s = shake * 3.2f + fear * .5f; if (k < .01f && s < .01f) return; e.setRoll(e.getRoll() + Mth.sin(a * .13f) * 5 * k + Mth.sin(a * 2.9f) * s * .7f); e.setYaw(e.getYaw() + Mth.sin(a * 3.7f + 1) * s * .6f + Mth.sin(a * .21f) * 1.6f * k); e.setPitch(e.getPitch() + Mth.sin(a * 3.3f) * s * .6f + Mth.sin(a * .17f + 2) * 1.2f * k); }
    @SubscribeEvent public static void fov(ViewportEvent.ComputeFov e) { float p = (float) e.getPartialTick(), k = Mth.lerp(p, psi0, psi), a = t + p; if (k > .01f && e.usedConfiguredFov()) e.setFOV(e.getFOV() * (1 - .22 * k + .05 * k * Mth.sin(a * .35f))); }
    static void overlay(ForgeGui gui, GuiGraphics g, float pt, int W, int H) {
        float k = Mth.lerp(pt, psi0, psi), f = Mth.lerp(pt, fear0, fear); if (k < .02f && f < .02f) return; float a = t + pt; RenderSystem.enableBlend(); RenderSystem.defaultBlendFunc(); RenderSystem.disableDepthTest(); if (k > .02f) { g.fill(0, 0, W, H, (int) (k * 60) << 24 | 0x2A1408); float z = 1 + .05f * Mth.sin(a * .3f); g.flush(); RenderSystem.enableBlend(); RenderSystem.defaultBlendFunc(); RenderSystem.setShaderColor(1, 1, 1, Math.min(.92f, k * .95f)); int w = (int) (W * z), h = (int) (H * z); g.blit(VIG, (W - w) / 2, (H - h) / 2, w, h, 0, 0, 512, 512, 512, 512); RenderSystem.setShaderColor(1, 1, 1, k * .3f); w = (int) (W * (1.25f - .1f * Mth.sin(a * .17f))); h = (int) (H * (1.25f - .1f * Mth.sin(a * .17f))); g.blit(VIG, (W - w) / 2, (H - h) / 2, w, h, 0, 0, 512, 512, 512, 512); RenderSystem.setShaderColor(1, 1, 1, 1); }
        if (f > .02f) { int c = (int) (f * 150); for (int i = 0; i < 40; i++) { int q = (int) (c * (1 - i / 40f)) << 24 | 0x140202; g.fill(i, i, W - i, i + 1, q); g.fill(i, H - i - 1, W - i, H - i, q); g.fill(i, i + 1, i + 1, H - i - 1, q); g.fill(W - i - 1, i + 1, W - i, H - i - 1, q); } } RenderSystem.enableDepthTest();
    }
}
