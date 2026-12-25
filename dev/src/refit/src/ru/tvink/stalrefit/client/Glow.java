package ru.tvink.stalrefit.client;

import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.BufferUploader;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.Tesselator;
import com.mojang.blaze3d.vertex.VertexFormat;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.InputEvent;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import net.minecraftforge.client.settings.KeyConflictContext;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import ru.tvink.stalrefit.Lamp;

/** Точка ЛЦУ там, куда смотрит стрелок, блик чужого фонаря в глаза, клавиша (X) */
public final class Glow {
    static final KeyMapping KEY = new KeyMapping("Фонарь и ЛЦУ на оружии", KeyConflictContext.IN_GAME, InputConstants.Type.KEYSYM, 88, "key.category.tacz");
    static DynamicTexture dot;

    public static void init() {
        FMLJavaModLoadingContext.get().getModEventBus().addListener((RegisterKeyMappingsEvent e) -> e.register(KEY)); var b = MinecraftForge.EVENT_BUS;
        b.addListener((TickEvent.RenderTickEvent e) -> { if (e.phase == TickEvent.Phase.START) Spot.frame(e.renderTickTime); });
        b.addListener((TickEvent.ClientTickEvent e) -> { if (e.phase != TickEvent.Phase.END) return; Spot.tick(); Minecraft mc = Minecraft.getInstance(); while (KEY.consumeClick()) if (mc.player != null && mc.screen == null) flip(mc); });
        b.addListener(Glow::draw);
    }
    static void flip(Minecraft mc) {
        int m = ru.tvink.stalrefit.StalRefit.Client.flip(mc.player.getMainHandItem()); if (m >= 0) mc.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.LEVER_CLICK, m == 0 ? 1.5f : 1.9f, .35f));
    }
    static int texture() {
        if (dot == null) { NativeImage im = new NativeImage(64, 64, false); for (int y = 0; y < 64; y++) for (int x = 0; x < 64; x++) { double r = Math.hypot(x - 31.5, y - 31.5) / 31.5, a = r >= 1 ? 0 : Math.pow(1 - r, 2.6); int v = (int) (255 * a); im.setPixelRGBA(x, y, 255 << 24 | v << 16 | v << 8 | v); } dot = new DynamicTexture(im); dot.setFilter(true, false); }
        return dot.getId();
    }
    static void draw(RenderLevelStageEvent e) {
        if (e.getStage() != RenderLevelStageEvent.Stage.AFTER_PARTICLES) return; Minecraft mc = Minecraft.getInstance(); if (mc.level == null || mc.player == null) return;
        Vec3 cam = e.getCamera().getPosition(); BufferBuilder b = null; Matrix4f pose = e.getPoseStack().last().pose(); Vector3f up = new Vector3f(e.getCamera().getUpVector()), left = new Vector3f(e.getCamera().getLeftVector()); float pt = e.getPartialTick(); boolean first = mc.options.getCameraType().isFirstPerson();
        for (AbstractClientPlayer p : mc.level.players()) {
            if (p.isSpectator() || p.isDeadOrDying()) continue; ItemStack g = p.getMainHandItem(); if (g.isEmpty() || !Lamp.ours(g)) continue; int m = Lamp.mode(g), col = Lamp.beam(g); Lamp.Spec s = Lamp.light(g); boolean self = p == mc.player && first; if ((m & 2) == 0) col = -1; if ((m & 1) == 0 || self) s = null; if (col < 0 && s == null || p.distanceToSqr(cam) > 128 * 128) continue;
            Vec3 v = p.getViewVector(pt), o = p.getEyePosition(pt);
            if (col >= 0) {
                Vec3 end = o.add(v.scale(120)); HitResult h = mc.level.clip(new ClipContext(o, end, ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, p)); if (h.getType() != HitResult.Type.MISS) end = h.getLocation();
                EntityHitResult eh = ProjectileUtil.getEntityHitResult(mc.level, p, o, end, p.getBoundingBox().expandTowards(v.scale(120)).inflate(1), q -> !q.isSpectator() && q.isPickable() && q != p); boolean hit = h.getType() != HitResult.Type.MISS; if (eh != null) { end = eh.getLocation(); hit = true; }
                if (hit) { double d = end.distanceTo(cam); Vec3 c = end.subtract(cam).scale(1 - Math.min(.06, .02 + .01 * d) / Math.max(d, .2)); float r = (float) (.022 + d * .0050), k = .92f + .08f * (float) Math.sin(mc.level.getGameTime() * 1.7 + pt * 1.7); b = quad(b, pose, c, up, left, r * 2.4f, col, .8f * k); b = quad(b, pose, c, up, left, r * 1.1f, col, k); b = quad(b, pose, c, up, left, r * .55f, 0xFFFFFF, .7f * k); }
            }
            if (s != null) {
                Vec3 at = Spot.origin(p, pt, v), to = cam.subtract(at); double d = to.length(), c = to.dot(v) / Math.max(d, 1e-3); float k = (float) Math.pow(Math.max(0, c), 24) * Math.min(1, s.power() / 4), near = (float) Math.max(0, c) * .35f; if (k + near < .02) continue;
                if (mc.level.clip(new ClipContext(cam, at, ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, mc.player)).getType() != HitResult.Type.MISS) continue; int rgb = (int) (s.r() * 255) << 16 | (int) (s.g() * 255) << 8 | (int) (s.b() * 255);
                b = quad(b, pose, at.subtract(cam), up, left, (float) (.07 + near * .12 + k * Math.min(.9, d * .06)), rgb, Math.min(1, near + k)); b = quad(b, pose, at.subtract(cam), up, left, (float) (.05 + k * .12), 0xFFFFFF, Math.min(1, near + k));
            }
        }
        if (b == null) return;
        // шейдер при включении ставит своё смешивание, но только когда оно сменилось: включаем его заранее, потом — сложение света
        var sh = GameRenderer.getPositionTexColorShader(); if (sh == null) { b.end().release(); return; } sh.apply(); sh.clear();
        RenderSystem.setShader(GameRenderer::getPositionTexColorShader); RenderSystem.setShaderTexture(0, texture()); RenderSystem.enableBlend(); RenderSystem.blendFunc(GlStateManager.SourceFactor.SRC_ALPHA, GlStateManager.DestFactor.ONE); RenderSystem.enableDepthTest(); RenderSystem.depthMask(false); RenderSystem.disableCull(); RenderSystem.setShaderColor(1, 1, 1, 1);
        BufferUploader.drawWithShader(b.end()); RenderSystem.enableCull(); RenderSystem.depthMask(true); RenderSystem.defaultBlendFunc(); RenderSystem.disableBlend();
    }
    static BufferBuilder quad(BufferBuilder b, Matrix4f m, Vec3 c, Vector3f u, Vector3f l, float r, int rgb, float a) {
        if (b == null) { b = Tesselator.getInstance().getBuilder(); b.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_TEX_COLOR); }
        float x = (float) c.x, y = (float) c.y, z = (float) c.z; int R = (int) ((rgb >> 16 & 255) * a), G = (int) ((rgb >> 8 & 255) * a), B = (int) ((rgb & 255) * a), A = 255;
        for (int i = 0; i < 4; i++) { float s = (i == 0 || i == 3 ? -r : r), t = (i < 2 ? -r : r); b.vertex(m, x + u.x() * t + l.x() * s, y + u.y() * t + l.y() * s, z + u.z() * t + l.z() * s).uv(s > 0 ? 1 : 0, t > 0 ? 1 : 0).color(R, G, B, A).endVertex(); } return b;
    }
}
