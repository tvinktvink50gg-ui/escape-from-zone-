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
        // голова milscout скруглена и сужается к шее (build_scout_round.py) — верх кольца уже
        NECKS.put("stalarts:milscout", new Neck(new ResourceLocation(StalNeck.MODID, "textures/neck/milscout.png"),
                25.0f, 0.3f, 3.9f, 3.8f, 23.6f, 0.3f, 4.6f, 2.7f, 0.3f));
    }

    /** Плащ: крепление (y, z), полуширина сверху/снизу, длина, ряды × колонки, ступенька «чешуи». */
    record Cape(ResourceLocation tex, float topY, float topZ, float hwTop, float hwBot, float length, int rows, int cols, float step) {}

    static final Map<String, Cape> CAPES = new HashMap<>();
    static {
        CAPES.put("stalarts:milscout", new Cape(new ResourceLocation(StalNeck.MODID, "textures/cape/milscout.png"),
                22.9f, 3.55f, 4.7f, 5.4f, 15.2f, 11, 8, 0.32f));
    }

    static final class CapeState { float lift = 0.1f, sway = 0f, flutter = 0.06f; long last = 0; }
    static final Map<Integer, CapeState> CAPE_STATE = new HashMap<>();
    static final Map<Integer, Cape> ACTIVE_CAPE = new HashMap<>();

    static final Map<Integer, Neck> ACTIVE = new HashMap<>();
    static final int SEG = 28, LV = 5;

    static void init(IEventBus mod) {
        mod.addListener(NeckClient::layers);
        // раньше, чем мод костюмов временно снимает нагрудник на время отрисовки
        MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, false, RenderLivingEvent.Pre.class, NeckClient::pre);
        MinecraftForge.EVENT_BUS.addListener(EventPriority.LOWEST, true, RenderLivingEvent.Post.class, e -> {
            ACTIVE.remove(e.getEntity().getId()); ACTIVE_CAPE.remove(e.getEntity().getId()); });
    }

    static void pre(RenderLivingEvent.Pre<?, ?> e) {
        LivingEntity ent = e.getEntity();
        ItemStack chest = ent.getItemBySlot(EquipmentSlot.CHEST);
        if (chest.isEmpty()) { ACTIVE.remove(ent.getId()); ACTIVE_CAPE.remove(ent.getId()); return; }
        ResourceLocation id = ForgeRegistries.ITEMS.getKey(chest.getItem());
        Neck n = id == null ? null : NECKS.get(id.toString());
        if (n == null) ACTIVE.remove(ent.getId()); else ACTIVE.put(ent.getId(), n);
        Cape c = id == null ? null : CAPES.get(id.toString());
        if (c == null) ACTIVE_CAPE.remove(ent.getId()); else ACTIVE_CAPE.put(ent.getId(), c);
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
            Cape cape = ACTIVE_CAPE.get(ent.getId());
            if (cape != null && getParentModel() instanceof PlayerModel<?> pm) renderCape(ps, buf, light, le, pm, cape, pt);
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


        /** Плащ как ткань: цепочка рядов от плеч вниз, угол рядов зависит от скорости, падения и наклона,
         *  по ткани бежит волна; вершины выталкиваются из рук и ног, чтобы плащ не проходил сквозь тело. */
        static void renderCape(PoseStack ps, MultiBufferSource buf, int light, LivingEntity le, PlayerModel<?> model, Cape c, float pt) {
            CapeState st = CAPE_STATE.computeIfAbsent(le.getId(), k -> new CapeState());
            long now = System.nanoTime();
            float dt = st.last == 0 ? 0.05f : Math.min(0.1f, (now - st.last) / 1e9f);
            st.last = now;
            double vx = le.getX() - le.xo, vy = le.getY() - le.yo, vz = le.getZ() - le.zo;
            float yaw = (float) Math.toRadians(net.minecraft.util.Mth.rotLerp(pt, le.yBodyRotO, le.yBodyRot));
            double fx = -Math.sin(yaw), fz = Math.cos(yaw);
            float fwd = (float) (vx * fx + vz * fz), side = (float) (vx * fz - vz * fx);
            float speed = (float) Math.sqrt(vx * vx + vz * vz);
            float tLift = 0.1f + net.minecraft.util.Mth.clamp(fwd * 4.5f, -0.05f, 1.0f) + net.minecraft.util.Mth.clamp((float) -vy * 2.2f, 0f, 0.55f)
                    + Math.max(0f, model.body.xRot);
            float tSway = net.minecraft.util.Mth.clamp(side * 3.5f, -0.35f, 0.35f);
            float tFl = 0.05f + Math.min(0.22f, speed * 1.2f);
            float k = 1f - (float) Math.exp(-dt * 4.5f);
            st.lift += (tLift - st.lift) * k; st.sway += (tSway - st.sway) * k; st.flutter += (tFl - st.flutter) * k;
            float T = (le.tickCount + pt) / 20f + le.getId() * 0.37f;

            int R = c.rows(), C = c.cols();
            float L = c.length() / R;
            // цепочка в пикселях тела (y вверх, z назад)
            float[] cy = new float[R + 1], cz = new float[R + 1], ang = new float[R + 1];
            cy[0] = c.topY(); cz[0] = c.topZ();
            for (int i = 0; i < R; i++) {
                float t = (i + 0.5f) / R;
                float phi = st.lift * (0.3f + 0.7f * t) + st.flutter * (float) Math.sin(T * 5.5f - i * 0.75f) * t;
                ang[i] = phi;
                cy[i + 1] = cy[i] - L * (float) Math.cos(phi);
                cz[i + 1] = cz[i] + L * (float) Math.sin(phi);
                float zmin = cy[i + 1] >= 12f ? 3.45f : 2.7f;
                if (cz[i + 1] < zmin) cz[i + 1] = zmin;
            }
            ang[R] = ang[R - 1];
            Matrix4f base = ps.last().pose();
            Matrix4f mb = boneMatrix(base, model.body);
            Vector3f back = mb.transformDirection(new Vector3f(0, 0, 1)).normalize();
            // конечности для выталкивания: матрица-обратная, коробка в пикселях (x0,x1,y0,y1,z0,z1)
            ModelPart[] limbs = {model.rightLeg, model.leftLeg, model.rightArm, model.leftArm};
            float[][] box = {{-2.5f, 2.5f, -0.5f, 12.5f, -2.6f, 2.6f}, {-2.5f, 2.5f, -0.5f, 12.5f, -2.6f, 2.6f},
                    {-3.6f, 1.6f, -2.5f, 10.5f, -2.6f, 2.6f}, {-1.6f, 3.6f, -2.5f, 10.5f, -2.6f, 2.6f}};
            Matrix4f[] inv = new Matrix4f[4];
            Vector3f[] dirL = new Vector3f[4];
            for (int j = 0; j < 4; j++) {
                inv[j] = boneMatrix(base, limbs[j]).invert();
                dirL[j] = inv[j].transformDirection(new Vector3f(back));
            }
            // сетка: ряд i — верх (со ступенькой наружу) и низ
            Vector3f[][] top = new Vector3f[R][C + 1], bot = new Vector3f[R][C + 1];
            Vector3f tmp = new Vector3f(), loc = new Vector3f();
            for (int i = 0; i < R; i++) {
                for (int h = 0; h < 2; h++) {
                    int ci = i + h;
                    float t = ci / (float) R;
                    float hw = c.hwTop() + (c.hwBot() - c.hwTop()) * t;
                    float step = (h == 0 && i > 0) ? c.step() : 0f;
                    float nY = (float) Math.sin(ang[ci]), nZ = (float) Math.cos(ang[ci]);   // нормаль ткани наружу
                    for (int q = 0; q <= C; q++) {
                        float u = q / (float) C * 2f - 1f;
                        float x = u * hw + st.sway * t * 3.2f;
                        float y = cy[ci] + nY * step;
                        float z = cz[ci] + nZ * step - 0.45f * u * u * (0.4f + 0.6f * t)
                                + st.flutter * 0.9f * (float) Math.sin(T * 6.3f + q * 0.9f + ci * 0.5f) * t;
                        float zmin = y >= 12f ? 3.4f : 2.6f;
                        if (z < zmin) z = zmin;
                        mb.transformPosition(x / 16f, (24f - y) / 16f, z / 16f, tmp);
                        for (int j = 0; j < 4; j++) {
                            inv[j].transformPosition(tmp, loc);
                            float[] bx = box[j];
                            if (loc.x * 16 > bx[0] && loc.x * 16 < bx[1] && loc.y * 16 > bx[2] && loc.y * 16 < bx[3]
                                    && loc.z * 16 > bx[4] && loc.z * 16 < bx[5] && dirL[j].z > 0.15f) {
                                float push = (bx[5] / 16f - loc.z) / dirL[j].z;
                                tmp.add(new Vector3f(back).mul(push));
                            }
                        }
                        (h == 0 ? top : bot)[i][q] = new Vector3f(tmp);
                    }
                }
            }
            VertexConsumer vc = buf.getBuffer(RenderType.entityCutoutNoCull(c.tex()));
            int overlay = LivingEntityRenderer.getOverlayCoords(le, 0f);
            Vector3f e1 = new Vector3f(), e2 = new Vector3f(), nr = new Vector3f();
            for (int i = 0; i < R; i++) {
                float v0 = i / (float) R, v1 = (i + 1) / (float) R;
                for (int q = 0; q < C; q++) {
                    float u0 = q / (float) C, u1 = (q + 1) / (float) C;
                    quad(vc, top[i][q], top[i][q + 1], bot[i][q + 1], bot[i][q], u0, u1, v0, v1, overlay, light, back, e1, e2, nr);
                    if (i > 0)                                                                         // торец ступеньки
                        quad(vc, bot[i - 1][q], bot[i - 1][q + 1], top[i][q + 1], top[i][q], u0, u1, v0 - 0.012f, v0 - 0.002f, overlay, light, back, e1, e2, nr);
                }
            }
        }

        static void quad(VertexConsumer vc, Vector3f a, Vector3f b, Vector3f c, Vector3f d, float u0, float u1, float v0, float v1,
                         int overlay, int light, Vector3f out, Vector3f e1, Vector3f e2, Vector3f nr) {
            c.sub(a, e1); d.sub(b, e2); e1.cross(e2, nr);
            if (nr.lengthSquared() < 1e-12f) nr.set(out); else nr.normalize();
            if (nr.dot(out) < 0) nr.negate();
            put(vc, a, u0, v0, overlay, light, nr); put(vc, b, u1, v0, overlay, light, nr);
            put(vc, c, u1, v1, overlay, light, nr); put(vc, d, u0, v1, overlay, light, nr);
        }

        static void put(VertexConsumer vc, Vector3f p, float u, float v, int overlay, int light, Vector3f n) {
            vc.vertex(p.x, p.y, p.z, 1f, 1f, 1f, 1f, u, v, overlay, light, n.x, n.y, n.z);
        }
    }
}
