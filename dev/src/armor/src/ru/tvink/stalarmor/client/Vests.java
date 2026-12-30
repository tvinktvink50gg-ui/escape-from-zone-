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
import ru.tvink.stalarmor.GearItem;
import ru.tvink.stalarmor.Looks;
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
    /** кости: 0 голова, 1 торс, 4–5 ноги, 2 правая рука, 3 левая; вершины по 4 на грань: место, нормаль, развёртка */
    public record Mesh(int[] bone, float[][] v) {}
    private static final Map<String, Mesh[]> GEO = new HashMap<>(); private static final Map<String, ResourceLocation> TEX = new HashMap<>();
    private static final JsonObject SUITS = StalArmor.read("stalarmor_suits.json").getAsJsonObject();

    /** общие значки поверх чужих модов: костюмы, медицина */
    private static void icons(net.minecraftforge.event.AddPackFindersEvent e) {
        if (e.getPackType() != net.minecraft.server.packs.PackType.CLIENT_RESOURCES) return; var p = net.minecraftforge.fml.ModList.get().getModFileById("stalarmor").getFile().findResource("packs/icons");
        var k = net.minecraft.server.packs.repository.Pack.readMetaAndCreate("stalarmor_icons", net.minecraft.network.chat.Component.literal("Значки Зоны"), true, id -> new net.minecraftforge.resource.PathPackResources(id, true, p), net.minecraft.server.packs.PackType.CLIENT_RESOURCES, net.minecraft.server.packs.repository.Pack.Position.TOP, net.minecraft.server.packs.repository.PackSource.BUILT_IN); if (k != null) e.addRepositorySource(c -> c.accept(k));
    }
    public static void init(IEventBus b) {
        b.addListener(Vests::icons);
        b.addListener((FMLClientSetupEvent e) -> e.enqueueWork(() -> { for (var i : List.of(StalArmor.SHELL.get(), StalArmor.PLATES.get())) ItemProperties.register(i, new ResourceLocation("stalarmor", "n"), (s, l, w, seed) -> i.index(s) / 100f); }));
        MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, false, RenderLivingEvent.Pre.class, e -> pre(e.getEntity()));
        MinecraftForge.EVENT_BUS.addListener((ClientPlayerNetworkEvent.LoggingOut e) -> Worn.forget());
    }

    private static Mesh[] geo(String id) {
        return GEO.computeIfAbsent(id, k -> {
            try (var in = new DataInputStream(new BufferedInputStream(Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalarmor", (k.startsWith("gear/") ? k : "vest/" + k) + ".bin")), 1 << 16))) {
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
    // ------------------------------------------------------------ посадка на человека (stalface)
    private static java.lang.invoke.MethodHandle human, bends, modeOf; /** голова рисованная (кубом) и её размер на подробном теле */ private static boolean toon; private static float TOON = .68f, hs = .68f;
    static { if (net.minecraftforge.fml.ModList.get().isLoaded("stalface")) try { human = java.lang.invoke.MethodHandles.publicLookup().unreflect(Class.forName("ru.tvink.stalface.client.Faces").getMethod("human", LivingEntity.class)); modeOf = java.lang.invoke.MethodHandles.publicLookup().unreflect(Class.forName("ru.tvink.stalface.client.Faces").getMethod("modeOf", LivingEntity.class)); bends = java.lang.invoke.MethodHandles.publicLookup().unreflect(Class.forName("ru.tvink.stalface.client.Faces").getMethod("bends", LivingEntity.class)); toon = (boolean) Class.forName("ru.tvink.stalface.client.Faces").getMethod("drawn").invoke(null); TOON = (float) Class.forName("ru.tvink.stalface.client.Faces").getMethod("headScale").invoke(null); } catch (Throwable t) { StalArmor.LOG.warn("stalface: посадка брони по-старому", t); } }
    private static float[] bends(LivingEntity e) { if (bends == null) return null; try { return (float[]) bends.invoke(e); } catch (Throwable t) { bends = null; return null; } }
    private static boolean human(LivingEntity e) { if (human == null) return false; try { return (boolean) human.invoke(e); } catch (Throwable t) { human = null; return false; } }
    private static ResourceLocation tex(String id) {
        return TEX.computeIfAbsent(id, k -> {
            try (var in = Minecraft.getInstance().getResourceManager().open(new ResourceLocation("stalarmor", "textures/" + (k.startsWith("gear/") ? k : "vest/" + k) + ".jpg"))) {
                NativeImage im = NativeImage.read(NativeImage.Format.RGBA, in); var r = new ResourceLocation("stalarmor", "vest/" + k); Minecraft.getInstance().getTextureManager().register(r, new Soft(im)); return r;
            } catch (Exception e) { StalArmor.LOG.error("окраска {}", k, e); return new ResourceLocation("stalarmor", "textures/item/" + k + ".png"); }
        });
    }
    /** картинка с уменьшенными копиями: вдали ткань не рябит */
    private static final class Soft extends net.minecraft.client.renderer.texture.AbstractTexture {
        /** картинка уходит на видеокарту, в памяти не остаётся */
        Soft(NativeImage im) {
            int n = 4; com.mojang.blaze3d.platform.TextureUtil.prepareImage(getId(), n, im.getWidth(), im.getHeight()); bind(); NativeImage a = im;
            for (int l = 0; l <= n; l++) { a.upload(l, 0, 0, 0, 0, a.getWidth(), a.getHeight(), true, true, true, false); NativeImage b = null; if (l < n) { b = new NativeImage(Math.max(1, a.getWidth() / 2), Math.max(1, a.getHeight() / 2), false); for (int y = 0; y < b.getHeight(); y++) for (int x = 0; x < b.getWidth(); x++) b.setPixelRGBA(x, y, avg(a.getPixelRGBA(x * 2, y * 2), a.getPixelRGBA(x * 2 + 1, y * 2), a.getPixelRGBA(x * 2, y * 2 + 1), a.getPixelRGBA(x * 2 + 1, y * 2 + 1))); } a.close(); a = b; }
            setFilter(false, true);
        }
        @Override public void load(net.minecraft.server.packs.resources.ResourceManager r) {}
        private static int avg(int a, int b, int c, int d) { int r = 0; for (int s = 0; s < 32; s += 8) r |= (((a >>> s & 255) + (b >>> s & 255) + (c >>> s & 255) + (d >>> s & 255) + 2) / 4) << s; return r; }
    }

    // ------------------------------------------------------------ кто сейчас рисуется
    private static LivingEntity who; private static float squeeze = 1; private static Looks.Look look; private static VestItem vest, rig; private static GearItem mask, helmet;
    /** до stalzone: костюм на время отрисовки с персонажа снимают */
    private static void pre(LivingEntity e) {
        who = e; squeeze = 1; vest = rig = null; mask = helmet = null; look = null; if (e.isInvisible()) return; look = Looks.of(e); Worn.Set s = Worn.seen(e); boolean own = look != null && look.sealed();
        if (s != null) { if (look == null || look.vest() == null) { vest = StalArmor.byId(s.vest()); rig = StalArmor.byId(s.rig()); } if (!own) { mask = StalArmor.gear(s.mask()); helmet = StalArmor.gear(s.helmet()); } }
        if (vest == null) return; var k = ForgeRegistries.ITEMS.getKey(e.getItemBySlot(EquipmentSlot.CHEST).getItem()); if (k == null) return;
        String id = (k.getNamespace().equals("stalmil") ? "zm_" : "") + k.getPath(); squeeze = SUITS.has(id) ? SUITS.get(id).getAsFloat() : 1;
    }
    /** для stalface: 1 — волосы спрятаны, 2 — низ лица поджат (борода), 4 — стёкла маски вместо глаз и всё лицо поджато, 8 — головы не видно совсем */
    public static int head(LivingEntity e) {
        if (e != who) return 0; if (look != null && look.sealed()) return human(e) ? 8 : 0; int r = 0;
        if (helmet != null) r |= helmet.g.geo().equals("heavy") ? 1 | 4 : 1; if (mask != null) r |= switch (mask.g.geo()) { case "gp5" -> 1 | 4; case "baff" -> 1 | 2; case "resp" -> 2; default -> 4; }; return r;
    }
    /** торс костюма под броником: карманы на груди поджаты, чтобы не торчали сквозь плиты */
    public static ModelPart body(LivingEntity e, ModelPart b) { if (e != who || squeeze >= 1 || vest == null) return b; ModelPart r = new ModelPart(List.of(), Map.of()); r.copyFrom(b); r.zScale = b.zScale * squeeze; return r; }
    public static ModelPart[] suit(ModelPart[] b) { if (cur == null || b.length < 2) return b; ModelPart p = body(cur, b[1]); if (p == b[1]) return b; ModelPart[] r = b.clone(); r[1] = p; return r; }
    private static LivingEntity cur;
    public static void begin(Entity e) { cur = e instanceof LivingEntity l ? l : null; }
    public static void end(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, PlayerModel<?> m) { cur = null; all(ps, buf, light, e, new ModelPart[]{m.head, m.body, m.rightArm, m.leftArm, m.rightLeg, m.leftLeg}, human(e) ? bends(e) : null); }

    // ------------------------------------------------------------ всё снаряжение на теле
    private static final float HEAD = .68f, UP = -.008f, KNEE = 7.4f, ELBOW = 4.9f;
    /** bones — голова, торс, правая и левая руки, ноги; bend — сгиб локтей и коленей (рад) или null */
    public static void all(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, ModelPart[] bones, float[] bend) {
        if (e != who || e.isInvisible()) return; boolean man = human(e), self = man && ON_GPU && OnGpu.self(); double d = far(e); int l = d < 34 ? 0 : d < 300 ? 1 : 2, ov = LivingEntityRenderer.getOverlayCoords(e, 0);
        VestItem.Vest vi = vest != null ? vest.v : man && look != null && look.vest() != null ? StalArmor.LOOK.get(look.vest()) : null; if (vi != null) draw(ps, buf, light, ov, bones, bend, geo(vi.geo()), l, tex(vi.id()), -1, man, 1.7f);
        if (rig != null) draw(ps, buf, light, ov, bones, bend, geo(rig.v.geo() + (vi == null ? "" : vi.geo().startsWith("sapper") ? "_x" : "_o")), l, tex(rig.v.id()), -1, man, 1.7f);
        if (!man) { top(ps, buf, light, e, bones); return; }
        if (look != null) {
            if (look.tint() >= 0) gear(ps, buf, light, ov, bones, bend, "chemtop", l, look.tint());
            if (!self) { push = vi != null && look.back() != null && look.back().startsWith("pack") ? .034f : 0; gear(ps, buf, light, ov, bones, bend, look.back(), l, -1); push = 0; gear(ps, buf, light, ov, bones, bend, look.own(), l, -1); }
        }
        if (self) return;                                                                                       // от первого лица — ни шлема, ни маски, ни рюкзака
        if (toon) { hs = TOON; hat(ps, buf, light, ov, bones, bend, l, true); hs = HEAD; return; }
        boolean shut = helmet != null && helmet.g.geo().equals("heavy"); if (mask != null && !shut) gear(ps, buf, light, ov, bones, bend, mask.g.id(), l, -1); if (helmet != null) gear(ps, buf, light, ov, bones, bend, helmet.g.id(), l, -1);
    }
    /** кубическая голова: те же шлемы и маски, посаженные на куб (face/cube.py gear) */
    public static void top(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, ModelPart[] bones) {
        if (e != who || e.isInvisible() || mask == null && helmet == null || !bare(e)) return; double d = far(e); int l = d < 34 ? 0 : d < 300 ? 1 : 2, ov = LivingEntityRenderer.getOverlayCoords(e, 0);
        hat(ps, buf, light, ov, bones, null, l, false);
    }
    private static void hat(PoseStack ps, MultiBufferSource buf, int light, int ov, ModelPart[] bones, float[] bend, int l, boolean man) { boolean shut = helmet != null && helmet.g.geo().equals("heavy"); if (mask != null && !shut) box(ps, buf, light, ov, bones, bend, mask.g.id(), l, man); if (helmet != null) box(ps, buf, light, ov, bones, bend, helmet.g.id(), l, man); }
    private static void box(PoseStack ps, MultiBufferSource buf, int light, int ov, ModelPart[] bones, float[] bend, String id, int l, boolean man) { String g = StalArmor.SHAPE.get(id); if (g != null) draw(ps, buf, light, ov, bones, bend, geo("gear/cube/" + g), l, tex("gear/" + id), -1, man, .4f); }
    /** лицо открыто (не под шлемом самого костюма) */
    private static boolean bare(LivingEntity e) { if (modeOf == null) return false; try { int m = (int) modeOf.invoke(e); return m == 2 || m == 1 && look == null; } catch (Throwable t) { modeOf = null; return false; } }
    private static void gear(PoseStack ps, MultiBufferSource buf, int light, int ov, ModelPart[] bones, float[] bend, String id, int l, int tint) { String g = id == null ? null : StalArmor.SHAPE.get(id); if (g != null) draw(ps, buf, light, ov, bones, bend, geo("gear/" + g), l, tex("gear/" + id), tint, true, .4f); }
    private static void draw(PoseStack ps, MultiBufferSource buf, int light, int ov, ModelPart[] bones, float[] bend, Mesh[] ms, int l, ResourceLocation t, int tint, boolean man, float band) {
        if (ms.length == 0) return; Mesh g = ms[Math.min(ms.length - 1, l)]; int r = 255, gr = 255, bl = 255; if (tint >= 0) { r = Math.min(255, (tint >> 16 & 255) * 5 / 4); gr = Math.min(255, (tint >> 8 & 255) * 5 / 4); bl = Math.min(255, (tint & 255) * 5 / 4); }
        if (ON_GPU && OnGpu.draw(ps, buf, light, ov, bones, bend, g, t, r / 255f, gr / 255f, bl / 255f, man, band, l)) return;
        VertexConsumer vc = buf.getBuffer(RenderType.entityCutoutNoCull(t));
        for (int p = 0; p < g.bone.length; p++) {
            int k = g.bone[p]; if (ON_GPU && OnGpu.tucked(k)) continue; ModelPart b = bones[k]; ps.pushPose(); float sx = b.xScale, sy = b.yScale, sz = b.zScale; b.xScale = b.yScale = b.zScale = 1; b.translateAndRotate(ps); b.xScale = sx; b.yScale = sy; b.zScale = sz; if (k == 0 && man) { ps.translate(0, UP, 0); ps.scale(hs, hs, hs); }
            Matrix4f M = ps.last().pose(); Matrix3f N = ps.last().normal(); float[] a = g.v[p]; float be = bend == null || k < 2 ? 0 : bend[k]; boolean arm = k < 4; float j = arm ? ELBOW : KNEE;
            for (int i = 0; i < a.length; i += 8) {
                float y = a[i + 1], z = a[i + 2], ny = a[i + 4], nz = a[i + 5];
                if (man && ON_GPU && bend != null && k >= 1) { float[] q = P6; q[0] = a[i] * 16 + (k == 2 ? .7f : k == 3 ? -.7f : 0); q[1] = y * 16; q[2] = z * 16 + (k == 1 ? push * 16 : 0); q[3] = a[i + 3]; q[4] = ny; q[5] = nz; if (k >= 2) ru.tvink.stalface.client.Body.bent(k, bend, q, band); vc.vertex(M, q[0] / 16, q[1] / 16, q[2] / 16).color(r, gr, bl, 255).uv(a[i + 6], a[i + 7]).overlayCoords(ov).uv2(light).normal(N, q[3], q[4], q[5]).endVertex(); continue; }
                if (Math.abs(be) > 1e-3f) {                                                                      // тот же сгиб, что у тела stalface
                    float w = Math.max(0, Math.min(1, (y * 16 - j + band) / (2 * band))); if (w > 0) { double q = (arm ? -be : be) * w; float c = (float) Math.cos(q), s = (float) Math.sin(q), Y = y * 16 - j, Z = z * 16; y = (j + Y * c - Z * s) / 16; z = (Y * s + Z * c) / 16; Y = ny; ny = Y * c - nz * s; nz = Y * s + nz * c; }
                }
                vc.vertex(M, a[i], y, z).color(r, gr, bl, 255).uv(a[i + 6], a[i + 7]).overlayCoords(ov).uv2(light).normal(N, a[i + 3], ny, nz).endVertex();
            }
            ps.popPose();
        }
    }
    /** начала костей, от которых отложены вершины снаряжения (блоки) */
    private static final float[][] REST = {{0, 0}, {0, 0}, {-4.2f / 16, 1.7f / 16}, {4.2f / 16, 1.7f / 16}, {-1.95f / 16, 11.2f / 16}, {1.95f / 16, 11.2f / 16}};
    private static final float[][] BOX = {{-5f / 16, 2f / 16}, {5f / 16, 2f / 16}};                                // плечи коробочного тела
    /** наплечник сверху держится за грудь, снизу — за руку: рука поднята, а щиток не встаёт дыбом */
    private static float hang(float y) { float t = Math.max(0, Math.min(1, (3.8f - y) / 4.2f)); return .72f * t * t * (3 - 2 * t); }
    private static float push; private static final float[] P6 = new float[6];
    private static final boolean ON_GPU = net.minecraftforge.fml.ModList.get().isLoaded("stalface");
    /** через stalface: сетка лежит в видеопамяти, каждый кадр уходят только кости */
    private static final class OnGpu {
        private static final Map<Mesh, ru.tvink.stalface.client.Gpu.Mesh> ALL = new java.util.IdentityHashMap<>();
        static boolean tucked(int k) { return ru.tvink.stalface.client.Body.tucked(k); }
        static boolean self() { return ru.tvink.stalface.client.FirstPerson.drawing(); }
        static boolean draw(PoseStack ps, MultiBufferSource buf, int light, int ov, ModelPart[] bones, float[] bend, Mesh g, ResourceLocation t, float r, float gr, float b, boolean man, float band, int l) {
            if (!ru.tvink.stalface.client.Gpu.ready(buf)) return false; var m = ALL.get(g); if (m == null) ALL.put(g, m = upload(g, man));
            ru.tvink.stalface.client.Body.bones(bones, bend, true, band); if (man) ru.tvink.stalface.client.Gpu.bones[0].translate(0, UP, 0).scale(hs); else ru.tvink.stalface.client.Gpu.arms(5, 2); ru.tvink.stalface.client.Body.tuck(ps); if (push != 0) for (int i = 1; i < 7; i += 5) ru.tvink.stalface.client.Gpu.bones[i].translate(0, 0, push);
            ru.tvink.stalface.client.Gpu.d0 = ru.tvink.stalface.client.Gpu.d1 = ru.tvink.stalface.client.Gpu.d2 = 0; ru.tvink.stalface.client.Gpu.pose(ps.last(), light, ov, false, 7);
            ru.tvink.stalface.client.Gpu.draw(m, t, false, r, gr, b, l == 0 ? .5f : 0, 16, .012f, true); return true;
        }
        private static ru.tvink.stalface.client.Gpu.Mesh upload(Mesh g, boolean man) {
            int n = 0; for (float[] a : g.v) n += a.length / 8; float[] v = new float[n * 8]; byte[] b = new byte[n * 4], w = new byte[n * 4]; int[] ix = new int[n / 4 * 6]; int o = 0, k = 0;
            for (int p = 0; p < g.bone.length; p++) for (int i = 0; i < g.v[p].length; i += 8, o++) { float[] a = g.v[p]; int q = o * 8; int bn = g.bone[p]; float[] rs = !man && (bn == 2 || bn == 3) ? BOX[bn - 2] : REST[bn]; v[q] = a[i] + rs[0]; v[q + 1] = a[i + 1] + rs[1]; v[q + 2] = a[i + 2]; v[q + 3] = a[i + 6]; v[q + 4] = a[i + 7]; v[q + 5] = a[i + 3]; v[q + 6] = a[i + 4]; v[q + 7] = a[i + 5]; b[o * 4] = (byte) bn; int c = man && (bn == 2 || bn == 3) ? Math.round(255 * hang(a[i + 1] * 16)) : 0; w[o * 4] = (byte) (255 - c); b[o * 4 + 1] = 1; w[o * 4 + 1] = (byte) c; }
            for (int i = 0; i < n / 4; i++) { int a = i * 4; ix[k++] = a; ix[k++] = a + 1; ix[k++] = a + 2; ix[k++] = a; ix[k++] = a + 2; ix[k++] = a + 3; }
            return new ru.tvink.stalface.client.Gpu.Mesh(v, b, w, null, ix);
        }
    }
    private static double far(LivingEntity e) { return Minecraft.getInstance().gameRenderer.getMainCamera().getPosition().distanceToSqr(e.position()); }
    /** для stalnpc, если НПС нарисован не человеком (через отражение): {картинка, кости, вершины} или null */
    public static Object[] npc(LivingEntity e, double d) { if (e != who || vest == null) return null; Mesh[] g = geo(vest.v.geo()); if (g.length == 0) return null; Mesh m = g[Math.min(g.length - 1, d < 34 ? 0 : d < 300 ? 1 : 2)]; return new Object[]{tex(vest.v.id()), m.bone, m.v}; }
}
