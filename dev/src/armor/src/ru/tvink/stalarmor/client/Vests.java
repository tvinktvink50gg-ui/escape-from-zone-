package ru.tvink.stalarmor.client;

import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.item.ItemProperties;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraftforge.client.event.ClientPlayerNetworkEvent;
import net.minecraftforge.client.event.RenderLivingEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;
import net.minecraftforge.registries.ForgeRegistries;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import ru.tvink.stalarmor.StalArmor;
import ru.tvink.stalarmor.VestItem;
import ru.tvink.stalarmor.Worn;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Отрисовка броника поверх костюма: торс и рукава, три уровня детализации; грудь костюма под ним поджимается. */
public final class Vests {
    private Vests() {}
    /** кости: 1 торс, 2 правая рука, 3 левая; вершины по 4 на грань: место, нормаль, развёртка */
    public record Mesh(int[] bone, float[][] v) {}
    private static final Map<String, Mesh[]> GEO = new HashMap<>(); private static final Map<String, ResourceLocation> TEX = new HashMap<>();
    private static final JsonObject SUITS = StalArmor.read("stalarmor_suits.json").getAsJsonObject();

    public static void init(IEventBus b) {
        b.addListener((FMLClientSetupEvent e) -> e.enqueueWork(() -> { for (var i : List.of(StalArmor.SHELL.get(), StalArmor.PLATES.get())) ItemProperties.register(i, new ResourceLocation("stalarmor", "n"), (s, l, w, seed) -> i.index(s) / 100f); }));
        MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, false, RenderLivingEvent.Pre.class, e -> pre(e.getEntity()));
        MinecraftForge.EVENT_BUS.addListener((ClientPlayerNetworkEvent.LoggingOut e) -> Worn.forget());
    }

    private static Mesh[] geo(String id) {
        return GEO.computeIfAbsent(id, k -> {
            try (var in = new DataInputStream(new BufferedInputStream(Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalarmor", "vest/" + k + ".bin")), 1 << 16))) {
                if (in.readInt() != 0x53544156) throw new IllegalStateException("не броник"); Mesh[] r = new Mesh[in.readInt()];
                for (int l = 0; l < r.length; l++) {
                    int n = in.readInt(); r[l] = new Mesh(new int[n], new float[n][]);
                    for (int p = 0; p < n; p++) {
                        r[l].bone[p] = in.readInt(); int c = in.readInt(); float[] a = new float[c * 8]; for (int i = 0; i < a.length; i++) a[i] = in.readFloat(); float[] v = r[l].v[p] = new float[c / 3 * 32];
                        for (int t = 0; t < c / 3; t++) for (int j = 0; j < 4; j++) { int s = (t * 3 + Math.min(j, 2)) * 8, o = t * 32 + j * 8; v[o] = a[s]; v[o + 1] = a[s + 1]; v[o + 2] = a[s + 2]; v[o + 3] = a[s + 5]; v[o + 4] = a[s + 6]; v[o + 5] = a[s + 7]; v[o + 6] = a[s + 3]; v[o + 7] = a[s + 4]; }
                    }
                }
                return r;
            } catch (Exception e) { StalArmor.LOG.error("броник {}", k, e); return new Mesh[0]; }
        });
    }
    private static ResourceLocation tex(String id) {
        return TEX.computeIfAbsent(id, k -> {
            try (var in = Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalarmor", "textures/vest/" + k + ".jpg"))) {
                NativeImage im = NativeImage.read(NativeImage.Format.RGBA, in); var r = new ResourceLocation("stalarmor", "vest/" + k); Minecraft.getInstance().getTextureManager().register(r, new Soft(im)); return r;
            } catch (Exception e) { StalArmor.LOG.error("окраска {}", k, e); return new ResourceLocation("stalarmor", "textures/item/" + k + ".png"); }
        });
    }
    /** картинка с уменьшенными копиями: вдали ткань не рябит */
    private static final class Soft extends DynamicTexture {
        Soft(NativeImage im) { super(im); }
        @Override public void upload() {
            NativeImage im = getPixels(); if (im == null) return; int n = 4; com.mojang.blaze3d.platform.TextureUtil.prepareImage(getId(), n, im.getWidth(), im.getHeight()); bind(); NativeImage a = im;
            for (int l = 0; l <= n; l++) { a.upload(l, 0, 0, 0, 0, a.getWidth(), a.getHeight(), true, true, true, false); if (l == n) break; NativeImage b = new NativeImage(Math.max(1, a.getWidth() / 2), Math.max(1, a.getHeight() / 2), false); for (int y = 0; y < b.getHeight(); y++) for (int x = 0; x < b.getWidth(); x++) b.setPixelRGBA(x, y, avg(a.getPixelRGBA(x * 2, y * 2), a.getPixelRGBA(x * 2 + 1, y * 2), a.getPixelRGBA(x * 2, y * 2 + 1), a.getPixelRGBA(x * 2 + 1, y * 2 + 1))); if (a != im) a.close(); a = b; }
            if (a != im) a.close(); setFilter(false, true);
        }
        private static int avg(int a, int b, int c, int d) { int r = 0; for (int s = 0; s < 32; s += 8) r |= (((a >>> s & 255) + (b >>> s & 255) + (c >>> s & 255) + (d >>> s & 255) + 2) / 4) << s; return r; }
    }

    // ------------------------------------------------------------ кто сейчас рисуется
    private static LivingEntity who; private static float squeeze = 1;
    /** до stalzone: костюм на время отрисовки с персонажа снимают */
    private static void pre(LivingEntity e) {
        who = e; squeeze = 1; if (Worn.seen(e) == null) return; var k = ForgeRegistries.ITEMS.getKey(e.getItemBySlot(EquipmentSlot.CHEST).getItem()); if (k == null) return;
        String id = (k.getNamespace().equals("stalmil") ? "zm_" : "") + k.getPath(); squeeze = SUITS.has(id) ? SUITS.get(id).getAsFloat() : 1;
    }
    private static VestItem item(LivingEntity e) { String s = Worn.seen(e); return s == null || e.isInvisible() ? null : StalArmor.byId(s); }
    /** торс костюма под броником: карманы на груди поджаты, чтобы не торчали сквозь плиты */
    public static ModelPart body(LivingEntity e, ModelPart b) { if (e != who || squeeze >= 1 || item(e) == null) return b; ModelPart r = new ModelPart(List.of(), Map.of()); r.copyFrom(b); r.zScale = b.zScale * squeeze; return r; }
    public static ModelPart[] suit(ModelPart[] b) { if (cur == null || b.length < 2) return b; ModelPart p = body(cur, b[1]); if (p == b[1]) return b; ModelPart[] r = b.clone(); r[1] = p; return r; }
    private static LivingEntity cur;
    public static void begin(Entity e) { cur = e instanceof LivingEntity l ? l : null; }
    public static void end(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, PlayerModel<?> m) {
        cur = null; VestItem v = item(e); if (v == null) return; Mesh g = lod(v, far(e)); if (g == null) return; ResourceLocation t = tex(v.v.id()); int ov = LivingEntityRenderer.getOverlayCoords(e, 0); VertexConsumer vc = buf.getBuffer(RenderType.entityCutoutNoCull(t));
        for (int p = 0; p < g.bone.length; p++) {
            ModelPart b = g.bone[p] == 1 ? m.body : g.bone[p] == 2 ? m.rightArm : m.leftArm; ps.pushPose(); float sx = b.xScale, sy = b.yScale, sz = b.zScale; b.xScale = b.yScale = b.zScale = 1; b.translateAndRotate(ps); b.xScale = sx; b.yScale = sy; b.zScale = sz; Matrix4f M = ps.last().pose(); Matrix3f N = ps.last().normal(); float[] a = g.v[p];
            for (int i = 0; i < a.length; i += 8) vc.vertex(M, a[i], a[i + 1], a[i + 2]).color(255, 255, 255, 255).uv(a[i + 6], a[i + 7]).overlayCoords(ov).uv2(light).normal(N, a[i + 3], a[i + 4], a[i + 5]).endVertex();
            ps.popPose();
        }
    }
    private static double far(LivingEntity e) { return Minecraft.getInstance().gameRenderer.getMainCamera().getPosition().distanceToSqr(e.position()); }
    private static Mesh lod(VestItem v, double d) { Mesh[] g = geo(v.v.geo()); return g.length == 0 ? null : g[Math.min(g.length - 1, d < 64 ? 0 : d < 400 ? 1 : 2)]; }
    /** для stalnpc (через отражение): {картинка, кости, вершины} или null */
    public static Object[] npc(LivingEntity e, double d) { VestItem v = item(e); if (v == null) return null; Mesh g = lod(v, d); return g == null ? null : new Object[]{tex(v.v.id()), g.bone, g.v}; }
}
