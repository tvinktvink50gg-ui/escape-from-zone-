package ru.tvink.stalarms;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.PlayerModelPart;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix4f;
import org.joml.Vector3f;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.InputStream;
import java.lang.reflect.Method;
import java.util.HashMap;
import java.util.Map;

/**
 * Стиль «body»: от первого лица — та же скруглённая рука, что у персонажа от третьего лица, чуть тоньше (armScale).
 * Без костюма — тело stalzone (meshes/body_default|body_slim.bin) со скином игрока, в костюме — рука этого костюма.
 */
final class BodyArm {
    private BodyArm() {}

    /** куски меша: вершины по 8 float (позиция от плеча, нормаль, UV), кость (2 — правая рука, 3 — левая), слой (3 — внешний слой скина) */
    record Mesh(float[][] v, int[] bone, int[] layer) {}

    static final Map<String, Mesh> CACHE = new HashMap<>();
    static Method SUIT_ID;
    static boolean looked;

    static Mesh mesh(String name) {
        if (CACHE.containsKey(name)) return CACHE.get(name);
        Mesh m = null;
        try {
            var res = Minecraft.getInstance().getResourceManager().getResource(new ResourceLocation("stalzone", "meshes/" + name + ".bin"));
            if (res.isPresent()) try (InputStream raw = res.get().open(); DataInputStream in = new DataInputStream(new BufferedInputStream(raw, 1 << 16))) {
                if (in.readInt() != 0x53544D32) throw new IllegalStateException("not STM2");
                int n = in.readInt(), used = 0;
                float[][] v = new float[n][]; int[] b = new int[n], l = new int[n];
                for (int c = 0; c < n; c++) {
                    int bone = in.readByte(), layer = in.readByte(), cnt = in.readInt();
                    if (bone != 2 && bone != 3) { in.skipNBytes(cnt * 32L); continue; }
                    float[] a = new float[cnt * 8];
                    for (int i = 0; i < a.length; i++) a[i] = in.readFloat();
                    v[used] = a; b[used] = bone; l[used++] = layer;
                }
                if (used > 0) m = new Mesh(java.util.Arrays.copyOf(v, used), b, l);
            }
        } catch (Exception e) { org.slf4j.LoggerFactory.getLogger("stalarms").warn("mesh " + name, e); }
        CACHE.put(name, m);
        return m;
    }

    /** имя костюма stalzone / stalmil или null */
    static String suit(AbstractClientPlayer pl) {
        if (Dev.P != null && Dev.P.getProperty("suit") != null) return Dev.P.getProperty("suit").trim();
        ItemStack chest = pl.getItemBySlot(EquipmentSlot.CHEST);
        if (chest.isEmpty()) return null;
        try {
            if (SuitSleeve.init() && SuitSleeve.suitCls.isInstance(chest.getItem())) return "zm_" + SuitSleeve.idF.get(chest.getItem());
            if (!looked) {
                looked = true;
                SUIT_ID = Class.forName("ru.tvink.stalzone.client.SuitMeshClient").getDeclaredMethod("suitId", ItemStack.class); SUIT_ID.setAccessible(true);
            }
            return SUIT_ID == null ? null : (String) SUIT_ID.invoke(null, chest);
        } catch (Throwable t) { return null; }
    }

    /** рука на кадр: меш, картинка, скин ли это */
    record Look(Mesh m, ResourceLocation tex, boolean skin) {}
    static Look look(AbstractClientPlayer pl) {
        String id = ArmsRender.suitSleeve ? suit(pl) : null;
        Mesh m = id == null ? null : mesh(id);
        ResourceLocation tex = m == null ? null : new ResourceLocation("stalzone", "textures/suit/" + id + ".png");
        if (m != null && Minecraft.getInstance().getResourceManager().getResource(tex).isEmpty()) m = null;
        if (m != null) return new Look(m, tex, false);
        m = mesh("slim".equals(pl.getModelName()) ? "body_slim" : "body_default");
        return m == null ? null : new Look(m, pl.getSkinTextureLocation(), true);
    }
    static boolean ready(AbstractClientPlayer pl) { return look(pl) != null; }

    static final float END = 0.625f, Y_WRIST = END - 0.20f, Y_ELBOW = 0.16f;       // по длине руки: конец кисти, запястье, локоть (плечо — 0)

    /** рука тремя костями в системе камеры: плечо → локоть → запястье → конец кисти; x — ладонь/толщина (длина = масштаб) */
    static final class Arm {
        final Vector3f sh = new Vector3f(), wr = new Vector3f(), hand = new Vector3f(), x = new Vector3f(), pole = new Vector3f();
        float lu, lf, lh, sc, hx = 1;                                            // длины звеньев, толщина, знак осей (рука не зеркалится)

        static Arm of(Matrix4f m, float cx, boolean right) {
            Arm a = new Arm();
            m.transformPosition(cx, 0, 0, a.sh); m.transformPosition(cx, Y_WRIST, 0, a.wr);
            m.transformDirection(0, 1, 0, a.hand); m.transformDirection(1, 0, 0, a.x);
            float st = a.hand.length(); a.sc = a.x.length();
            a.lu = Y_ELBOW * st; a.lf = (Y_WRIST - Y_ELBOW) * st; a.lh = (END - Y_WRIST) * st;
            a.hand.div(st); a.x.div(a.sc);
            a.pole.set(right ? 0.55f : -0.55f, -1, 0.25f);
            return a;
        }
        /** свободная рука по позе ArmsAnim (правая; левая — зеркально), толщина sc */
        static Arm of(ArmsAnim.Pose p, boolean right, float sc) {
            Arm a = new Arm(); float m = right ? 1 : -1, g = sc / EmptyHands.S;
            a.sh.set(ArmsAnim.SHOULDER).mul(m * g, g, g); a.wr.set(p.w).mul(m * g, g, g);
            a.hand.set(p.h).mul(m, 1, 1).normalize(); a.x.set(p.pn).normalize().mul(1, m, m);   // ладонь правой +x, левой −x: x = pn·m, а pn зеркально
            a.pole.set(p.pole).mul(m, 1, 1);
            a.sc = sc; a.lu = 0.26f * g; a.lf = 0.25f * g; a.lh = (END - Y_WRIST) * sc;
            return a;
        }
        void lerp(Arm o, float t) {
            sh.lerp(o.sh, t); wr.lerp(o.wr, t); hand.lerp(o.hand, t).normalize(); x.lerp(o.x, t); pole.lerp(o.pole, t);
            lu += (o.lu - lu) * t; lf += (o.lf - lf) * t; lh += (o.lh - lh) * t; sc += (o.sc - sc) * t;
        }
        /** три кости: локальные (x от оси, y вдоль, z) → камера */
        Matrix4f[] bones() {
            Vector3f d = new Vector3f(wr).sub(sh); float len = Math.max(1e-4f, d.length()), full = lu + lf; d.div(len);
            float u = lu, f = lf, hh = 0, a;
            if (len >= full) { u *= len / full; f *= len / full; a = u; }          // чуть тянется, если не достаёт
            else { a = (u * u - f * f + len * len) / (2 * len); hh = (float) Math.sqrt(Math.max(0, u * u - a * a)) * Motion.smooth((full - len) / (0.05f * full)); }
            Vector3f pp = EmptyHands.perp(pole, d); if (pp.lengthSquared() < 1e-6f) pp.set(0, -1, 0); pp.normalize();
            Vector3f el = new Vector3f(sh).add(new Vector3f(d).mul(a)).add(new Vector3f(pp).mul(hh));
            Vector3f hx = EmptyHands.perp(x, hand).normalize();
            Vector3f dl = new Vector3f(wr).sub(el), du = new Vector3f(el).sub(sh);
            float l1 = du.length(), l2 = dl.length(); du.div(l1); dl.div(l2);
            Vector3f lx = EmptyHands.perp(hx, dl).normalize(), ux = EmptyHands.perp(lx, du).normalize();
            return new Matrix4f[]{bone(sh, 0, ux, du, l1 / Y_ELBOW), bone(el, Y_ELBOW, lx, dl, l2 / (Y_WRIST - Y_ELBOW)), bone(wr, Y_WRIST, hx, hand, lh / (END - Y_WRIST))};
        }
        Matrix4f bone(Vector3f o, float y0, Vector3f X, Vector3f Y, float sy) {
            Vector3f Z = new Vector3f(X).cross(Y);
            return new Matrix4f(X.x * sc, X.y * sc, X.z * sc, 0, Y.x * sy, Y.y * sy, Y.z * sy, 0, Z.x * sc, Z.y * sc, Z.z * sc, 0,
                    o.x - Y.x * sy * y0, o.y - Y.y * sy * y0, o.z - Y.z * sy * y0, 1);
        }
    }

    /** рука на оружии или одна ванильная рука (миксин PlayerRenderer) */
    static boolean render(PlayerRenderer pr, PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, boolean right) {
        boolean blk = Block.ready(buf, pl); Look lk = blk ? null : look(pl);
        if (lk == null && !blk) return false;                                      // нет stalzone — пусть рисует ваниль
        PlayerModel<AbstractClientPlayer> model = pr.getModel();
        model.attackTime = 0; model.crouching = false; model.swimAmount = 0;
        model.setupAnim(pl, 0, 0, 0, 0, 0);
        ModelPart part = right ? model.rightArm : model.leftArm;
        part.xRot = 0;
        float sx = part.xScale, sy = part.yScale, sz = part.zScale;
        part.xScale = 1; part.yScale = 1; part.zScale = 1;                       // stalzone прячет «бруски» игрока масштабом 0
        ps.pushPose();
        part.translateAndRotate(ps);
        part.xScale = sx; part.yScale = sy; part.zScale = sz;
        Arm a = Arm.of(ps.last().pose(), right ? -ArmsRender.ARM_X : ArmsRender.ARM_X, right); Vector3f end = ps.last().pose().transformPosition(new Vector3f(right ? -ArmsRender.ARM_X : ArmsRender.ARM_X, END, 0));
        ps.popPose();
        if (Motion.gunInv != null) {
            Motion.gunInv.transformPosition(a.sh);                                 // пушка сдвинулась — плечо осталось, локоть согнулся
            if (!right && GunMotion.leftW > 0.001f) a.lerp(Arm.of(GunMotion.LEFT, false, a.sc), GunMotion.leftW);
        }
        if (blk) { Block.gun(a, end, buf, light, pl, right); return true; }
        draw(lk, a, buf, light, pl, right, null);
        return true;
    }

    /** пустая рука по позе; ps — система камеры */
    static void free(PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, ArmsAnim.Pose p, boolean right) {
        if (Block.ready(buf, pl)) { Block.free(ps, buf, light, pl, p, right); return; }
        Look lk = look(pl); if (lk == null) return;
        Arm a = Arm.of(p, right, EmptyHands.S);
        Matrix4f m = ps.last().pose();
        m.transformPosition(a.sh); m.transformPosition(a.wr); m.transformDirection(a.hand); m.transformDirection(a.x); m.transformDirection(a.pole);
        draw(lk, a, buf, light, pl, right, ArmsRender.fingers ? p : null);
    }

    static final Map<ResourceLocation, Hand.Fit[]> FIT = new HashMap<>();

    /** fingers — поза пальцев свободной руки (рукав обрезан у запястья, дальше — Hand); null — рука на оружии, как была */
    static void draw(Look lk, Arm a, MultiBufferSource buf, int light, AbstractClientPlayer pl, boolean right, ArmsAnim.Pose fingers) {
        Mesh m = lk.m; boolean skin = lk.skin;
        VertexConsumer vc = buf.getBuffer(skin ? RenderType.entityTranslucent(lk.tex) : RenderType.armorCutoutNoCull(lk.tex));
        boolean sleeve = pl.isModelPartShown(right ? PlayerModelPart.RIGHT_SLEEVE : PlayerModelPart.LEFT_SLEEVE);
        int want = right ? 2 : 3, ov = OverlayTexture.NO_OVERLAY;
        float cx = right ? -ArmsRender.ARM_X : ArmsRender.ARM_X, k = ArmsRender.armScale;
        float len = 1 - (1 - k) * 0.5f;                                          // и чуть короче: конец кисти остаётся на месте
        Matrix4f[] b = a.bones();
        Hand.Fit fit = null;
        if (fingers != null && Hand.load()) {
            Hand.Fit[] ft = FIT.computeIfAbsent(lk.tex, q0 -> new Hand.Fit[2]);
            if (ft[right ? 0 : 1] == null) ft[right ? 0 : 1] = Hand.fit(lk, want);
            fit = ft[right ? 0 : 1];
            vc = buf.getBuffer(skin ? RenderType.entityTranslucent(lk.tex) : RenderType.armorCutoutNoCull(lk.tex));
        }
        Vector3f p = new Vector3f(), q = new Vector3f(), n = new Vector3f(), r = new Vector3f();
        for (int c = 0; c < m.v.length; c++) {
            if (m.bone[c] != want || skin && m.layer[c] == 3 && !sleeve) continue;
            float[] v = m.v[c];
            for (int i = 0; i < v.length; i += 8) {
                float x = (v[i] - cx) * k, y = END + (v[i + 1] - END) * len, z = v[i + 2] * k, c0 = 1;
                if (fit != null) {
                    if (fit.bareArm()) { float t = Motion.smooth((y - 0.12f) / (fit.cut() - 0.12f)); x *= 1 - 0.40f * t; z *= 1 - 0.30f * t; }
                    else { float t = Motion.smooth((y - 0.05f) / (fit.cut() - 0.05f)); x *= 1 - 0.20f * t; z *= 1 - 0.14f * t; }   // голая рука сужается к запястью
                    if (y > fit.cut()) { float t = Math.min(1, (y - fit.cut()) / 0.06f), q1 = 1 - 0.5f * t; x *= q1; z *= q1; y = fit.cut() - 0.012f * t; if (!fit.bareArm()) c0 = 1 - 0.78f * t; }   // край рукава и тень внутри
                }
                float we = Motion.smooth((y - Y_ELBOW + 0.10f) / 0.20f), wh = Motion.smooth((y - Y_WRIST + 0.045f) / 0.09f);
                float w0 = 1 - we, w2 = wh, w1 = we - wh;
                p.set(0); n.set(0);
                if (w0 > 0) { p.add(b[0].transformPosition(x, y, z, q).mul(w0)); n.add(dir(b[0], v, i, r).mul(w0)); }
                if (w1 > 0) { p.add(b[1].transformPosition(x, y, z, q).mul(w1)); n.add(dir(b[1], v, i, r).mul(w1)); }
                if (w2 > 0) { p.add(b[2].transformPosition(x, y, z, q).mul(w2)); n.add(dir(b[2], v, i, r).mul(w2)); }
                n.normalize();
                vc.vertex(p.x, p.y, p.z, c0, c0, c0, 1, v[i + 6], v[i + 7], ov, light, n.x, n.y, n.z);
            }
        }
        if (fit != null) Hand.draw(buf, b[2], fit, right, fingers.open, fingers.relaxed, fingers.grip, fit.cut() - (fit.bareArm() ? 0.02f : 0.035f), light);
    }
    /** нормаль костью (растяжение вдоль руки не считаем) */
    static Vector3f dir(Matrix4f m, float[] v, int i, Vector3f o) {
        float x = v[i + 3], y = v[i + 4], z = v[i + 5];
        float ly = (float) Math.sqrt(m.m10() * m.m10() + m.m11() * m.m11() + m.m12() * m.m12()), lx = (float) Math.sqrt(m.m00() * m.m00() + m.m01() * m.m01() + m.m02() * m.m02());
        y *= lx / ly;
        return o.set(m.m00() * x + m.m10() * y + m.m20() * z, m.m01() * x + m.m11() * y + m.m21() * z, m.m02() * x + m.m12() * y + m.m22() * z).normalize();
    }
}
