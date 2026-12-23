package ru.tvink.stalface.client;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.registries.ForgeRegistries;

import java.util.List;
import java.util.Map;

/** Кому какое лицо, снята ли маска; моргание и взгляд. */
public final class Faces {
    private Faces() {}

    /** NONE — лица нет; SKIN — вместо кубика скина (шлем костюма остаётся); OPEN — маска и капюшон костюма сняты */
    enum Mode { NONE, SKIN, OPEN }
    private static Mode cur = Mode.NONE;
    private static final ModelPart ZERO = new ModelPart(List.of(), Map.of());
    static { ZERO.xScale = ZERO.yScale = ZERO.zScale = 1e-3f; ZERO.y = 1e6f; }   // за край мира: glTF-рисовальщик нулевой размер не понимает

    static int id(LivingEntity e) { return Math.floorMod(e.getUUID().hashCode(), Conf.count); }

    private static LivingEntity who; private static Mode whoMode = Mode.NONE;
    /** до stalzone: на время отрисовки он убирает костюм с персонажа, позже его уже не узнать */
    static void pre(net.minecraftforge.client.event.RenderLivingEvent.Pre<?, ?> ev) { who = ev.getEntity(); whoMode = look(who); }
    static Mode mode(LivingEntity e) { return e == who ? whoMode : look(e); }

    private static Mode look(LivingEntity e) {
        if (!Conf.on || e.isInvisible() || !(e instanceof Player) && !isNpc(e)) return Mode.NONE;
        var st = e.getItemBySlot(EquipmentSlot.CHEST); var k = ForgeRegistries.ITEMS.getKey(st.getItem());
        if (st.isEmpty() || k == null || !k.getNamespace().equals("stalmil")) return Mode.SKIN;
        if (!Conf.open(k.getPath())) return Mode.NONE;
        return e instanceof Player ? (Conf.playerOpen ? Mode.OPEN : Mode.NONE) : Math.floorMod(e.getUUID().getLeastSignificantBits() >> 8, 100) < Conf.npcOpen ? Mode.OPEN : Mode.NONE;
    }
    static boolean isNpc(Entity e) { var k = ForgeRegistries.ENTITY_TYPES.getKey(e.getType()); return k != null && k.getNamespace().equals("stalnpc"); }

    public static void begin(Entity e) { cur = e instanceof LivingEntity l ? mode(l) : Mode.NONE; }
    public static void cancel() { cur = Mode.NONE; }
    public static void end(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, ModelPart head) {
        Mode m = cur; cur = Mode.NONE;
        if (m != Mode.NONE) draw(ps, buf, light, e, head);
    }
    private static ModelPart[] cut(ModelPart[] b) { ModelPart[] r = b.clone(); r[0] = ZERO; return r; }
    /** сетка .bin: голова скина рисуется отдельно (only = 0) или вместе с телом скина */
    public static ModelPart[] mesh(ModelPart[] b, ResourceLocation tex, int only) { return cur != Mode.NONE && (only == 0 || tex != null && !tex.getPath().startsWith("textures/suit/")) || cur == Mode.OPEN ? cut(b) : b; }
    public static ModelPart[] suit(ModelPart[] b) { return cur == Mode.OPEN ? cut(b) : b; }

    // ------------------------------------------------------------ для stalnpc (через отражение)
    /** 0 — лица нет, 1 — вместо головы скина, 2 — и голова костюма снята */
    public static int modeOf(LivingEntity e) { return mode(e).ordinal(); }

    public static void draw(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, ModelPart head) {
        Head h = Head.of(id(e)); if (h == null) return;
        var mc = Minecraft.getInstance(); Vec3 c = mc.gameRenderer.getMainCamera().getPosition(); double d = c.distanceToSqr(e.getX(), e.getEyeY(), e.getZ());
        int l = d < 7 * 7 ? 0 : d < 16 * 16 ? 1 : 2;
        float t = e.tickCount + mc.getPartialTick(), blink = 0, yaw = 0, pitch = 0; int s = e.getId() * 7919;
        if (e.isDeadOrDying()) blink = 1;
        else if (l == 0) {
            // моргание раз в 2–5 с, иногда дважды; взгляд перескакивает, как у живого
            int p = 70, n = Mth.floor(t / p); float a = t - n * p - r(s, n) * 55, b = r(s, n + 5000) < .2f ? a - 7 : -1;
            blink = Math.max(lid(a), lid(b));
            float g = 26, u = t + r(s, 3) * 26; int k = Mth.floor(u / g); float f = Mth.clamp((u - k * g) / 1.6f, 0, 1);
            yaw = Mth.lerp(f, look(s, k - 1), look(s, k)); pitch = Mth.lerp(f, look(s + 11, k - 1), look(s + 11, k)) * .45f;
        }
        ps.pushPose();
        float sx = head.xScale, sy = head.yScale, sz = head.zScale; head.xScale = head.yScale = head.zScale = 1;
        head.translateAndRotate(ps); head.xScale = sx; head.yScale = sy; head.zScale = sz;
        h.draw(ps, buf, light, LivingEntityRenderer.getOverlayCoords(e, 0), l, blink, yaw, pitch);
        ps.popPose();
    }
    private static float lid(float a) { return a < 0 || a > 4.5f ? 0 : a < 1.4f ? a / 1.4f : a < 2.2f ? 1 : 1 - (a - 2.2f) / 2.3f; }
    private static float look(int s, int k) { return r(s, k) < .45f ? 0 : (r(s + 1, k) - .5f) * .5f; }
    private static float r(int s, int k) { int h = s * 374761393 + k * 668265263; h = (h ^ h >>> 13) * 1274126177; return ((h ^ h >>> 16) & 0xFFFF) / 65536f; }
}
