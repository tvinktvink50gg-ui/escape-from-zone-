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
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.joml.Vector4f;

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

    static boolean render(PlayerRenderer pr, PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, boolean right) {
        String id = ArmsRender.suitSleeve ? suit(pl) : null;
        Mesh m = id == null ? null : mesh(id);
        ResourceLocation tex = m == null ? null : new ResourceLocation("stalzone", "textures/suit/" + id + ".png");
        if (m != null && Minecraft.getInstance().getResourceManager().getResource(tex).isEmpty()) m = null;
        boolean skin = m == null;
        if (skin) {
            m = mesh("slim".equals(pl.getModelName()) ? "body_slim" : "body_default");
            if (m == null) return false;                                        // нет stalzone — пусть рисует ваниль
            tex = pl.getSkinTextureLocation();
        }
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
        Matrix4f pm = ps.last().pose(); Matrix3f nm = ps.last().normal();
        VertexConsumer vc = buf.getBuffer(skin ? RenderType.entityTranslucent(tex) : RenderType.armorCutoutNoCull(tex));
        boolean sleeve = pl.isModelPartShown(right ? PlayerModelPart.RIGHT_SLEEVE : PlayerModelPart.LEFT_SLEEVE);
        int want = right ? 2 : 3, ov = OverlayTexture.NO_OVERLAY;
        float cx = right ? -ArmsRender.ARM_X : ArmsRender.ARM_X, k = ArmsRender.armScale, end = 0.625f;
        float len = 1 - (1 - k) * 0.5f;                                          // и чуть короче: конец кисти остаётся на месте
        Vector4f p = new Vector4f(); Vector3f n = new Vector3f();
        for (int c = 0; c < m.v.length; c++) {
            if (m.bone[c] != want || skin && m.layer[c] == 3 && !sleeve) continue;
            float[] v = m.v[c];
            for (int i = 0; i < v.length; i += 8) {
                pm.transform(p.set(cx + (v[i] - cx) * k, end + (v[i + 1] - end) * len, v[i + 2] * k, 1f));
                nm.transform(n.set(v[i + 3], v[i + 4], v[i + 5])).normalize();
                vc.vertex(p.x(), p.y(), p.z(), 1, 1, 1, 1, v[i + 6], v[i + 7], ov, light, n.x(), n.y(), n.z());
            }
        }
        ps.popPose();
        return true;
    }
}
