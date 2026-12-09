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

/** Клиент: анимация КПК от первого лица, поза рук и КПК в руках у всех игроков (от третьего лица). */
public final class PdaClient {
    static final String SCREEN = "com.kltyton.campchat.client.gui.CampChatScreen";
    static final ResourceLocation TEX = new ResourceLocation("stalpda", "textures/pda.png");
    static final float DRAW = 0.45f, HOLSTER = 0.35f, POWER_T = 0.5f;     // секунды
    static boolean off;            // экран погашен кнопкой — убираем с чёрным экраном

    enum St { IDLE, DRAWING, OPEN, POWER, HOLSTERING }
    static St st = St.IDLE;
    static long t0;                // начало текущей фазы, мс

    static void init() {
        pose();   // новая поза рук должна появиться до первой отрисовки — иначе switch в HumanoidModel падает (AIOOBE)
        MinecraftForge.EVENT_BUS.addListener(PdaClient::opening);
        MinecraftForge.EVENT_BUS.addListener(PdaClient::closing);
        MinecraftForge.EVENT_BUS.addListener(PdaClient::tick);
        MinecraftForge.EVENT_BUS.addListener(PdaClient::hand);
        MinecraftForge.EVENT_BUS.addListener(Pda3D::render);
        MinecraftForge.EVENT_BUS.addListener(Pda3D::pressed);
        MinecraftForge.EVENT_BUS.addListener(Pda3D::released);
        MinecraftForge.EVENT_BUS.addListener(Pda3D::dragged);
        MinecraftForge.EVENT_BUS.addListener(Pda3D::scrolled);
        MinecraftForge.EVENT_BUS.addListener(PdaClient::playerPre);
        MinecraftForge.EVENT_BUS.addListener(PdaClient::playerPost);
        MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.client.event.ClientPlayerNetworkEvent.LoggingOut e) -> { REMOTE.clear(); st = St.IDLE; });
    }

    /** Сообщить серверу, что КПК достали/убрали (если на сервере есть мод). */
    static void send(boolean open) { send(open ? 1 : 0); }

    static void send(int kind) {
        var c = Minecraft.getInstance().getConnection();
        if (c != null && StalPda.CH.isRemotePresent(c.getConnection())) StalPda.CH.sendToServer(new StalPda.Open((byte) kind));
    }

    /** Кнопка питания: палец жмёт кнопку, экран гаснет, КПК убирается. */
    static void powerOff() {
        if (st != St.OPEN) return;
        st = St.POWER; t0 = System.currentTimeMillis(); off = true; send(2);
        Minecraft mc = Minecraft.getInstance();
        if (mc.player != null) mc.player.playSound(net.minecraft.sounds.SoundEvents.UI_BUTTON_CLICK.value(), 0.35f, 1.6f);
    }

    static boolean isPda(Screen s) { return s != null && s.getClass().getName().equals(SCREEN); }

    static void opening(ScreenEvent.Opening e) {
        if (!isPda(e.getNewScreen())) return;
        Minecraft mc = Minecraft.getInstance();
        if (isPda(mc.screen)) return;                              // переход внутри КПК
        if (mc.player == null || mc.options.getCameraType() != net.minecraft.client.CameraType.FIRST_PERSON) { st = St.OPEN; send(true); return; }
        // экран открывается сразу, но рисуется на КПК в руках, который как раз поднимается
        st = St.DRAWING; t0 = System.currentTimeMillis(); off = false; send(true);
        mc.player.playSound(SoundEvents.ARMOR_EQUIP_LEATHER, 0.5f, 1.3f);
    }

    static void closing(ScreenEvent.Closing e) {
        if (!isPda(e.getScreen()) || st == St.IDLE || st == St.HOLSTERING) return;
        float p = st == St.POWER ? 1 : shown();
        st = St.HOLSTERING; t0 = System.currentTimeMillis() - (long) ((1 - p) * HOLSTER * 1000); send(false);
        Pda3D.closed();
        Minecraft mc = Minecraft.getInstance();
        if (mc.player != null) mc.player.playSound(SoundEvents.ARMOR_EQUIP_LEATHER, 0.4f, 1.1f);
    }

    static void tick(TickEvent.RenderTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.player != null && (st == St.DRAWING || st == St.OPEN || st == St.POWER)) Pda3D.frame(e.renderTickTime);
        if (mc.player == null) { st = St.IDLE; return; }
        float t = (System.currentTimeMillis() - t0) / 1000f;
        if (st == St.DRAWING && t >= DRAW) st = St.OPEN;
        else if (st == St.POWER && t >= POWER_T) { mc.setScreen(null); }
        else if (st == St.HOLSTERING && t >= HOLSTER) st = St.IDLE;
        if ((st == St.OPEN || st == St.DRAWING || st == St.POWER) && !isPda(mc.screen)) { st = St.IDLE; send(false); Pda3D.closed(); }
    }

    /** 0 — убран, 1 — в руках перед собой. */
    static float shown() {
        float t = (System.currentTimeMillis() - t0) / 1000f;
        float p = switch (st) {
            case DRAWING -> Mth.clamp(t / DRAW, 0, 1);
            case HOLSTERING -> 1 - Mth.clamp(t / HOLSTER, 0, 1);
            case OPEN, POWER -> 1;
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
        float s = shown(), equip = 1 - s;
        PoseStack ps = e.getPoseStack(); MultiBufferSource buf = e.getMultiBufferSource(); int light = e.getPackedLight();
        boolean live = Pda3D.ready();
        ps.pushPose();
        // как двуручная карта, но в руках КПК поднят к лицу: при чтении наклон почти нулевой
        float tilt = live ? 0.0f : 0.35f;
        ps.translate(0.0F, (live ? -0.06F : 0.04F) + equip * -1.2F + tilt * -0.5F, -0.72F);
        ps.mulPose(Axis.XP.rotationDegrees(tilt * -85.0F + equip * 25f + (live ? 2f : 0f)));   // при чтении экран повёрнут прямо к лицу
        float press = st == St.POWER ? Mth.clamp((System.currentTimeMillis() - t0) / 1000f / 0.3f, 0, 1) : 0;
        if (!pl.isInvisible()) {
            ps.pushPose(); ps.mulPose(Axis.YP.rotationDegrees(90.0F));
            if (press <= 0 || press >= 1) arm(ps, buf, light, pl, HumanoidArm.RIGHT);
            arm(ps, buf, light, pl, HumanoidArm.LEFT);
            ps.popPose();
        }
        ps.scale(2.0F, 2.0F, 2.0F);
        ps.mulPose(Axis.YP.rotationDegrees(180.0F)); ps.mulPose(Axis.ZP.rotationDegrees(180.0F));
        if (live) {
            float big = 2.1f;                                        // экран крупнее — его читают
            ps.translate(0, 0.0, 0.08);
            ps.scale(big, big, big);
            float hw = W * 1.05f, hh = hw * Pda3D.aspect();
            Pda3D.screen(ps, buf, hw, hh, light, st == St.OPEN);
            float dk = 0;
            if (st == St.POWER) dk = Mth.clamp(((System.currentTimeMillis() - t0) / 1000f - 0.18f) / 0.22f, 0, 1);
            else if (st == St.HOLSTERING && off) dk = 1;
            Pda3D.dark(ps, buf, hw, hh, dk);
        } else device(ps, buf, light);
        ps.popPose();
        if (press > 0 && press < 1 && !pl.isInvisible()) poke(ps, buf, light, pl, press);
    }

    /** Правая рука тянется вперёд к кнопке и возвращается (как удар рукой в ванилле, но короче). */
    static void poke(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, float p) {
        float swing = p * 0.5f;                                                   // половина замаха — рука вытянута вперёд
        float f = 1.0F, f1 = Mth.sqrt(swing);
        float f2 = -0.3F * Mth.sin(f1 * (float) Math.PI), f3 = 0.4F * Mth.sin(f1 * ((float) Math.PI * 2F)), f4 = -0.4F * Mth.sin(swing * (float) Math.PI);
        float bump = Mth.sin(p * (float) Math.PI);
        ps.pushPose();
        ps.translate(f * (f2 + 0.64F) - 0.18F * bump, f3 - 0.6F + 0.12F * bump, f4 - 0.72F - 0.05F * bump);
        ps.mulPose(Axis.YP.rotationDegrees(f * 45.0F));
        float f5 = Mth.sin(swing * swing * (float) Math.PI), f6 = Mth.sin(f1 * (float) Math.PI);
        ps.mulPose(Axis.YP.rotationDegrees(f * f6 * 70.0F)); ps.mulPose(Axis.ZP.rotationDegrees(f * f5 * -20.0F));
        ps.translate(f * -1.0F, 3.6F, 3.5F);
        ps.mulPose(Axis.ZP.rotationDegrees(f * 120.0F)); ps.mulPose(Axis.XP.rotationDegrees(200.0F)); ps.mulPose(Axis.YP.rotationDegrees(f * -135.0F));
        ps.translate(f * 5.6F, 0.0F, 0.0F);
        PlayerRenderer r = (PlayerRenderer) (Object) Minecraft.getInstance().getEntityRenderDispatcher().getRenderer(pl);
        if (!MinecraftForge.EVENT_BUS.post(new RenderArmEvent(ps, buf, light, pl, HumanoidArm.RIGHT))) r.renderRightHand(ps, buf, light, pl);
        ps.popPose();
    }

    /** Корпус под экраном из интерфейса: задняя крышка и торцы. */
    static void body(PoseStack ps, MultiBufferSource buf, int light, float hw, float hh) {
        VertexConsumer vc = buf.getBuffer(RenderType.entityCutout(TEX));
        Matrix4f m = ps.last().pose(); Matrix3f n = ps.last().normal();
        float d = D * 1.4f;
        quad(vc, m, n, -hw, -hh, d, hw, -hh, d, hw, hh, d, -hw, hh, d, 0, 0, 1, 0.5f, 0.0f, 1.0f, 0.5f, light);
        quad(vc, m, n, -hw, -hh, 0, hw, -hh, 0, hw, -hh, d, -hw, -hh, d, 0, -1, 0, 0.5f, 0.5f, 1.0f, 0.55f, light);
        quad(vc, m, n, -hw, hh, d, hw, hh, d, hw, hh, 0, -hw, hh, 0, 0, 1, 0, 0.5f, 0.5f, 1.0f, 0.55f, light);
        quad(vc, m, n, -hw, -hh, d, -hw, -hh, 0, -hw, hh, 0, -hw, hh, d, -1, 0, 0, 0.5f, 0.5f, 1.0f, 0.55f, light);
        quad(vc, m, n, hw, -hh, 0, hw, -hh, d, hw, hh, d, hw, hh, 0, 1, 0, 0, 0.5f, 0.5f, 1.0f, 0.55f, light);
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

    // ------------------------------------------------------------ сам КПК: 3D-корпус (models/pda.bin, ширина 2 единицы)
    static final float W = 0.19f, H = 0.135f, D = 0.022f;
    static final ResourceLocation CASE_TEX = new ResourceLocation("stalpda", "textures/pda_case.png");
    static float[] MESH;

    static float[] mesh() {
        if (MESH == null) try (var in = new java.io.DataInputStream(new java.io.BufferedInputStream(
                Minecraft.getInstance().getResourceManager().getResource(new ResourceLocation("stalpda", "models/pda.bin")).get().open()))) {
            int n = in.readInt(); float[] a = new float[n * 8];
            for (int i = 0; i < a.length; i++) a[i] = in.readFloat();
            MESH = a;
        } catch (Exception ex) { MESH = new float[0]; }
        return MESH;
    }

    /** Корпус шириной 2·hw; лицевая сторона z=0, корпус уходит назад (+z). */
    static void caseMesh(PoseStack ps, MultiBufferSource buf, int light, float hw) {
        float[] v = mesh();
        if (v.length == 0) return;
        VertexConsumer vc = buf.getBuffer(RenderType.entityCutoutNoCull(CASE_TEX));
        ps.pushPose(); ps.scale(hw, hw, hw);
        Matrix4f m = ps.last().pose(); Matrix3f n = ps.last().normal();
        org.joml.Vector4f p = new org.joml.Vector4f(); org.joml.Vector3f q = new org.joml.Vector3f();
        for (int i = 0; i < v.length; i += 8) {
            m.transform(p.set(v[i], v[i + 1], v[i + 2], 1f)); n.transform(q.set(v[i + 5], v[i + 6], v[i + 7]));
            vc.vertex(p.x(), p.y(), p.z(), 1, 1, 1, 1, v[i + 3], v[i + 4], OverlayTexture.NO_OVERLAY, light, q.x(), q.y(), q.z());
        }
        ps.popPose();
    }

    static void device(PoseStack ps, MultiBufferSource buf, int light) {
        Pda3D.still(ps, buf, W * 1.05f, light);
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

    // ------------------------------------------------------------ вид со стороны (другие игроки и F5)
    static final java.util.Map<Integer, long[]> REMOTE = new java.util.HashMap<>();   // id -> {открыт 1/0, время}

    static final java.util.Map<Integer, Long> PRESS = new java.util.HashMap<>();

    static void remote(int id, int kind) {
        if (kind == 2) { PRESS.put(id, System.currentTimeMillis()); return; }
        remote(id, kind == 1);
    }

    /** 0..1..0 — правая рука жмёт кнопку (у себя и у других). */
    static float pressFor(net.minecraft.world.entity.player.Player p) {
        long t;
        if (p == Minecraft.getInstance().player) { if (st != St.POWER) return 0; t = t0; }
        else { Long x = PRESS.get(p.getId()); if (x == null) return 0; t = x; }
        float k = (System.currentTimeMillis() - t) / 300f;
        if (k >= 1) { if (p != Minecraft.getInstance().player) PRESS.remove(p.getId()); return 0; }
        return Mth.sin(k * (float) Math.PI);
    }

    static void remote(int id, boolean open) {
        long now = System.currentTimeMillis(); long[] o = REMOTE.get(id);
        if (o != null && (o[0] == 1) == open) return;
        long t = now;
        if (o != null) {   // смена направления посреди анимации — продолжаем с текущего положения
            float p = prog(o, now); t = open ? now - (long) (p * DRAW * 1000) : now - (long) ((1 - p) * HOLSTER * 1000);
        }
        REMOTE.put(id, new long[]{open ? 1 : 0, t});
    }

    static float prog(long[] o, long now) {
        float t = (now - o[1]) / 1000f;
        return o[0] == 1 ? Mth.clamp(t / DRAW, 0, 1) : 1 - Mth.clamp(t / HOLSTER, 0, 1);
    }

    /** 0..1 — насколько КПК поднят у этого игрока. */
    static float shownFor(net.minecraft.world.entity.player.Player p) {
        float x;
        if (p == Minecraft.getInstance().player) x = shown() * 1f;
        else { long[] o = REMOTE.get(p.getId()); if (o == null) return 0; x = prog(o, System.currentTimeMillis()); if (x <= 0 && o[0] == 0) REMOTE.remove(p.getId()); }
        return p == Minecraft.getInstance().player ? x : x * x * (3 - 2 * x);
    }

    static net.minecraft.client.model.HumanoidModel.ArmPose POSE;

    static net.minecraft.client.model.HumanoidModel.ArmPose pose() {
        if (POSE == null) try {
            net.minecraftforge.client.IArmPoseTransformer tr = (model, ent, arm) -> {
                if (!(ent instanceof net.minecraft.world.entity.player.Player pl)) return;
                float p = shownFor(pl);
                net.minecraft.client.model.geom.ModelPart a = arm == HumanoidArm.RIGHT ? model.rightArm : model.leftArm;
                a.xRot = Mth.lerp(p, a.xRot, -1.0f + model.head.xRot * 0.3f);
                a.yRot = Mth.lerp(p, a.yRot, arm == HumanoidArm.RIGHT ? -0.42f : 0.42f);
                a.zRot = Mth.lerp(p, a.zRot, 0f);
                if (arm == HumanoidArm.RIGHT) { float b = pressFor(pl); a.xRot -= 0.45f * b; a.yRot += 0.35f * b; }
            };
            POSE = (net.minecraft.client.model.HumanoidModel.ArmPose) net.minecraft.client.model.HumanoidModel.ArmPose.class
                    .getMethod("create", String.class, boolean.class, net.minecraftforge.client.IArmPoseTransformer.class).invoke(null, "STALPDA", true, tr);
        } catch (Exception e) { POSE = net.minecraft.client.model.HumanoidModel.ArmPose.EMPTY; }
        return POSE;
    }

    static void playerPre(net.minecraftforge.client.event.RenderPlayerEvent.Pre e) {
        if (shownFor(e.getEntity()) <= 0) return;
        var m = e.getRenderer().getModel();
        m.rightArmPose = pose(); m.leftArmPose = pose();
    }

    static void playerPost(net.minecraftforge.client.event.RenderPlayerEvent.Post e) {
        net.minecraft.world.entity.player.Player p = e.getEntity();
        float s = shownFor(p);
        if (s <= 0.05f || p.isInvisible()) return;
        PoseStack ps = e.getPoseStack();
        ps.pushPose();
        float yaw = Mth.rotLerp(e.getPartialTick(), p.yBodyRotO, p.yBodyRot);
        ps.mulPose(Axis.YP.rotationDegrees(180 - yaw));
        float lift = (1 - s);                                        // пока достаёт — КПК поднимается от пояса
        ps.translate(0, (p.isCrouching() ? 0.78 : 0.98) - lift * 0.3, -0.52 + lift * 0.2);
        ps.mulPose(Axis.YP.rotationDegrees(180));
        ps.mulPose(Axis.XP.rotationDegrees(-40 - lift * 40));
        ps.scale(0.72f, 0.72f, 0.72f);
        ps.mulPose(Axis.ZP.rotationDegrees(180));
        device(ps, e.getMultiBufferSource(), e.getPackedLight());
        ps.popPose();
    }
}
