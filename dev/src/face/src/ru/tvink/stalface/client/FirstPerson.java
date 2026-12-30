package ru.tvink.stalface.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import net.minecraftforge.common.MinecraftForge;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/** Своё тело от первого лица: посмотрел вниз — видны торс, ноги и свободно висящие руки. Голова и предметы не рисуются. */
public final class FirstPerson {
    private FirstPerson() {}
    static boolean now; private static long armsAt; private static int armsUp;
    /** stalarms: эти руки сейчас нарисованы перед камерой (1 правая, 2 левая) — на теле их прячем */
    public static void arms(int mask) { armsUp = mask; armsAt = System.nanoTime(); handFov = RenderSystem.getProjectionMatrix().m11(); }
    /** рисуется ли тело от первого лица прямо сейчас — предметы в руках и всё, что на голове, пропускаем */
    public static boolean drawing() { return now; }
    // ---- руки перед камерой растут из плеч тела. Всё в системе глаз (x вправо, y вверх, z к себе), блоки в масштабе тела
    private static final Vector3f[] SH = {new Vector3f(), new Vector3f()}; private static final Vector3f[][] AR = {{new Vector3f(), new Vector3f(), new Vector3f()}, {new Vector3f(), new Vector3f(), new Vector3f()}}; private static long shAt; private static final long[] arAt = new long[2]; private static float handFov = 1.428f;
    /** блоков в метре у своего тела */
    private static float unit() { return 17.72f / 16 * .9375f * Conf.size * K[2]; }
    static boolean joined() { return System.nanoTime() - shAt < 200_000_000L; }
    /** тело только что поставлено: где его плечи относительно глаз */
    static void shoulders(Matrix4f pose) { for (int i = 0; i < 2; i++) pose.transformPosition(Gpu.bones[1].transformPosition(SH[i].set((i == 0 ? -4 : 4) / 16f, 2.15f / 16, 0))); shAt = System.nanoTime(); }
    /** плечо тела для руки перед камерой: pose — её место, scale — блоков в метре; левая — отражённая. false — тела нет, плечо по умолчанию */
    public static boolean shoulder(Matrix4f pose, boolean left, float scale, Vector3f out) { if (!joined()) return false; new Matrix4f(pose).invert().transformPosition(out.set(SH[left ? 1 : 0]).mul(scale / unit())); if (left) out.x = -out.x; return true; }
    /** рука перед камерой решена: плечо, локоть, запястье — по ним тело поворачивает своё плечо */
    static void arm(Matrix4f pose, boolean left, Vector3f s, Vector3f e, Vector3f w, float scale) { int k = left ? 1 : 0; Vector3f[] q = {s, e, w}; for (int i = 0; i < 3; i++) { AR[k][i].set(left ? -q[i].x : q[i].x, q[i].y, q[i].z); pose.transformPosition(AR[k][i]).mul(unit() / scale); } arAt[k] = System.nanoTime(); }
    /** кость плеча тела — вдоль руки перед камерой */
    static boolean join(Matrix4f pose, int k) {
        if (System.nanoTime() - arAt[k] > 200_000_000L) return false; Matrix4f in = new Matrix4f(pose).invert(); Vector3f s = in.transformPosition(new Vector3f(AR[k][0])), e = in.transformPosition(new Vector3f(AR[k][1])), w = in.transformPosition(new Vector3f(AR[k][2]));
        Vector3f j = new Vector3f(e), y = e.sub(s).normalize(), f = w.sub(new Vector3f(in.transformPosition(new Vector3f(AR[k][1])))).normalize(); float c = Mth.clamp(y.dot(f), -1, 1), l = Body.ELBOW / 16; Vector3f z = new Vector3f(y).mul(c).sub(f); if (z.lengthSquared() < 1e-5f) return false; z.normalize(); Vector3f x = new Vector3f(y).cross(z);
        Gpu.bones[2 + k].set(x.x, x.y, x.z, 0, y.x, y.y, y.z, 0, z.x, z.y, z.z, 0, j.x - y.x * l, j.y - y.y * l, j.z - y.z * l, 1); int o = (2 + k) * 4; Gpu.bend[o] = -(float) Math.acos(c); Gpu.bend[o + 2] = Gpu.bend[o + 3] = 0; return true;
    }
    static void init() { MinecraftForge.EVENT_BUS.addListener(FirstPerson::render); }
    /** есть ли у игрока такое тело */
    public static boolean on(LocalPlayer p) { return Conf.on && Conf.self && p != null && !p.isSpectator() && !p.isSleeping() && !p.isInvisible() && !p.isFallFlying() && Faces.wearOf(p) != null; }
    /** лежит или ещё поднимается: камера у земли, и стоящее тело заняло бы пол-экрана */
    private static long lyingAt; private static boolean rising(LocalPlayer p) { long t = System.nanoTime(); if (p.getPose() == Pose.SWIMMING) lyingAt = t; return lyingAt != 0 && t - lyingAt < 950_000_000L; }
    private static void render(RenderLevelStageEvent ev) {
        if (ev.getStage() != RenderLevelStageEvent.Stage.AFTER_ENTITIES) return; var mc = Minecraft.getInstance(); LocalPlayer p = mc.player; if (p == null || rising(p) || mc.getCameraEntity() != p || !mc.options.getCameraType().isFirstPerson() || !on(p) || p.isPassenger() || p.getPose() != Pose.STANDING && p.getPose() != Pose.CROUCHING) return;
        float pt = ev.getPartialTick(); Vec3 cam = ev.getCamera().getPosition(); double x = Mth.lerp(pt, p.xo, p.getX()) - cam.x, y = Mth.lerp(pt, p.yo, p.getY()) - cam.y, z = Mth.lerp(pt, p.zo, p.getZ()) - cam.z;
        // грудь смотрит туда же, куда глаза (игра поворачивает тело с опозданием до 50°), ноги переступают сами
        float look = p.getViewYRot(pt), yaw = look * Mth.DEG_TO_RAD, down = Mth.clamp(p.getViewXRot(pt) / 90f, 0, 1), back = K[0] + K[1] * down + (p.isCrouching() ? K[3] : 0) + (p.isSprinting() ? .05f : 0); x += Mth.sin(yaw) * back; z -= Mth.cos(yaw) * back;
        var b = mc.renderBuffers().bufferSource(); var d = mc.getEntityRenderDispatcher(); PoseStack ps = ev.getPoseStack(); now = true; Body.hide = System.nanoTime() - armsAt < 500_000_000L ? armsUp : Gpu.ready(b) ? 0 : 3;   // с шейдер-паком руки перед камерой рисует игра
        float r0 = p.yBodyRot, r1 = p.yBodyRotO; p.yBodyRot = p.yBodyRotO = look;
        // глаза в игре ниже, чем у человека такого роста: тело чуть ниже, чтобы ворот не лез в кадр
        ps.pushPose(); ps.translate(x, y, z); ps.scale(K[2], K[2], K[2]); Gpu.near = Mth.clamp((System.nanoTime() - armsAt < 500_000_000L ? handFov : 1.428f) / RenderSystem.getProjectionMatrix().m11(), .5f, 2.4f);
        try { d.setRenderShadow(false); d.render(p, 0, 0, 0, Mth.lerp(pt, p.yRotO, p.getYRot()), pt, ps, b, d.getPackedLightCoords(p, pt)); b.endBatch(); } finally { ps.popPose(); p.yBodyRot = r0; p.yBodyRotO = r1; now = false; Body.hide = 0; Gpu.near = 1; Gpu.cutR = Gpu.cutL = 9; d.setRenderShadow(true); }
    }
    /** тело назад от глаз: всегда, при взгляде вниз, присев; рост */
    private static final float[] K = {.13f, .12f, .93f, .10f};
}
