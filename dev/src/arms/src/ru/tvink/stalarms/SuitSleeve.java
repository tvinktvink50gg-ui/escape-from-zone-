package ru.tvink.stalarms;

import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.Item;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.joml.Vector4f;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.Map;

/**
 * Рукав надетого костюма stalmil (его меш руки zm_&lt;id&gt;.bin) — но без кисти: перчатку рисуем свою, с пальцами.
 * stalmil — отдельный мод, поэтому через отражение: если его нет или он поменялся — просто рисуем куртку.
 */
final class SuitSleeve {
    private SuitSleeve() {}

    static boolean looked, ok;
    static Class<?> suitCls;
    static Field idF;
    static Method loadM;
    static Map<String, float[][]> MESH;
    static Map<String, int[]> BONE;

    @SuppressWarnings("unchecked")
    static boolean init() {
        if (looked) return ok;
        looked = true;
        try {
            suitCls = Class.forName("ru.tvink.stalmil.MilSuit");
            idF = suitCls.getDeclaredField("id"); idF.setAccessible(true);
            Class<?> mc = Class.forName("ru.tvink.stalmil.MilClient");
            loadM = mc.getDeclaredMethod("load", String.class); loadM.setAccessible(true);
            Field m = mc.getDeclaredField("MESH"); m.setAccessible(true); MESH = (Map<String, float[][]>) m.get(null);
            Field b = mc.getDeclaredField("BONE"); b.setAccessible(true); BONE = (Map<String, int[]>) b.get(null);
            ok = true;
        } catch (Throwable t) { ok = false; }
        return ok;
    }

    /** @param cutY ниже этой отметки (к кисти) треугольники костюма не рисуем — там наша перчатка */
    static boolean render(AbstractClientPlayer pl, boolean right, Matrix4f pm, Matrix3f nm, MultiBufferSource buf, int light, int ov, float cutY) {
        Item chest = pl.getItemBySlot(EquipmentSlot.CHEST).getItem();
        if (!init() || !suitCls.isInstance(chest)) return false;
        try {
            String id = (String) idF.get(chest);
            loadM.invoke(null, id);
            float[][] mesh = MESH.get(id); int[] bone = BONE.get(id);
            if (mesh == null || mesh.length == 0) return false;
            int want = right ? 2 : 3;
            VertexConsumer vc = buf.getBuffer(RenderType.armorCutoutNoCull(new ResourceLocation("stalzone", "textures/suit/zm_" + id + ".png")));
            Vector4f p = new Vector4f(); Vector3f n = new Vector3f();
            for (int c = 0; c < mesh.length; c++) {
                if (bone[c] != want) continue;
                float[] v = mesh[c];
                for (int q = 0; q < v.length; q += 32) {                      // квад = 4 вершины × 8 float
                    if (v[q + 1] > cutY && v[q + 9] > cutY && v[q + 17] > cutY && v[q + 25] > cutY) continue;
                    for (int i = q; i < q + 32; i += 8) {
                        pm.transform(p.set(v[i], v[i + 1], v[i + 2], 1f));
                        nm.transform(n.set(v[i + 3], v[i + 4], v[i + 5]));
                        vc.vertex(p.x(), p.y(), p.z(), 1, 1, 1, 1, v[i + 6], v[i + 7], ov, light, n.x(), n.y(), n.z());
                    }
                }
            }
            return true;
        } catch (Throwable t) { return false; }
    }
}
