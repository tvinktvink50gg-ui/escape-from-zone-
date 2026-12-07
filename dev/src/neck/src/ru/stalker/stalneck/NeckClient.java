package ru.stalker.stalneck;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RenderLivingEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.ForgeRegistries;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.HashMap;
import java.util.Map;

/**
 * Кольцевая «юбка» между головой и телом. Каждая вершина задана один раз в позе покоя (у головы и тела
 * общая точка вращения — шея), затем пересчитывается матрицами обеих костей и смешивается по высоте:
 * верх идёт за головой, низ — за телом, середина тянется.
 */
public final class NeckClient {
    private NeckClient() {}

    /** Параметры шеи костюма (в пикселях модели, ось Y вверх, шея на y=24, перед — -z). */
    record Neck(ResourceLocation tex, float topY, float topCz, float topRx, float topRz,
                float botY, float botCz, float botRx, float botRz, float bulge) {}

    static final Map<String, Neck> NECKS = new HashMap<>();
    static {
        NECKS.put("stalarts:milscout", new Neck(new ResourceLocation(StalNeck.MODID, "textures/neck/milscout.png"),
                25.0f, 0.3f, 4.5f, 4.1f, 23.6f, 0.3f, 4.6f, 2.7f, 0.3f));
    }

    static final Map<Integer, Neck> ACTIVE = new HashMap<>();
    static final int SEG = 28, LV = 5;

    static void init(IEventBus mod) {
        mod.addListener(NeckClient::layers);
        // раньше, чем мод костюмов временно снимает нагрудник на время отрисовки
        MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, false, RenderLivingEvent.Pre.class, NeckClient::pre);
        MinecraftForge.EVENT_BUS.addListener(EventPriority.LOWEST, true, RenderLivingEvent.Post.class, e -> ACTIVE.remove(e.getEntity().getId()));
    }

    static void pre(RenderLivingEvent.Pre<?, ?> e) {
        LivingEntity ent = e.getEntity();
        ItemStack chest = ent.getItemBySlot(EquipmentSlot.CHEST);
        if (chest.isEmpty()) { ACTIVE.remove(ent.getId()); return; }
        ResourceLocation id = ForgeRegistries.ITEMS.getKey(chest.getItem());
        Neck n = id == null ? null : NECKS.get(id.toString());
        if (n == null) ACTIVE.remove(ent.getId()); else ACTIVE.put(ent.getId(), n);
    }

    @SuppressWarnings({"rawtypes", "unchecked"})
    static void layers(EntityRenderersEvent.AddLayers e) {
        for (String skin : e.getSkins()) {
            LivingEntityRenderer r = e.getSkin(skin);
            if (r != null) r.addLayer(new NeckLayer(r));
        }
        for (EntityType<?> t : ForgeRegistries.ENTITY_TYPES.getValues()) {
            ResourceLocation id = ForgeRegistries.ENTITY_TYPES.getKey(t);
            if (id == null || !(id.getNamespace().equals("stalnpc") || id.getNamespace().equals("tacznpcs"))) continue;
            try {
                EntityRenderer<?> r = e.getRenderer((EntityType) t);
                if (r instanceof LivingEntityRenderer lr && lr.getModel() instanceof PlayerModel) lr.addLayer(new NeckLayer(lr));
            } catch (Exception ignored) {}
        }
    }

    /** Матрица кости как в ModelPart.translateAndRotate, без масштаба. */
    static Matrix4f boneMatrix(Matrix4f base, ModelPart p) {
        Matrix4f m = new Matrix4f(base).translate(p.x / 16f, p.y / 16f, p.z / 16f);
        if (p.xRot != 0 || p.yRot != 0 || p.zRot != 0) m.rotate(new Quaternionf().rotationZYX(p.zRot, p.yRot, p.xRot));
        return m;
    }

    @SuppressWarnings({"rawtypes"})
    static final class NeckLayer extends RenderLayer {
        @SuppressWarnings("unchecked")
        NeckLayer(RenderLayerParent parent) { super(parent); }

        @Override
        public void render(PoseStack ps, MultiBufferSource buf, int light, Entity ent, float limb, float limbAmt,
                           float pt, float age, float yaw, float pitch) {
            if (!(ent instanceof LivingEntity le) || le.isInvisible()) return;
            Neck n = ACTIVE.get(ent.getId());
            if (n == null || !(getParentModel() instanceof PlayerModel<?> model)) return;
            Matrix4f base = ps.last().pose();
            Matrix4f mh = boneMatrix(base, model.head), mb = boneMatrix(base, model.body);
            int overlay = LivingEntityRenderer.getOverlayCoords(le, 0f);
            // точки сетки в пространстве позы
            Vector3f[][] P = new Vector3f[LV][SEG + 1];
            Vector3f a = new Vector3f(), b = new Vector3f();
            for (int k = 0; k < LV; k++) {
                float t = k / (float) (LV - 1);                    // 0 — верх (голова), 1 — низ (тело)
                float s = t * t * (3 - 2 * t);
                float y = n.topY() + (n.botY() - n.topY()) * t;
                float cz = n.topCz() + (n.botCz() - n.topCz()) * t;
                float rx = n.topRx() + (n.botRx() - n.topRx()) * s, rz = n.topRz() + (n.botRz() - n.topRz()) * s;
                float bul = (float) Math.sin(Math.PI * t) * n.bulge();
                float w = 1 - s;                                   // вес головы
                for (int i = 0; i <= SEG; i++) {
                    double ang = 2 * Math.PI * i / SEG;
                    float x = (float) Math.sin(ang) * (rx + bul), z = cz + (float) Math.cos(ang) * (rz + bul);
                    float lx = x / 16f, ly = (24f - y) / 16f, lz = z / 16f;
                    mh.transformPosition(lx, ly, lz, a);
                    mb.transformPosition(lx, ly, lz, b);
                    P[k][i] = new Vector3f(a).mul(w).add(new Vector3f(b).mul(1 - w));
                }
            }
            VertexConsumer vc = buf.getBuffer(RenderType.entityCutoutNoCull(n.tex()));
            Vector3f e1 = new Vector3f(), e2 = new Vector3f(), nr = new Vector3f();
            Vector3f[] cen = new Vector3f[LV];
            for (int k = 0; k < LV; k++) { cen[k] = new Vector3f(); for (int i = 0; i < SEG; i++) cen[k].add(P[k][i]); cen[k].div(SEG); }
            Vector3f out = new Vector3f();
            for (int k = 0; k < LV - 1; k++) {
                float v0 = k / (float) (LV - 1), v1 = (k + 1) / (float) (LV - 1);
                for (int i = 0; i < SEG; i++) {
                    Vector3f p00 = P[k][i], p01 = P[k][i + 1], p11 = P[k + 1][i + 1], p10 = P[k + 1][i];
                    p01.sub(p00, e1); p10.sub(p00, e2); e1.cross(e2, nr);
                    if (nr.lengthSquared() < 1e-12f) nr.set(0, 1, 0); else nr.normalize();
                    p00.sub(cen[k], out);                               // нормаль — наружу от оси шеи
                    if (nr.dot(out) < 0) nr.negate();
                    float u0 = (float) i / SEG, u1 = (float) (i + 1) / SEG;
                    put(vc, p00, u0, v0, overlay, light, nr); put(vc, p01, u1, v0, overlay, light, nr);
                    put(vc, p11, u1, v1, overlay, light, nr); put(vc, p10, u0, v1, overlay, light, nr);
                }
            }
        }

        static void put(VertexConsumer vc, Vector3f p, float u, float v, int overlay, int light, Vector3f n) {
            vc.vertex(p.x, p.y, p.z, 1f, 1f, 1f, 1f, u, v, overlay, light, n.x, n.y, n.z);
        }
    }
}
