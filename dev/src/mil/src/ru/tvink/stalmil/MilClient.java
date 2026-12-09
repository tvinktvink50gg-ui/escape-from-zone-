package ru.tvink.stalmil;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.event.RenderLivingEvent;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.joml.Vector4f;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.InputStream;
import java.lang.reflect.Field;
import java.util.HashMap;
import java.util.Map;

/** Отрисовка костюмов (меш STM2 по костям) и скрытие тела игрока под костюмом. */
public final class MilClient {
    private MilClient() {}

    static final Map<String, float[][]> MESH = new HashMap<>();
    static final Map<String, int[]> BONE = new HashMap<>();
    static Model M;

    static HumanoidModel<?> model(String id) {
        if (M == null) M = new Model(LayerDefinition.create(HumanoidModel.createMesh(CubeDeformation.NONE, 0f), 64, 64).bakeRoot());
        M.id = id;
        return M;
    }

    static void load(String id) {
        if (MESH.containsKey(id)) return;
        float[][] chunks = new float[0][]; int[] bones = new int[0];
        try {
            var res = Minecraft.getInstance().getResourceManager().getResource(new ResourceLocation("stalzone", "meshes/zm_" + id + ".bin"));
            if (res.isPresent()) try (InputStream raw = res.get().open(); DataInputStream in = new DataInputStream(new BufferedInputStream(raw, 1 << 16))) {
                if (in.readInt() != 0x53544D32) throw new IllegalStateException("not STM2");
                int n = in.readInt(); chunks = new float[n][]; bones = new int[n];
                for (int c = 0; c < n; c++) {
                    bones[c] = in.readByte(); in.readByte(); int cnt = in.readInt();
                    float[] a = new float[cnt * 8];
                    for (int i = 0; i < a.length; i++) a[i] = in.readFloat();
                    chunks[c] = a;
                }
            }
        } catch (Exception e) { org.slf4j.LoggerFactory.getLogger("stalmil").error("mesh " + id, e); chunks = new float[0][]; bones = new int[0]; }
        MESH.put(id, chunks); BONE.put(id, bones);
    }

    static final class Model extends HumanoidModel<LivingEntity> {
        String id;
        Model(ModelPart root) { super(root); }

        @Override
        public void renderToBuffer(PoseStack ps, VertexConsumer vc, int light, int overlay, float r, float g, float b, float a) {
            if (BY_ZONE) return;
            load(id);
            float[][] mesh = MESH.get(id); int[] bone = BONE.get(id);
            if (mesh == null || mesh.length == 0) return;
            ModelPart[] parts = {head, body, rightArm, leftArm, rightLeg, leftLeg};
            if (young) { ps.pushPose(); ps.scale(0.5f, 0.5f, 0.5f); ps.translate(0, 1.5f, 0); }
            Vector4f p = new Vector4f(); Vector3f n = new Vector3f();
            for (int c = 0; c < mesh.length; c++) {
                ModelPart part = parts[bone[c]];
                float sx = part.xScale, sy = part.yScale, sz = part.zScale;
                part.xScale = 1; part.yScale = 1; part.zScale = 1;           // stalzone сжимает кубы игрока до нуля — костюму это не нужно
                ps.pushPose(); part.translateAndRotate(ps);
                part.xScale = sx; part.yScale = sy; part.zScale = sz;
                Matrix4f pm = ps.last().pose(); Matrix3f nm = ps.last().normal();
                float[] v = mesh[c];
                for (int i = 0; i < v.length; i += 8) {
                    pm.transform(p.set(v[i], v[i + 1], v[i + 2], 1f));
                    nm.transform(n.set(v[i + 3], v[i + 4], v[i + 5]));
                    vc.vertex(p.x(), p.y(), p.z(), r, g, b, a, v[i + 6], v[i + 7], overlay, light, n.x(), n.y(), n.z());
                }
                ps.popPose();
            }
            if (young) ps.popPose();
        }
    }

    // ------------------------------------------------------------ тело под костюмом
    static Map<Integer, ?> ACTIVE;
    static boolean looked;

    @SuppressWarnings("unchecked")
    static Map<Integer, ?> active() {
        if (!looked) {
            looked = true;
            try { Field f = Class.forName("ru.tvink.stalzone.client.SuitMeshClient").getDeclaredField("ACTIVE"); f.setAccessible(true); ACTIVE = (Map<Integer, ?>) f.get(null); }
            catch (Throwable ignored) {}
        }
        return ACTIVE;
    }

    static boolean BY_ZONE;
    static java.lang.reflect.Method MESH_M, SLIM_M, ARMOR_M;
    static java.lang.reflect.Constructor<?> ACTIVE_C;
    static Map<Integer, Object[]> HIDDEN;
    static boolean zoneReady, zoneLooked;

    @SuppressWarnings("unchecked")
    static boolean zone() {
        if (!zoneLooked) {
            zoneLooked = true;
            try {
                Class<?> c = Class.forName("ru.tvink.stalzone.client.SuitMeshClient");
                Class<?> mesh = Class.forName("ru.tvink.stalzone.client.SuitMesh");
                MESH_M = c.getDeclaredMethod("mesh", String.class); MESH_M.setAccessible(true);
                SLIM_M = c.getDeclaredMethod("slim", PlayerModel.class); SLIM_M.setAccessible(true);
                ARMOR_M = c.getDeclaredMethod("armor", LivingEntity.class); ARMOR_M.setAccessible(true);
                Class<?> act = Class.forName("ru.tvink.stalzone.client.SuitMeshClient$Active");
                ACTIVE_C = act.getDeclaredConstructor(mesh, boolean.class, boolean.class, boolean[].class, mesh); ACTIVE_C.setAccessible(true);
                java.lang.reflect.Field h = c.getDeclaredField("HIDDEN"); h.setAccessible(true); HIDDEN = (Map<Integer, Object[]>) h.get(null);
                active();
                zoneReady = ACTIVE != null;
            } catch (Throwable t) { org.slf4j.LoggerFactory.getLogger("stalmil").warn("stalzone не найден — костюмы рисуются своим способом", t); }
        }
        return zoneReady;
    }

    /** После stalzone (LOWEST): костюм отдаём рисовать самому stalzone — так же, как «Военного разведчика» (glb на видеокарте). */
    @SuppressWarnings({"unchecked", "rawtypes"})
    static void pre(RenderLivingEvent.Pre<?, ?> e) {
        BY_ZONE = false;
        LivingEntity ent = e.getEntity();
        String suf = lod(ent);
        if (!suf.isEmpty()) farZone(ent, suf);                       // костюмы, которые stalzone взял сам («Разведчик» и др.)
        ItemStack chest = ent.getItemBySlot(EquipmentSlot.CHEST);
        if (!(chest.getItem() instanceof MilSuit suit)) return;
        if (!(e.getRenderer().getModel() instanceof PlayerModel<?> m)) return;
        if (zone()) try {
            Object mesh = suf.isEmpty() ? null : MESH_M.invoke(null, "zm_" + suit.id + suf);
            if (mesh == null) mesh = MESH_M.invoke(null, "zm_" + suit.id);
            Object armor = mesh == null ? null : ARMOR_M.invoke(null, ent);
            if (armor instanceof net.minecraft.core.NonNullList list) {
                HIDDEN.put(ent.getId(), new Object[]{list, chest});
                list.set(EquipmentSlot.CHEST.getIndex(), ItemStack.EMPTY);
                boolean slim = (Boolean) SLIM_M.invoke(null, m);
                ((Map<Integer, Object>) (Map) ACTIVE).put(ent.getId(), ACTIVE_C.newInstance(mesh, false, slim, null, null));
                BY_ZONE = true;
                return;
            }
        } catch (Throwable t) { zoneReady = false; org.slf4j.LoggerFactory.getLogger("stalmil").warn("stalzone: не удалось передать костюм", t); }
        // запасной путь: тело прячем, костюм рисует наша модель брони
        Map<Integer, ?> act = active();
        if (act != null) act.remove(ent.getId());
        for (ModelPart part : new ModelPart[]{m.head, m.hat, m.body, m.jacket, m.rightArm, m.leftArm, m.rightSleeve, m.leftSleeve,
                m.rightLeg, m.leftLeg, m.rightPants, m.leftPants}) { part.xScale = 0; part.yScale = 0; part.zScale = 0; }
        if (act == null) RESTORE.put(ent.getId(), m);
    }

    static final Map<Integer, PlayerModel<?>> RESTORE = new HashMap<>();

    // ------------------------------------------------------------ уровни детализации по расстоянию
    /** «Слабый ПК» (лаунчер передаёт -Dzone.lowpc=true): упрощённые модели включаются ближе. */
    static final boolean LOW = Boolean.getBoolean("zone.lowpc");
    static final double L1 = LOW ? 8 : 12, L2 = LOW ? 18 : 28;

    static String lod(LivingEntity ent) {
        var cam = Minecraft.getInstance().gameRenderer.getMainCamera();
        if (cam == null || ent == Minecraft.getInstance().getCameraEntity()) return "";
        double d2 = ent.distanceToSqr(cam.getPosition());
        return d2 > L2 * L2 ? "_l2" : d2 > L1 * L1 ? "_l1" : "";
    }

    static java.lang.reflect.Method SUITID_M;
    static java.lang.reflect.Method[] ACT_GET;

    /** stalzone уже поставил полный костюм — подменяем на упрощённый вариант, если он есть. */
    static void farZone(LivingEntity ent, String suf) {
        if (!zone()) return;
        try {
            Object[] hid = HIDDEN.get(ent.getId());
            Object act = ACTIVE.get(ent.getId());
            if (hid == null || act == null || !(hid[1] instanceof ItemStack st) || st.getItem() instanceof MilSuit) return;
            if (SUITID_M == null) {
                SUITID_M = Class.forName("ru.tvink.stalzone.client.SuitMeshClient").getDeclaredMethod("suitId", ItemStack.class); SUITID_M.setAccessible(true);
                Class<?> a = act.getClass(); ACT_GET = new java.lang.reflect.Method[]{a.getDeclaredMethod("body"), a.getDeclaredMethod("slim"), a.getDeclaredMethod("outer"), a.getDeclaredMethod("head")};
                for (var m : ACT_GET) m.setAccessible(true);
            }
            Object name = SUITID_M.invoke(null, st);
            if (name == null) return;
            Object mesh = MESH_M.invoke(null, name + suf);
            if (mesh == null) return;
            @SuppressWarnings("unchecked") Map<Integer, Object> am = (Map<Integer, Object>) (Map<?, ?>) ACTIVE;
            am.put(ent.getId(), ACTIVE_C.newInstance(mesh, ACT_GET[0].invoke(act), ACT_GET[1].invoke(act), ACT_GET[2].invoke(act), ACT_GET[3].invoke(act)));
        } catch (Throwable ignored) {}
    }

    /** Рука от первого лица: вместо кожи — рукав костюма. */
    static void arm(net.minecraftforge.client.event.RenderArmEvent e) {
        net.minecraft.world.entity.player.Player pl = e.getPlayer();
        ItemStack chest = pl.getItemBySlot(EquipmentSlot.CHEST);
        if (!(chest.getItem() instanceof MilSuit suit)) return;
        load(suit.id);
        float[][] mesh = MESH.get(suit.id); int[] bone = BONE.get(suit.id);
        if (mesh == null || mesh.length == 0) return;
        Object r = Minecraft.getInstance().getEntityRenderDispatcher().getRenderer(pl);
        if (!(r instanceof net.minecraft.client.renderer.entity.player.PlayerRenderer pr)) return;
        PlayerModel<net.minecraft.client.player.AbstractClientPlayer> m = pr.getModel();
        boolean right = e.getArm() == net.minecraft.world.entity.HumanoidArm.RIGHT;
        m.attackTime = 0; m.crouching = false; m.swimAmount = 0;
        m.setupAnim((net.minecraft.client.player.AbstractClientPlayer) pl, 0, 0, 0, 0, 0);
        ModelPart part = right ? m.rightArm : m.leftArm; part.xRot = 0;
        int want = right ? 2 : 3;
        PoseStack ps = e.getPoseStack();
        VertexConsumer vc = e.getMultiBufferSource().getBuffer(net.minecraft.client.renderer.RenderType.armorCutoutNoCull(
                new ResourceLocation("stalzone", "textures/suit/zm_" + suit.id + ".png")));
        float sx = part.xScale, sy = part.yScale, sz = part.zScale;
        part.xScale = 1; part.yScale = 1; part.zScale = 1;
        ps.pushPose(); part.translateAndRotate(ps);
        part.xScale = sx; part.yScale = sy; part.zScale = sz;
        Matrix4f pm = ps.last().pose(); Matrix3f nm = ps.last().normal();
        Vector4f p = new Vector4f(); Vector3f n = new Vector3f();
        int overlay = net.minecraft.client.renderer.texture.OverlayTexture.NO_OVERLAY;
        for (int c = 0; c < mesh.length; c++) {
            if (bone[c] != want) continue;
            float[] v = mesh[c];
            for (int i = 0; i < v.length; i += 8) {
                pm.transform(p.set(v[i], v[i + 1], v[i + 2], 1f));
                nm.transform(n.set(v[i + 3], v[i + 4], v[i + 5]));
                vc.vertex(p.x(), p.y(), p.z(), 1, 1, 1, 1, v[i + 6], v[i + 7], overlay, e.getPackedLight(), n.x(), n.y(), n.z());
            }
        }
        ps.popPose();
        e.setCanceled(true);
    }

    static void post(RenderLivingEvent.Post<?, ?> e) {
        BY_ZONE = false;
        PlayerModel<?> m = RESTORE.remove(e.getEntity().getId());
        if (m != null) for (ModelPart part : new ModelPart[]{m.head, m.hat, m.body, m.jacket, m.rightArm, m.leftArm, m.rightSleeve, m.leftSleeve,
                m.rightLeg, m.leftLeg, m.rightPants, m.leftPants}) { part.xScale = 1; part.yScale = 1; part.zScale = 1; }
    }
}
