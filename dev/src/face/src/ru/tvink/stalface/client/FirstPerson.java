package ru.tvink.stalface.client;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import net.minecraftforge.common.MinecraftForge;

/** Своё тело от первого лица: посмотрел вниз — видны торс, ноги и свободно висящие руки. Голова и предметы не рисуются. */
public final class FirstPerson {
    private FirstPerson() {}
    static boolean now; private static long armsAt; private static int armsUp;
    /** stalarms: эти руки сейчас нарисованы перед камерой (1 правая, 2 левая) — на теле их прячем */
    public static void arms(int mask) { armsUp = mask; armsAt = System.nanoTime(); }
    /** рисуется ли тело от первого лица прямо сейчас — предметы в руках и всё, что на голове, пропускаем */
    public static boolean drawing() { return now; }
    static void init() { MinecraftForge.EVENT_BUS.addListener(FirstPerson::render); }
    /** есть ли у игрока такое тело */
    public static boolean on(LocalPlayer p) { return Conf.on && Conf.body && Conf.self && p != null && !p.isSpectator() && !p.isSleeping() && !p.isInvisible() && !p.isFallFlying() && Faces.wearOf(p) != null; }
    private static void render(RenderLevelStageEvent ev) {
        if (ev.getStage() != RenderLevelStageEvent.Stage.AFTER_ENTITIES) return; var mc = Minecraft.getInstance(); LocalPlayer p = mc.player; if (p == null || mc.getCameraEntity() != p || !mc.options.getCameraType().isFirstPerson() || !on(p) || p.isPassenger() || p.getPose() != Pose.STANDING && p.getPose() != Pose.CROUCHING) return;
        float pt = ev.getPartialTick(); Vec3 cam = ev.getCamera().getPosition(); double x = Mth.lerp(pt, p.xo, p.getX()) - cam.x, y = Mth.lerp(pt, p.yo, p.getY()) - cam.y, z = Mth.lerp(pt, p.zo, p.getZ()) - cam.z;
        float yaw = Mth.rotLerp(pt, p.yBodyRotO, p.yBodyRot) * Mth.DEG_TO_RAD, down = Mth.clamp(p.getViewXRot(pt) / 90f, 0, 1), back = .17f + .20f * down + (p.isCrouching() ? .16f : 0) + (p.isSprinting() ? .14f : 0); x += Mth.sin(yaw) * back; z -= Mth.cos(yaw) * back;
        var b = mc.renderBuffers().bufferSource(); var d = mc.getEntityRenderDispatcher(); PoseStack ps = ev.getPoseStack(); now = true; Body.hide = System.nanoTime() - armsAt < 120_000_000L ? armsUp : 0;
        try { d.setRenderShadow(false); d.render(p, x, y, z, Mth.lerp(pt, p.yRotO, p.getYRot()), pt, ps, b, d.getPackedLightCoords(p, pt)); b.endBatch(); } finally { now = false; Body.hide = 0; d.setRenderShadow(true); }
    }
}
