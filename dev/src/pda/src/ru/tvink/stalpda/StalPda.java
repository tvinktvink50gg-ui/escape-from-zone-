package ru.tvink.stalpda;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RenderArmEvent;
import net.minecraftforge.client.event.RenderHandEvent;
import net.minecraftforge.client.event.ScreenEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

/** КПК в руках: при открытии КПК (campchat) персонаж достаёт его двумя руками, при закрытии — убирает. Только вид от первого лица. */
@Mod("stalpda")
public class StalPda {
    static final String SCREEN = "com.kltyton.campchat.client.gui.CampChatScreen";
    static final ResourceLocation TEX = new ResourceLocation("stalpda", "textures/pda.png");
    static final float DRAW = 0.45f, HOLSTER = 0.35f;     // секунды

    enum St { IDLE, DRAWING, OPEN, HOLSTERING }
    static St st = St.IDLE;
    static long t0;                // начало текущей фазы, мс
    static Screen pending;         // экран КПК, который откроем после анимации
    static boolean allow;

    public StalPda() {
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> {
            MinecraftForge.EVENT_BUS.addListener(StalPda::opening);
            MinecraftForge.EVENT_BUS.addListener(StalPda::closing);
            MinecraftForge.EVENT_BUS.addListener(StalPda::tick);
            MinecraftForge.EVENT_BUS.addListener(StalPda::hand);
        });
    }

    static boolean isPda(Screen s) { return s != null && s.getClass().getName().equals(SCREEN); }

    static void opening(ScreenEvent.Opening e) {
        if (!isPda(e.getNewScreen())) return;
        if (allow) { allow = false; st = St.OPEN; return; }
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.getCameraType() != net.minecraft.client.CameraType.FIRST_PERSON || mc.screen != null) { st = St.OPEN; return; }
        e.setCanceled(true);                           // сначала достаём КПК, потом открываем
        pending = e.getNewScreen(); st = St.DRAWING; t0 = System.currentTimeMillis();
        mc.player.playSound(SoundEvents.ARMOR_EQUIP_LEATHER, 0.5f, 1.3f);
    }

    static void closing(ScreenEvent.Closing e) {
        if (!isPda(e.getScreen()) || st != St.OPEN) return;
        st = St.HOLSTERING; t0 = System.currentTimeMillis();
        Minecraft mc = Minecraft.getInstance();
        if (mc.player != null) mc.player.playSound(SoundEvents.ARMOR_EQUIP_LEATHER, 0.4f, 1.1f);
    }

    static void tick(TickEvent.RenderTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null) { st = St.IDLE; pending = null; return; }
        float t = (System.currentTimeMillis() - t0) / 1000f;
        if (st == St.DRAWING && t >= DRAW) {
            if (mc.screen == null && pending != null) { allow = true; mc.setScreen(pending); } else st = St.IDLE;
            pending = null;
        } else if (st == St.HOLSTERING && t >= HOLSTER) st = St.IDLE;
        else if (st == St.OPEN && !isPda(mc.screen)) st = St.IDLE;
        if (st == St.DRAWING && mc.screen != null) { st = St.IDLE; pending = null; }   // открылось что-то другое — отменяем
    }

    /** 0 — убран, 1 — в руках перед собой. */
    static float shown() {
        float t = (System.currentTimeMillis() - t0) / 1000f;
        float p = switch (st) {
            case DRAWING -> Mth.clamp(t / DRAW, 0, 1);
            case HOLSTERING -> 1 - Mth.clamp(t / HOLSTER, 0, 1);
            case OPEN -> 1;
            default -> 0;
        };
        return p * p * (3 - 2 * p);
    }

    static void hand(RenderHandEvent e) {
        if (st == St.IDLE) return;
        e.setCanceled(true);
        if (e.getHand() != InteractionHand.MAIN_HAND) return;
        Minecraft mc = Minecraft.getInstance();
        AbstractClientPlayer pl = mc.player;
        if (pl == null) return;
        float equip = 1 - shown();
        PoseStack ps = e.getPoseStack(); MultiBufferSource buf = e.getMultiBufferSource(); int light = e.getPackedLight();
        ps.pushPose();
        float tilt = 0.35f;                                                                // КПК чуть ниже глаз, наклонён к лицу
        ps.translate(0.0F, 0.04F + equip * -1.2F + tilt * -0.5F, -0.72F);
        ps.mulPose(Axis.XP.rotationDegrees(tilt * -85.0F + equip * 25f));
        if (!pl.isInvisible()) {
            ps.pushPose(); ps.mulPose(Axis.YP.rotationDegrees(90.0F));
            arm(ps, buf, light, pl, HumanoidArm.RIGHT); arm(ps, buf, light, pl, HumanoidArm.LEFT);
            ps.popPose();
        }
        ps.scale(2.0F, 2.0F, 2.0F);
        ps.mulPose(Axis.YP.rotationDegrees(180.0F)); ps.mulPose(Axis.ZP.rotationDegrees(180.0F));
        device(ps, buf, light);
        ps.popPose();
    }

    /** Рука как у двуручной карты; костюм (stalmil) сам подменяет руку на рукав через RenderArmEvent. */
    static void arm(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, HumanoidArm side) {
        PlayerRenderer r = (PlayerRenderer) (Object) Minecraft.getInstance().getEntityRenderDispatcher().getRenderer(pl);
        ps.pushPose();
        float f = side == HumanoidArm.RIGHT ? 1.0F : -1.0F;
        ps.mulPose(Axis.YP.rotationDegrees(92.0F)); ps.mulPose(Axis.XP.rotationDegrees(45.0F)); ps.mulPose(Axis.ZP.rotationDegrees(f * -41.0F));
        ps.translate(f * 0.3F, -1.1F, 0.45F);
        if (!MinecraftForge.EVENT_BUS.post(new RenderArmEvent(ps, buf, light, pl, side))) {
            if (side == HumanoidArm.RIGHT) r.renderRightHand(ps, buf, light, pl); else r.renderLeftHand(ps, buf, light, pl);
        }
        ps.popPose();
    }

    // ------------------------------------------------------------ сам КПК: корпус с экраном (координаты как у карты)
    static final float W = 0.19f, H = 0.135f, D = 0.022f;   // полуширина, полувысота, толщина

    static void device(PoseStack ps, MultiBufferSource buf, int light) {
        ps.pushPose();
        ps.translate(0, 0.02, 0);
        VertexConsumer vc = buf.getBuffer(RenderType.entityCutout(TEX));
        Matrix4f m = ps.last().pose(); Matrix3f n = ps.last().normal();
        // корпус: перед (рамка), зад, торцы — область «пластик» текстуры
        quad(vc, m, n, -W, -H, D, W, -H, D, W, H, D, -W, H, D, 0, 0, 1, 0.5f, 0.0f, 1.0f, 0.5f, light);    // зад
        quad(vc, m, n, -W, -H, 0, -W, H, 0, W, H, 0, W, -H, 0, 0, 0, -1, 0.0f, 0.0f, 0.5f, 0.375f, light);  // лицо (рамка+экран)
        quad(vc, m, n, -W, -H, 0, W, -H, 0, W, -H, D, -W, -H, D, 0, -1, 0, 0.5f, 0.5f, 1.0f, 0.55f, light);
        quad(vc, m, n, -W, H, D, W, H, D, W, H, 0, -W, H, 0, 0, 1, 0, 0.5f, 0.5f, 1.0f, 0.55f, light);
        quad(vc, m, n, -W, -H, D, -W, -H, 0, -W, H, 0, -W, H, D, -1, 0, 0, 0.5f, 0.5f, 1.0f, 0.55f, light);
        quad(vc, m, n, W, -H, 0, W, -H, D, W, H, D, W, H, 0, 1, 0, 0, 0.5f, 0.5f, 1.0f, 0.55f, light);
        // антенна-штырь
        float ax = W * 0.7f;
        quad(vc, m, n, ax - 0.012f, H, 0.006f, ax + 0.012f, H, 0.006f, ax + 0.012f, H + 0.07f, 0.006f, ax - 0.012f, H + 0.07f, 0.006f, 0, 0, -1, 0.5f, 0.6f, 0.55f, 0.7f, light);
        // светящийся экран поверх рамки — полный свет
        VertexConsumer g = buf.getBuffer(RenderType.entityTranslucentEmissive(TEX));
        float sw = W * 0.78f, sh = H * 0.72f;
        quad(g, m, n, -sw, -sh + 0.012f, -0.0015f, -sw, sh + 0.012f, -0.0015f, sw, sh + 0.012f, -0.0015f, sw, -sh + 0.012f, -0.0015f, 0, 0, -1,
                0.0f, 0.5f, 0.5f, 0.875f, 0xF000F0);
        ps.popPose();
    }

    static void quad(VertexConsumer vc, Matrix4f m, Matrix3f n, float x0, float y0, float z0, float x1, float y1, float z1,
                     float x2, float y2, float z2, float x3, float y3, float z3, float nx, float ny, float nz,
                     float u0, float v0, float u1, float v1, int light) {
        v(vc, m, n, x0, y0, z0, u0, v1, nx, ny, nz, light); v(vc, m, n, x1, y1, z1, u0, v0, nx, ny, nz, light);
        v(vc, m, n, x2, y2, z2, u1, v0, nx, ny, nz, light); v(vc, m, n, x3, y3, z3, u1, v1, nx, ny, nz, light);
    }

    static void v(VertexConsumer vc, Matrix4f m, Matrix3f n, float x, float y, float z, float u, float vv, float nx, float ny, float nz, int light) {
        vc.vertex(m, x, y, z).color(255, 255, 255, 255).uv(u, vv).overlayCoords(OverlayTexture.NO_OVERLAY).uv2(light).normal(n, nx, ny, nz).endVertex();
    }
}
