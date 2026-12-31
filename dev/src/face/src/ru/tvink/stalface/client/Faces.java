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

    /** внешность — от номера существа; у тела убитого НПС номер прежнего хозяина зашит в UUID (stalnpc CorpseHook) */
    static int seed(LivingEntity e) { var u = e.getUUID(); return (u.getMostSignificantBits() & 0xFFFFFFFF00000000L) == 0x534E504300000000L ? (int) ((u.getMostSignificantBits() & 0xFFFFFFFFL) >>> 1) : u.hashCode() & 0x7FFFFFFF; }
    static int id(LivingEntity e) { return seed(e) % Conf.count; }
    static boolean corpse(LivingEntity e) { return e.getClass().getName().contains("orpse"); }

    private static LivingEntity who; private static Mode whoMode = Mode.NONE; private static boolean whoCover;
    /** до stalzone: на время отрисовки он убирает костюм с персонажа, позже его уже не узнать */
    static void pre(net.minecraftforge.client.event.RenderLivingEvent.Pre<?, ?> ev) { who = ev.getEntity(); whoMode = look(who); whoWear = wear(who, whoMode); whoCover = cover(who, whoWear); }
    static Mode mode(LivingEntity e) { return e == who ? whoMode : look(e); }

    // ------------------------------------------------------------ «Броня Зоны» (stalarmor): во что одет костюм и что на голове
    private static java.lang.invoke.MethodHandle wearOf, headOf;
    static { if (net.minecraftforge.fml.ModList.get().isLoaded("stalarmor")) try { var l = java.lang.invoke.MethodHandles.publicLookup(); wearOf = l.unreflect(Class.forName("ru.tvink.stalarmor.Looks").getMethod("wear", net.minecraft.world.item.ItemStack.class)); headOf = l.unreflect(Class.forName("ru.tvink.stalarmor.client.Vests").getMethod("head", LivingEntity.class)); } catch (Throwable t) { ru.tvink.stalface.StalFace.LOG.warn("stalarmor: костюмы по-старому", t); wearOf = headOf = null; } }
    private static String suitWear(net.minecraft.world.item.ItemStack s) { if (wearOf == null) return null; try { return (String) wearOf.invoke(s); } catch (Throwable t) { wearOf = null; return null; } }
    private static int headFlags(LivingEntity e) { if (headOf == null) return 0; try { return (int) headOf.invoke(e); } catch (Throwable t) { headOf = null; return 0; } }

    /** формы надетого на голову через «+» и их сетки (stalarmor): под них поджимается кожа */
    private static java.lang.invoke.MethodHandle onOf, geoOf;
    static { if (headOf != null) try { var l = java.lang.invoke.MethodHandles.publicLookup(); Class<?> c = Class.forName("ru.tvink.stalarmor.client.Vests"); onOf = l.unreflect(c.getMethod("worn", LivingEntity.class)); geoOf = l.unreflect(c.getMethod("wornGeo", String.class, int.class)); } catch (Throwable t) { onOf = geoOf = null; } }
    private static String worn(LivingEntity e) { if (onOf == null) return null; try { return (String) onOf.invoke(e); } catch (Throwable t) { onOf = null; return null; } }
    @SuppressWarnings("unchecked") static List<float[]> gearGeo(String on, int l) { try { return (List<float[]>) geoOf.invoke(on, l); } catch (Throwable t) { return List.of(); } }
    /** низ шеи: насколько точка снаряжения держится за грудь и где эта кость (в осях головы); false — человека тут нет */
    public static float neck(float y, float z) { return Head.neck(y, z); }
    public static boolean neckBone(LivingEntity e, org.joml.Matrix4f out) { if (breastOf != e || !human(e)) return false; out.set(neckBase).scale(.90f, 1, .84f); return true; }

    // ------------------------------------------------------------ закрыта ли кожа: перчатки и горловина
    private static final java.util.Set<String> PLAIN = java.util.Set.of("olive", "denim", "brown", "sweater", "plaid", "worker", "telnik", "bandit"); private static java.lang.invoke.MethodHandle lookOf, lookVest, lookOwn, lookBack;
    static { if (net.minecraftforge.fml.ModList.get().isLoaded("stalarmor")) try { var l = java.lang.invoke.MethodHandles.publicLookup(); Class<?> c = Class.forName("ru.tvink.stalarmor.Looks"), r = Class.forName("ru.tvink.stalarmor.Looks$Look"); lookOf = l.unreflect(c.getMethod("of", net.minecraft.world.item.ItemStack.class)); lookVest = l.unreflect(r.getMethod("vest")); lookOwn = l.unreflect(r.getMethod("own")); lookBack = l.unreflect(r.getMethod("back")); } catch (Throwable t) { lookOf = null; } }
    /** военная форма, броня в составе костюма, экзоскелет, герметичный костюм — кожа закрыта вся, кроме лица; простая куртка — нет */
    private static boolean cover(LivingEntity e, String wear) {
        if (wear == null) return false; var st = e.getItemBySlot(EquipmentSlot.CHEST); if (st.isEmpty()) return false; if (!PLAIN.contains(wear)) return true;
        if (lookOf != null) try { Object o = lookOf.invoke(st); return o != null && (lookVest.invoke(o) != null || lookOwn.invoke(o) != null || lookBack.invoke(o) instanceof String b && b.startsWith("exo")); } catch (Throwable t) { lookOf = null; } return false;
    }
    static boolean covered() { return who != null && whoCover; }
    static boolean covered(LivingEntity e) { return e == who ? whoCover : cover(e, wear(e)); }

    private static Mode look(LivingEntity e) {
        if (!Conf.on || e.isInvisible() || !(e instanceof Player) && !isNpc(e)) return Mode.NONE;
        var st = e.getItemBySlot(EquipmentSlot.CHEST); if (suitWear(st) != null) return Mode.OPEN; var k = ForgeRegistries.ITEMS.getKey(st.getItem());
        if (st.isEmpty() || k == null || !k.getNamespace().equals("stalmil")) return Mode.SKIN;
        if (!Conf.open(k.getPath())) return Mode.NONE;
        return e instanceof Player && (e.getUUID().getMostSignificantBits() >>> 32) != 0x534E5043L ? (Conf.playerOpen ? Mode.OPEN : Mode.NONE) : (seed(e) >> 8) % 100 < Conf.npcOpen ? Mode.OPEN : Mode.NONE;
    }
    static boolean isNpc(Entity e) { var k = ForgeRegistries.ENTITY_TYPES.getKey(e.getType()); return k != null && k.getNamespace().equals("stalnpc"); }

    // ------------------------------------------------------------ одежда
    private static final String[] WEAR = {"olive", "denim", "brown", "sweater", "plaid", "camo", "worker", "navy", "telnik", "bandit"};
    private static String whoWear;
    /** что надето на человека вместо коробочного тела: по костюму (если маска снята) или по номеру игрока; null — тело прежнее */
    static String wear(LivingEntity e) { return e == who ? whoWear : wear(e, look(e)); }
    private static String wear(LivingEntity e, Mode m) {
        if (m == Mode.NONE) return null; var st = e.getItemBySlot(EquipmentSlot.CHEST); int h = (seed(e) >>> 5) % 997;
        if (st.isEmpty()) return WEAR[h % WEAR.length]; String sw = suitWear(st); if (sw != null) return sw; if (m != Mode.OPEN) return null; String k = ForgeRegistries.ITEMS.getKey(st.getItem()).getPath(); int n = Character.isDigit(k.charAt(k.length() - 1)) ? k.charAt(k.length() - 1) - '1' : 0;
        String[] w = k.startsWith("bandit") ? new String[]{"bandit", "brown", "plaid", "bandit", "telnik", "worker"} : k.startsWith("merc") ? new String[]{"navy", "sweater", "navy", "camo"} : k.startsWith("loner") ? new String[]{"olive", "camo", "denim", "sweater", "brown", "olive", "plaid"} : new String[]{"camo"}; return w[n % w.length];
    }
    /** одежда существа без оглядки на то, кто сейчас рисуется */
    static String wearOf(LivingEntity e) { return wear(e); }
    static boolean human() { return cur != Mode.NONE && who != null && whoWear != null; }
    /** нарисовать тело: кости по порядку — голова, торс, правая и левая руки, ноги */
    public static boolean body(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, ModelPart[] bones, float[] bend) { boolean g = TaczLink.gun(e.getMainHandItem()) && !corpse(e) && e.deathTime <= 0; return body(ps, buf, light, e, bones, bend, g ? 1 : e.getMainHandItem().isEmpty() || corpse(e) ? .25f : .85f, g ? 1 : .25f); }
    private static final org.joml.Matrix4f breast = new org.joml.Matrix4f(); private static LivingEntity breastOf;
    /** квадрат расстояния до глаз; у лежащего тела (мод corpse) своего места в мире нет — тогда по тому, где его рисуют */
    private static double near(PoseStack ps, double d) { org.joml.Matrix4f m = ps.last().pose(); return Math.min(d, m.m30() * m.m30() + m.m31() * m.m31() + m.m32() * m.m32()); }
    static boolean body(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, ModelPart[] bones, float[] bend, float fr, float fl) {
        String w = wear(e); Body b = w == null ? null : Body.of(w); if (b == null) return false; double d = near(ps, Minecraft.getInstance().gameRenderer.getMainCamera().getPosition().distanceToSqr(e.getX(), e.getY() + 1, e.getZ()));
        b.draw(ps, buf, light, LivingEntityRenderer.getOverlayCoords(e, 0), d < 64 ? 0 : d < 300 ? 1 : 2, bones, bend, fr, fl, id(e), w, TaczLink.id(e.getMainHandItem())); breast.set(Body.local(bones[1])); breastOf = e; return true;
    }

    public static void begin(Entity e) { cur = e instanceof LivingEntity l ? mode(l) : Mode.NONE; }
    public static void cancel() { cur = Mode.NONE; }
    public static void end(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, net.minecraft.client.model.PlayerModel<?> p) {
        Mode m = cur; cur = Mode.NONE; if (m == Mode.NONE) return;
        body(ps, buf, light, e, new ModelPart[]{p.head, p.body, p.rightArm, p.leftArm, p.rightLeg, p.leftLeg}, PlayerAnim.bend(e)); if (!FirstPerson.now) draw(ps, buf, light, e, p.head);
    }
    private static ModelPart[] cut(ModelPart[] b) { ModelPart[] r = b.clone(); r[0] = ZERO; return r; }
    /** сетка .bin: голова скина рисуется отдельно (only = 0) или вместе с телом скина */
    public static ModelPart[] mesh(ModelPart[] b, ResourceLocation tex, int only) { return cur != Mode.NONE && (only == 0 || tex != null && !tex.getPath().startsWith("textures/suit/")) || cur == Mode.OPEN ? cut(b) : b; }
    /** рисуется человек в одежде — прежнее тело и костюм не нужны */
    public static boolean hide(boolean mesh, ResourceLocation tex, int only) { return human() && (!mesh || only != 0); }
    public static boolean human(LivingEntity e) { return wear(e) != null; }
    public static ModelPart[] suit(ModelPart[] b) { return cur == Mode.OPEN ? cut(b) : b; }

    // ------------------------------------------------------------ для stalnpc (через отражение)
    /** 0 — лица нет, 1 — вместо головы скина, 2 — и голова костюма снята */
    public static int modeOf(LivingEntity e) { return mode(e).ordinal(); }

    /** сгибы локтей и коленей игрока — для снаряжения */
    public static float[] bends(LivingEntity e) { return PlayerAnim.bend(e); }
    /** ванильный слой брони на человеке не нужен: костюм уже нарисован одеждой */
    public static boolean noArmor(LivingEntity e, EquipmentSlot s) { return s == EquipmentSlot.CHEST && e == who && whoWear != null; }

    static final float HEAD = .60f, UP = -.046f;
    /** во сколько раз голова меньше кукольной: шлемы и маски stalarmor садятся по ней */
    public static float headScale() { return HEAD; }
    /** рост: множитель из настроек */
    public static float size(LivingEntity e) { return human(e) ? Conf.size : 1; }
    /** кто рисуется прямо сейчас */
    static LivingEntity current() { return who; }
    static boolean drawing(LivingEntity e) { return e == who; }
    static void done() { who = null; whoWear = null; whoCover = false; whoMode = Mode.NONE; }

    private static final org.joml.Matrix4f neckBase = new org.joml.Matrix4f();
    public static void draw(PoseStack ps, MultiBufferSource buf, int light, LivingEntity e, ModelPart head) {
        int fl = headFlags(e); if ((fl & 8) != 0) return; Head h = Head.of(id(e)); if (h == null) return;
        var mc = Minecraft.getInstance(); Vec3 c = mc.gameRenderer.getMainCamera().getPosition(); double d = near(ps, c.distanceToSqr(e.getX(), e.getEyeY(), e.getZ()));
        int l = d < 64 ? 0 : d < 300 ? 1 : 2;
        float t = e.tickCount + mc.getPartialTick(), blink = 0, yaw = 0, pitch = 0; int s = e.getId() * 7919;
        if (e.isDeadOrDying() || corpse(e)) blink = 1;
        else if (l == 0) {
            // моргание раз в 2–5 с, иногда дважды; взгляд перескакивает, как у живого
            int p = 70, n = Mth.floor(t / p); float a = t - n * p - r(s, n) * 55, b = r(s, n + 5000) < .2f ? a - 7 : -1;
            blink = Math.max(lid(a), lid(b));
            float g = 26, u = t + r(s, 3) * 26; int k = Mth.floor(u / g); float f = Mth.clamp((u - k * g) / 1.6f, 0, 1);
            yaw = Mth.lerp(f, look(s, k - 1), look(s, k)); pitch = Mth.lerp(f, look(s + 11, k - 1), look(s + 11, k)) * .45f;
        }
        // низ шеи остаётся у ворота
        if (human(e) && breastOf == e) { var r = new org.joml.Matrix4f().translation(0, UP, 0).scale(HEAD); Head.chest.set(Body.local(head)).mul(r).invert().mul(breast).mul(r); neckBase.set(Head.chest); if (covered(e)) Head.chest.scale(.74f, 1, .70f); else Head.chest.scale(.90f, 1, .84f); } else Head.chest.identity();
        ps.pushPose();
        float sx = head.xScale, sy = head.yScale, sz = head.zScale; head.xScale = head.yScale = head.zScale = 1;
        head.translateAndRotate(ps); head.xScale = sx; head.yScale = sy; head.zScale = sz;
        if (human(e)) { ps.translate(0, UP, 0); ps.scale(HEAD, HEAD, HEAD); }                                 // у человека голова не кукольная
        h.draw(ps, buf, light, LivingEntityRenderer.getOverlayCoords(e, 0), l, blink, yaw, pitch, fl, human(e) ? worn(e) : null); if (covered(e) && human(e)) { Arm.Fit f = Arm.fit(wear(e), true); if (breastOf == e) Head.chest.set(neckBase).scale(.90f, 1, .84f); Head.snood(ps, buf, light, LivingEntityRenderer.getOverlayCoords(e, 0), l, f.r() * 1.1f, f.g() * 1.1f, f.b() * 1.1f); }
        ps.popPose();
    }
    private static float lid(float a) { return a < 0 || a > 4.5f ? 0 : a < 1.4f ? a / 1.4f : a < 2.2f ? 1 : 1 - (a - 2.2f) / 2.3f; }
    private static float look(int s, int k) { return r(s, k) < .45f ? 0 : (r(s + 1, k) - .5f) * .5f; }
    private static float r(int s, int k) { int h = s * 374761393 + k * 668265263; h = (h ^ h >>> 13) * 1274126177; return ((h ^ h >>> 16) & 0xFFFF) / 65536f; }
}
