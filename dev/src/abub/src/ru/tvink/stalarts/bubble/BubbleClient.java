package ru.tvink.stalarts.bubble;

import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.pipeline.TextureTarget;
import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.ShaderInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.RegisterShadersEvent;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.IEventBus;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

import java.util.ArrayList;
import java.util.List;

/**
 * Рендер гравитационного пузыря с экранным преломлением без шейдерпаков:
 * копия цветового буфера → свой FBO, затем сфера с core-шейдером смещает экранные UV по нормали.
 */
public final class BubbleClient {
    static ShaderInstance SHADER, MIRAGE;
    static RenderTarget CAP;
    static final int SEG_U = 48, SEG_V = 30;
    /** «Слабый ПК» (лаунчер ставит -Dzone.lowpc=true): пузыри видно ближе, упрощаются раньше, их меньше. */
    static final boolean LOW = Boolean.getBoolean("zone.lowpc");
    static final double FAR = LOW ? 56 : 96, NEAR2 = LOW ? 12 * 12 : 24 * 24;
    static final int MAX = LOW ? 4 : 8;
    static final float[] SIN_U = new float[SEG_U + 1], COS_U = new float[SEG_U + 1], SIN_V = new float[SEG_V + 1], COS_V = new float[SEG_V + 1];
    static {
        for (int i = 0; i <= SEG_U; i++) { double a = Math.PI * 2 * i / SEG_U; SIN_U[i] = (float) Math.sin(a); COS_U[i] = (float) Math.cos(a); }
        for (int j = 0; j <= SEG_V; j++) { double a = Math.PI * j / SEG_V; SIN_V[j] = (float) Math.sin(a); COS_V[j] = (float) Math.cos(a); }
    }
    static final List<BubbleBE> VIS = new ArrayList<>();

    public static void init(IEventBus modBus) {
        modBus.addListener(BubbleClient::shaders);
        MinecraftForge.EVENT_BUS.addListener(BubbleClient::stage);
    }

    static void shaders(RegisterShadersEvent e) {
        try {
            // конструктор Forge с ResourceLocation (поддержка своего неймспейса)
            ShaderInstance sh = ShaderInstance.class.getConstructor(net.minecraft.server.packs.resources.ResourceProvider.class, ResourceLocation.class, VertexFormat.class)
                    .newInstance(e.getResourceProvider(), new ResourceLocation("stalarts", "bubble"), DefaultVertexFormat.POSITION_COLOR_NORMAL);
            e.registerShader(sh, s -> SHADER = s);
            ShaderInstance mi = ShaderInstance.class.getConstructor(net.minecraft.server.packs.resources.ResourceProvider.class, ResourceLocation.class, VertexFormat.class)
                    .newInstance(e.getResourceProvider(), new ResourceLocation("stalarts", "mirage"), DefaultVertexFormat.NEW_ENTITY);
            e.registerShader(mi, s -> MIRAGE = s);
            try { ShaderInstance ag = ShaderInstance.class.getConstructor(net.minecraft.server.packs.resources.ResourceProvider.class, ResourceLocation.class, VertexFormat.class)
                    .newInstance(e.getResourceProvider(), new ResourceLocation("stalarts", "artgpu"), ru.tvink.stalarts.client.GpuArt.FMT);
            e.registerShader(ag, s -> { ru.tvink.stalarts.client.GpuArt.SH = s; ru.tvink.stalarts.client.GpuArt.clear(); });
            } catch (Exception ex2) { org.slf4j.LoggerFactory.getLogger("stalarts").error("artgpu shader", ex2); }
        } catch (Exception ex) { throw new RuntimeException("stalbubble shader", ex); }
    }

    public static void openScreen(BubbleBE be) { Minecraft.getInstance().setScreen(new BubbleScreen(be)); }

    /** Захват фона: блит главного буфера в свой FBO того же размера (пересоздаётся при смене размера окна). */
    static void capture(RenderTarget main) {
        if (CAP == null) CAP = new TextureTarget(main.width, main.height, false, Minecraft.ON_OSX);
        else if (CAP.width != main.width || CAP.height != main.height) CAP.resize(main.width, main.height, Minecraft.ON_OSX);
        GlStateManager._glBindFramebuffer(0x8CA8, main.frameBufferId);   // GL_READ_FRAMEBUFFER
        GlStateManager._glBindFramebuffer(0x8CA9, CAP.frameBufferId);    // GL_DRAW_FRAMEBUFFER
        GlStateManager._glBlitFrameBuffer(0, 0, main.width, main.height, 0, 0, CAP.width, CAP.height, 0x4000, 0x2600);
        main.bindWrite(false);
    }

    static void stage(RenderLevelStageEvent e) {
        if (e.getStage() != RenderLevelStageEvent.Stage.AFTER_TRANSLUCENT_BLOCKS || SHADER == null || BubbleBE.CLIENT.isEmpty()) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) return;
        Vec3 cam = e.getCamera().getPosition();
        VIS.clear();
        for (BubbleBE be : BubbleBE.CLIENT) {
            if (be.isRemoved() || be.getLevel() != mc.level) continue;
            double x = be.getBlockPos().getX() + 0.5, y = be.getBlockPos().getY() + 0.5, z = be.getBlockPos().getZ() + 0.5;
            if (cam.distanceToSqr(x, y, z) > FAR * FAR) continue;
            if (!e.getFrustum().isVisible(new AABB(x - 3.5, y - 1, z - 3.5, x + 3.5, y + 6, z + 3.5))) continue;
            VIS.add(be);
        }
        if (VIS.isEmpty()) return;
        if (VIS.size() > MAX) {   // не больше MAX ближайших
            VIS.sort(java.util.Comparator.comparingDouble(b -> cam.distanceToSqr(b.getBlockPos().getX() + 0.5, b.getBlockPos().getY() + 0.5, b.getBlockPos().getZ() + 0.5)));
            VIS.subList(MAX, VIS.size()).clear();
        }
        RenderTarget main = mc.getMainRenderTarget();
        capture(main);

        float time = (mc.level.getGameTime() + e.getPartialTick()) / 20f;
        PoseStack ps = e.getPoseStack();
        Matrix4f pose = ps.last().pose(); Matrix3f nrm = ps.last().normal();
        PoseStack mv = RenderSystem.getModelViewStack();
        mv.pushPose(); mv.setIdentity(); RenderSystem.applyModelViewMatrix();
        RenderSystem.enableDepthTest(); RenderSystem.depthFunc(515); RenderSystem.depthMask(true);   // пишем глубину: облака и частицы позади не рисуются поверх
        RenderSystem.disableBlend(); RenderSystem.enableCull();
        RenderSystem.setShader(() -> SHADER);
        RenderSystem.setShaderTexture(0, CAP.getColorTextureId());
        for (int k = 0; k < VIS.size(); k++) {   // по одному: шейдеру нужен центр и радиус каждого пузыря
            BubbleBE be = VIS.get(k);
            float cx = (float) (be.getBlockPos().getX() + 0.5 - cam.x), cy = (float) (be.getBlockPos().getY() + 0.5 - cam.y), cz = (float) (be.getBlockPos().getZ() + 0.5 - cam.z);
            float ph = (be.getBlockPos().hashCode() & 255) / 40f;
            float r = Bubble.R + 0.22f * (float) Math.sin(time * (Math.PI * 2 / 3.2) + ph);   // дышит ±0.22, период 3.2 с
            org.joml.Vector4f c = pose.transform(new org.joml.Vector4f(cx, cy + Bubble.LIFT, cz, 1f));
            SHADER.safeGetUniform("Center").set(c.x(), c.y(), c.z());
            SHADER.safeGetUniform("Radius").set(r);
            BufferBuilder bb = Tesselator.getInstance().getBuilder();
            bb.begin(VertexFormat.Mode.TRIANGLES, DefaultVertexFormat.POSITION_COLOR_NORMAL);
            double d2 = (double) cx * cx + (double) cy * cy + (double) cz * cz;
            int st = d2 > NEAR2 * 4 ? 3 : d2 > NEAR2 ? 2 : 1;                 // вдали сетка реже: 1/4 и 1/9 треугольников
            blob(bb, pose, nrm, cx, cy + Bubble.LIFT, cz, r, time + ph * 3, st);
            BufferUploader.drawWithShader(bb.end());
        }
        RenderSystem.depthMask(true);
        mv.popPose(); RenderSystem.applyModelViewMatrix();
    }

    static final float[][] PX = new float[SEG_V + 1][SEG_U + 1], PY = new float[SEG_V + 1][SEG_U + 1], PZ = new float[SEG_V + 1][SEG_U + 1];
    static final float[][] NX = new float[SEG_V + 1][SEG_U + 1], NY = new float[SEG_V + 1][SEG_U + 1], NZ = new float[SEG_V + 1][SEG_U + 1];

    /** Неровная «жидкая» сфера: радиус искажён медленно плывущими волнами, нормали — по соседям сетки. */
    static void blob(BufferBuilder bb, Matrix4f m, Matrix3f n, float cx, float cy, float cz, float r, float t, int st) {
        for (int j = 0; j <= SEG_V; j += st) for (int i = 0; i <= SEG_U; i += st) {
            float dx = SIN_V[j] * COS_U[i], dy = COS_V[j], dz = SIN_V[j] * SIN_U[i];
            float w = (float) (Math.sin(dx * 2.7 + t * 0.55) * Math.sin(dy * 2.3 - t * 0.4) * 0.6
                    + Math.sin(dz * 3.1 + dx * 1.7 + t * 0.7) * 0.35 + Math.sin(dy * 5.3 + dz * 4.1 - t * 1.1) * 0.12);
            float rr = r * (1f + 0.085f * w) * (1f - 0.06f * dy * dy);       // чуть сплюснут и неровен
            PX[j][i] = dx * rr; PY[j][i] = dy * rr; PZ[j][i] = dz * rr;
        }
        for (int j = 0; j <= SEG_V; j += st) for (int i = 0; i <= SEG_U; i += st) {
            if (j == 0 || j == SEG_V) { NX[j][i] = 0; NY[j][i] = j == 0 ? 1 : -1; NZ[j][i] = 0; continue; }
            int i0 = i == 0 ? SEG_U - st : i - st, i1 = i == SEG_U ? st : i + st;
            float ax = PX[j][i1] - PX[j][i0], ay = PY[j][i1] - PY[j][i0], az = PZ[j][i1] - PZ[j][i0];
            float bx = PX[j + st][i] - PX[j - st][i], by = PY[j + st][i] - PY[j - st][i], bz = PZ[j + st][i] - PZ[j - st][i];
            float x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx;
            float l = (float) Math.sqrt(x * x + y * y + z * z);
            if (x * PX[j][i] + y * PY[j][i] + z * PZ[j][i] < 0) l = -l;        // наружу
            NX[j][i] = x / l; NY[j][i] = y / l; NZ[j][i] = z / l;
        }
        for (int j = 0; j < SEG_V; j += st) for (int i = 0; i < SEG_U; i += st) {
            v(bb, m, n, cx, cy, cz, i, j); v(bb, m, n, cx, cy, cz, i, j + st); v(bb, m, n, cx, cy, cz, i + st, j + st);
            v(bb, m, n, cx, cy, cz, i, j); v(bb, m, n, cx, cy, cz, i + st, j + st); v(bb, m, n, cx, cy, cz, i + st, j);
        }
    }

    static void v(BufferBuilder bb, Matrix4f m, Matrix3f n, float cx, float cy, float cz, int i, int j) {
        bb.vertex(m, cx + PX[j][i], cy + PY[j][i], cz + PZ[j][i]).color(255, 255, 255, 255).normal(n, NX[j][i], NY[j][i], NZ[j][i]).endVertex();
    }
}
