package ru.tvink.stalbubble.client;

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
import ru.tvink.stalbubble.BubbleBE;

import java.util.ArrayList;
import java.util.List;

/**
 * Рендер гравитационного пузыря с экранным преломлением без шейдерпаков:
 * копия цветового буфера → свой FBO, затем сфера с core-шейдером смещает экранные UV по нормали.
 */
public final class BubbleClient {
    static ShaderInstance SHADER;
    static RenderTarget CAP;
    static final int SEG_U = 32, SEG_V = 20;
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
                    .newInstance(e.getResourceProvider(), new ResourceLocation("stalbubble", "bubble"), DefaultVertexFormat.POSITION_COLOR_NORMAL);
            e.registerShader(sh, s -> SHADER = s);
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
            if (cam.distanceToSqr(x, y, z) > 96 * 96) continue;
            if (!e.getFrustum().isVisible(new AABB(x - 1.4, y - 1.4, z - 1.4, x + 1.4, y + 1.4, z + 1.4))) continue;
            VIS.add(be);
        }
        if (VIS.isEmpty()) return;
        RenderTarget main = mc.getMainRenderTarget();
        capture(main);

        float time = (mc.level.getGameTime() + e.getPartialTick()) / 20f;
        PoseStack ps = e.getPoseStack();
        Matrix4f pose = ps.last().pose(); Matrix3f nrm = ps.last().normal();
        PoseStack mv = RenderSystem.getModelViewStack();
        mv.pushPose(); mv.setIdentity(); RenderSystem.applyModelViewMatrix();
        RenderSystem.enableDepthTest(); RenderSystem.depthFunc(515); RenderSystem.depthMask(false);
        RenderSystem.disableBlend(); RenderSystem.enableCull();
        RenderSystem.setShader(() -> SHADER);
        RenderSystem.setShaderTexture(0, CAP.getColorTextureId());
        BufferBuilder bb = Tesselator.getInstance().getBuilder();
        bb.begin(VertexFormat.Mode.TRIANGLES, DefaultVertexFormat.POSITION_COLOR_NORMAL);
        for (int k = 0; k < VIS.size(); k++) {
            BubbleBE be = VIS.get(k);
            float cx = (float) (be.getBlockPos().getX() + 0.5 - cam.x), cy = (float) (be.getBlockPos().getY() + 0.5 - cam.y), cz = (float) (be.getBlockPos().getZ() + 0.5 - cam.z);
            float ph = (be.getBlockPos().hashCode() & 255) / 40f;
            float r = 1.05f + 0.25f * (float) Math.sin(time * (Math.PI * 2 / 2.6) + ph);   // 0.8..1.3, период 2.6 с
            sphere(bb, pose, nrm, cx, cy, cz, r);
        }
        BufferUploader.drawWithShader(bb.end());
        RenderSystem.depthMask(true);
        mv.popPose(); RenderSystem.applyModelViewMatrix();
    }

    static void sphere(BufferBuilder bb, Matrix4f m, Matrix3f n, float cx, float cy, float cz, float r) {
        for (int j = 0; j < SEG_V; j++) for (int i = 0; i < SEG_U; i++) {
            v(bb, m, n, cx, cy, cz, r, i, j); v(bb, m, n, cx, cy, cz, r, i, j + 1); v(bb, m, n, cx, cy, cz, r, i + 1, j + 1);
            v(bb, m, n, cx, cy, cz, r, i, j); v(bb, m, n, cx, cy, cz, r, i + 1, j + 1); v(bb, m, n, cx, cy, cz, r, i + 1, j);
        }
    }

    static void v(BufferBuilder bb, Matrix4f m, Matrix3f n, float cx, float cy, float cz, float r, int i, int j) {
        float nx = SIN_V[j] * COS_U[i], ny = COS_V[j], nz = SIN_V[j] * SIN_U[i];
        bb.vertex(m, cx + nx * r, cy + ny * r, cz + nz * r).color(255, 255, 255, 255).normal(n, nx, ny, nz).endVertex();
    }
}
