package ru.tvink.stalnpc.ai.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.fml.ModList;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import ru.tvink.stalnpc.NpcEntity;

import java.io.InputStream;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Тело и костюм НПС с согнутыми коленями и локтями. Заменяет слой stalzone (SuitMeshClient$MeshLayer) у НПС:
 * голова и корпус рисуются как раньше (glb на видеокарте или сетка .bin), а руки и ноги — своей сеткой, согнутой NpcPose.bendPoint.
 * stalzone берётся через отражение; нет его — остаётся обычная модель игрока.
 */
public final class NpcBody extends RenderLayer<NpcEntity, PlayerModel<NpcEntity>> {
    private static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("stalnpc");
    private NpcBody(RenderLayerParent<NpcEntity, PlayerModel<NpcEntity>> p) { super(p); }

    // ------------------------------------------------------------------ stalzone
    private static Map<Integer, ?> ACTIVE;
    private static Method aMesh, aBody, aOuter, aHead, cBone, cKind, cV, glb;
    private static Field chunks, tex;
    private static boolean looked, ok;

    private static Method m(Class<?> c, String n, Class<?>... a) throws Exception { Method x = c.getDeclaredMethod(n, a); x.setAccessible(true); return x; }
    private static Field f(Class<?> c, String n) throws Exception { Field x = c.getDeclaredField(n); x.setAccessible(true); return x; }

    @SuppressWarnings("unchecked")
    private static boolean zone() {
        if (looked) return ok;
        looked = true;
        if (!ModList.get().isLoaded("stalzone")) return false;
        try {
            String P = "ru.tvink.stalzone.client.";
            Class<?> cl = Class.forName(P + "SuitMeshClient"), act = Class.forName(P + "SuitMeshClient$Active"), mesh = Class.forName(P + "SuitMesh"), ch = Class.forName(P + "SuitMesh$Chunk");
            ACTIVE = (Map<Integer, ?>) f(cl, "ACTIVE").get(null);
            aMesh = m(act, "mesh"); aBody = m(act, "body"); aOuter = m(act, "outer"); aHead = m(act, "head");
            chunks = f(mesh, "chunks"); tex = f(mesh, "tex");
            cBone = m(ch, "bone"); cKind = m(ch, "kind"); cV = m(ch, "v");
            if (ModList.get().isLoaded("gltf_renderer_api")) try {
                glb = m(Class.forName(P + "GltfSuitsImpl"), "render", mesh, PoseStack.class, MultiBufferSource.class, int.class, int.class, ModelPart[].class);
            } catch (Throwable t) { LOG.warn("glb-костюмы НПС недоступны: {}", t.toString()); }
            ok = true;
        } catch (Throwable t) { LOG.warn("stalzone: тело НПС рисуется по-старому", t); }
        return ok;
    }

    /** поставить свой слой вместо слоя stalzone (тот добавляется позже конструктора — поэтому проверяем при отрисовке) */
    public static void install(RenderLayerParent<NpcEntity, PlayerModel<NpcEntity>> r, List<RenderLayer<NpcEntity, PlayerModel<NpcEntity>>> layers) {
        if (!layers.isEmpty() && layers.get(0) instanceof NpcBody) return;
        if (!zone()) return;
        if (layers.removeIf(l -> l.getClass().getName().equals("ru.tvink.stalzone.client.SuitMeshClient$MeshLayer"))) layers.add(0, new NpcBody(r));
    }

    // ------------------------------------------------------------------ сетки
    /** кусок: кость, вид (0 обычный, 1/2 светится, 3 верхний слой скина), вершины (8 чисел, по 4 на грань) */
    private record Part(int bone, int kind, float[] v) {}
    private record Mesh(List<Part> parts, ResourceLocation tex) {
        boolean has(int bone) { for (Part p : parts) if (p.bone == bone) return true; return false; }
    }
    private static final Map<Object, Mesh> MESH = new java.util.WeakHashMap<>();
    private static final Map<String, Mesh> LIMBS = new HashMap<>();
    private static final Mesh NONE = new Mesh(List.of(), null);

    private static Mesh mesh(Object o) {
        Mesh c = MESH.get(o);
        if (c != null) return c;
        List<Part> l = new ArrayList<>();
        ResourceLocation t = null;
        try {
            t = (ResourceLocation) tex.get(o);
            for (Object ch : (List<?>) chunks.get(o)) {
                int b = ((Number) cBone.invoke(ch)).intValue();
                float[] v = (float[]) cV.invoke(ch);
                l.add(new Part(b, ((Number) cKind.invoke(ch)).intValue(), b >= 2 ? NpcPose.split(b, v) : v));
            }
        } catch (Exception e) { LOG.warn("сетка костюма НПС", e); }
        c = new Mesh(l, t);
        MESH.put(o, c);
        return c;
    }

    /** руки и ноги костюма: из .bin, а если там нет ног (костюмы zm_*) — из .glb (упрощённый вариант, их сгибает процессор) */
    private static Mesh limbs(Mesh bin, double d2) {
        if (bin.has(4) || bin.tex == null) return bin;
        String p = bin.tex.getPath();
        if (!p.startsWith("textures/suit/") || !p.endsWith(".png")) return bin;
        String id = p.substring(14, p.length() - 4), base = id.endsWith("_l1") || id.endsWith("_l2") ? id.substring(0, id.length() - 3) : id;
        boolean near = d2 < 144 && !id.endsWith("_l2");
        for (String s : near ? new String[] { "_l1", "_l2", "" } : new String[] { "_l2", "_l1", "" }) {
            Mesh r = LIMBS.computeIfAbsent(bin.tex.getNamespace() + ":" + base + s, NpcBody::glbLimbs);
            if (r != NONE) return r;
        }
        return bin;
    }

    private static Mesh glbLimbs(String key) {
        String ns = key.substring(0, key.indexOf(':')), id = key.substring(ns.length() + 1);
        var rm = Minecraft.getInstance().getResourceManager();
        ResourceLocation t = new ResourceLocation(ns, "textures/suit/" + id + ".png");
        var res = rm.getResource(new ResourceLocation(ns, "models/gltf/suits/" + id + ".glb"));
        if (res.isEmpty() || rm.getResource(t).isEmpty()) return NONE;
        try (InputStream in = res.get().open()) {
            ByteBuffer b = ByteBuffer.wrap(in.readAllBytes()).order(ByteOrder.LITTLE_ENDIAN);
            int n = b.getInt(12), bin = 20 + n + 8;
            com.google.gson.JsonObject g = com.google.gson.JsonParser.parseString(new String(b.array(), 20, n, StandardCharsets.UTF_8)).getAsJsonObject();
            var acc = g.getAsJsonArray("accessors"); var views = g.getAsJsonArray("bufferViews");
            List<Part> l = new ArrayList<>();
            for (var se : g.getAsJsonArray("scenes")) {
                String name = se.getAsJsonObject().get("name").getAsString();
                if (name.length() != 2 || name.charAt(0) != 'b') continue;
                int bone = name.charAt(1) - '0';
                if (bone < 2 || bone > 5) continue;
                for (var ne : se.getAsJsonObject().getAsJsonArray("nodes")) {
                    var node = g.getAsJsonArray("nodes").get(ne.getAsInt()).getAsJsonObject();
                    if (!node.has("mesh")) continue;
                    for (var pe : g.getAsJsonArray("meshes").get(node.get("mesh").getAsInt()).getAsJsonObject().getAsJsonArray("primitives")) {
                        var pr = pe.getAsJsonObject(); var at = pr.getAsJsonObject("attributes");
                        int[] P = view(acc, views, at.get("POSITION").getAsInt(), bin, 12), N = view(acc, views, at.get("NORMAL").getAsInt(), bin, 12),
                                U = view(acc, views, at.get("TEXCOORD_0").getAsInt(), bin, 8), I = view(acc, views, pr.get("indices").getAsInt(), bin, 0);
                        int it = I[3], sz = it == 5125 ? 4 : it == 5123 ? 2 : 1;
                        float[] v = new float[I[2] / 3 * 32];
                        for (int i = 0; i < I[2] / 3; i++) for (int j = 0; j < 4; j++) {
                            int q = I[0] + (i * 3 + Math.min(j, 2)) * sz, x = sz == 4 ? b.getInt(q) : sz == 2 ? b.getShort(q) & 0xFFFF : b.get(q) & 0xFF, o = i * 32 + j * 8;
                            for (int c = 0; c < 3; c++) { v[o + c] = b.getFloat(P[0] + x * P[1] + c * 4); v[o + 3 + c] = b.getFloat(N[0] + x * N[1] + c * 4); }
                            v[o + 6] = b.getFloat(U[0] + x * U[1]); v[o + 7] = b.getFloat(U[0] + x * U[1] + 4);
                        }
                        l.add(new Part(bone, 0, NpcPose.split(bone, v)));
                    }
                }
            }
            return l.isEmpty() ? NONE : new Mesh(l, t);
        } catch (Exception e) { LOG.warn("костюм НПС {}: руки и ноги не прочитаны: {}", id, e.toString()); return NONE; }
    }
    /** {смещение в файле, шаг, количество, тип} */
    private static int[] view(com.google.gson.JsonArray acc, com.google.gson.JsonArray views, int i, int bin, int stride) {
        var a = acc.get(i).getAsJsonObject(); var v = views.get(a.get("bufferView").getAsInt()).getAsJsonObject();
        int off = bin + (v.has("byteOffset") ? v.get("byteOffset").getAsInt() : 0) + (a.has("byteOffset") ? a.get("byteOffset").getAsInt() : 0);
        return new int[] { off, v.has("byteStride") ? v.get("byteStride").getAsInt() : stride, a.get("count").getAsInt(), a.get("componentType").getAsInt() };
    }

    // ------------------------------------------------------------------ отрисовка
    @Override
    public void render(PoseStack ps, MultiBufferSource buf, int light, NpcEntity e, float a, float b, float c, float d, float g, float h) {
        Object act = ACTIVE.get(e.getId());
        if (act == null && !human(e)) return;
        PlayerModel<NpcEntity> m = getParentModel();
        for (ModelPart p : new ModelPart[] { m.head, m.hat, m.body, m.jacket, m.rightArm, m.leftArm, m.rightSleeve, m.leftSleeve, m.rightLeg, m.leftLeg, m.rightPants, m.leftPants }) p.xScale = p.yScale = p.zScale = 1;
        ModelPart[] bones = { m.head, m.body, m.rightArm, m.leftArm, m.rightLeg, m.leftLeg };
        int ov = LivingEntityRenderer.getOverlayCoords(e, 0);
        float[] bend = NpcAnim.of(e).pose.bend;
        int face = Face.mode(e);                                       // 1 — лицо вместо головы скина, 2 — и маска костюма снята
        ModelPart[] skin = bones, suit = bones;
        if (face > 0) { skin = bones.clone(); skin[0] = Face.NONE; if (face > 1) suit = skin; }
        try {
            if (face > 0 && Face.body(ps, buf, light, e, bones, bend)) { Face.draw(ps, buf, light, e, m.head); if (!Vest.all(ps, buf, light, e, bones, bend)) vest(ps, buf, light, ov, bones, bend, e); return; }
            if (act == null) return;
            Object mo = aMesh.invoke(act);
            Mesh me = mesh(mo);
            if ((boolean) aBody.invoke(act)) {
                draw(me, 0, 5, ps, buf, light, ov, skin, bend, getTextureLocation(e), (boolean[]) aOuter.invoke(act));
                if (face > 0) Face.draw(ps, buf, light, e, m.head);
                vest(ps, buf, light, ov, bones, bend, e);
                return;
            }
            boolean gpu = false;
            if (glb != null) try { gpu = (boolean) glb.invoke(null, mo, ps, buf, light, ov, new ModelPart[] { suit[0], Vest.body(e, m.body) }); }
            catch (Throwable t) { glb = null; LOG.warn("glb-костюмы НПС отключены", t); }
            if (!gpu) draw(me, 0, 1, ps, buf, light, ov, suit, bend, me.tex, null);
            Mesh li = limbs(me, NpcAnim.distSqr(e));
            draw(li, 2, 5, ps, buf, light, ov, bones, bend, li.tex, null);
            Object hd = aHead.invoke(act);
            if (hd != null && face == 0) draw(mesh(hd), 0, 0, ps, buf, light, ov, bones, bend, getTextureLocation(e), new boolean[6]);
            if (face > 0) Face.draw(ps, buf, light, e, m.head);
            vest(ps, buf, light, ov, bones, bend, e);
        } catch (Exception x) { if (!warned) { warned = true; LOG.warn("тело НПС", x); } }
    }
    private static boolean warned;

    /** НПС рисуется человеком в одежде (stalface) — у него свои пропорции */
    static boolean human(NpcEntity e) { return Face.human(e); }
    public static boolean isHuman(NpcEntity e) { return Face.human(e); }
    static boolean humanAny(net.minecraft.world.entity.LivingEntity e) { return Face.humanAny(e); }
    /** рост человека: множитель из настроек stalface */
    public static float size(NpcEntity e) { return Face.size(e); }
    /** броник поверх костюма: рукава гнутся вместе с руками */
    private static final Map<Object, Mesh> VESTS = new java.util.IdentityHashMap<>();
    private static void vest(PoseStack ps, MultiBufferSource buf, int light, int ov, ModelPart[] bones, float[] bend, NpcEntity e) {
        Vest.top(ps, buf, light, e, bones); Object[] o = Vest.mesh(e, NpcAnim.distSqr(e)); if (o == null) return;
        ResourceLocation t = (ResourceLocation) o[0];
        Mesh me = VESTS.computeIfAbsent(o[2], k -> { int[] b = (int[]) o[1]; float[][] v = (float[][]) o[2]; List<Part> l = new ArrayList<>(); for (int i = 0; i < b.length; i++) l.add(new Part(b[i], 0, b[i] >= 2 ? NpcPose.split(b[i], v[i]) : v[i])); return new Mesh(l, null); });
        draw(me, 1, 3, ps, buf, light, ov, bones, bend, t, null);
    }
    /** «Броня Зоны» (stalarmor), если мод стоит */
    private static final class Vest {
        private static java.lang.invoke.MethodHandle body, npc, all, top;
        static {
            if (ModList.get().isLoaded("stalarmor")) try {
                var l = java.lang.invoke.MethodHandles.publicLookup(); Class<?> c = Class.forName("ru.tvink.stalarmor.client.Vests");
                body = l.unreflect(c.getMethod("body", net.minecraft.world.entity.LivingEntity.class, ModelPart.class)); npc = l.unreflect(c.getMethod("npc", net.minecraft.world.entity.LivingEntity.class, double.class)); all = l.unreflect(c.getMethod("all", PoseStack.class, MultiBufferSource.class, int.class, net.minecraft.world.entity.LivingEntity.class, ModelPart[].class, float[].class));
                top = l.unreflect(c.getMethod("top", PoseStack.class, MultiBufferSource.class, int.class, net.minecraft.world.entity.LivingEntity.class, ModelPart[].class));
            } catch (Throwable t) { LOG.warn("броня НПС недоступна", t); body = npc = null; }
        }
        static ModelPart body(NpcEntity e, ModelPart b) { if (body == null) return b; try { return (ModelPart) body.invoke((net.minecraft.world.entity.LivingEntity) e, b); } catch (Throwable t) { body = null; LOG.warn("броня НПС", t); return b; } }
        /** броник, шлем, маска и навесное на человеке */
        static boolean all(PoseStack ps, MultiBufferSource buf, int light, NpcEntity e, ModelPart[] bones, float[] bend) { if (all == null) return false; try { all.invoke(ps, buf, light, (net.minecraft.world.entity.LivingEntity) e, bones, bend); return true; } catch (Throwable t) { all = null; LOG.warn("снаряжение НПС", t); return false; } }
        /** шлем и маска на кубической голове */
        static void top(PoseStack ps, MultiBufferSource buf, int light, NpcEntity e, ModelPart[] bones) { if (top != null) try { top.invoke(ps, buf, light, (net.minecraft.world.entity.LivingEntity) e, bones); } catch (Throwable t) { top = null; LOG.warn("шлем НПС", t); } }
        static Object[] mesh(NpcEntity e, double d) { if (npc == null) return null; try { return (Object[]) npc.invoke((net.minecraft.world.entity.LivingEntity) e, d); } catch (Throwable t) { npc = null; LOG.warn("броня НПС", t); return null; } }
    }
    /** «Лица Зоны» (stalface), если мод стоит */
    private static final class Face {
        static final ModelPart NONE = new ModelPart(List.of(), Map.of());
        private static java.lang.invoke.MethodHandle mode, draw, body, human, size;
        static {
            NONE.xScale = NONE.yScale = NONE.zScale = 1e-3f; NONE.y = 1e6f;
            if (ModList.get().isLoaded("stalface")) try {
                var l = java.lang.invoke.MethodHandles.publicLookup(); Class<?> c = Class.forName("ru.tvink.stalface.client.Faces");
                mode = l.unreflect(c.getMethod("modeOf", net.minecraft.world.entity.LivingEntity.class));
                draw = l.unreflect(c.getMethod("draw", PoseStack.class, MultiBufferSource.class, int.class, net.minecraft.world.entity.LivingEntity.class, ModelPart.class));
                body = l.unreflect(c.getMethod("body", PoseStack.class, MultiBufferSource.class, int.class, net.minecraft.world.entity.LivingEntity.class, ModelPart[].class, float[].class));
                human = l.unreflect(c.getMethod("human", net.minecraft.world.entity.LivingEntity.class)); size = l.unreflect(c.getMethod("size", net.minecraft.world.entity.LivingEntity.class));
            } catch (Throwable t) { LOG.warn("лица НПС недоступны", t); mode = draw = null; }
        }
        static int mode(NpcEntity e) { if (mode == null) return 0; try { return (int) mode.invoke((net.minecraft.world.entity.LivingEntity) e); } catch (Throwable t) { mode = null; LOG.warn("лица НПС", t); return 0; } }
        static boolean human(NpcEntity e) { if (human == null) return false; try { return (boolean) human.invoke((net.minecraft.world.entity.LivingEntity) e); } catch (Throwable t) { human = null; return false; } }
        static boolean humanAny(net.minecraft.world.entity.LivingEntity e) { if (human == null) return false; try { return (boolean) human.invoke(e); } catch (Throwable t) { return false; } }
        static float size(NpcEntity e) { if (size == null) return 1; try { return (float) size.invoke((net.minecraft.world.entity.LivingEntity) e); } catch (Throwable t) { size = null; return 1; } }
        /** человек в одежде вместо коробки */
        static boolean body(PoseStack ps, MultiBufferSource buf, int light, NpcEntity e, ModelPart[] bones, float[] bend) { if (body == null) return false; try { return (boolean) body.invoke(ps, buf, light, (net.minecraft.world.entity.LivingEntity) e, bones, bend); } catch (Throwable t) { body = null; LOG.warn("тело НПС", t); return false; } }
        static void draw(PoseStack ps, MultiBufferSource buf, int light, NpcEntity e, ModelPart head) { if (draw != null) try { draw.invoke(ps, buf, light, (net.minecraft.world.entity.LivingEntity) e, head); } catch (Throwable t) { draw = null; LOG.warn("лица НПС", t); } }
    }

    private static final float[] T = new float[6];
    private static void draw(Mesh me, int from, int to, PoseStack ps, MultiBufferSource buf, int light, int ov, ModelPart[] bones, float[] bend, ResourceLocation tex, boolean[] outer) {
        if (tex == null) return;
        for (Part p : me.parts) {
            int b = p.bone;
            if (b < from || b > to || (p.kind == 3 && outer != null && !outer[b])) continue;
            ps.pushPose();
            bones[b].translateAndRotate(ps);
            Matrix4f M = ps.last().pose(); Matrix3f N = ps.last().normal();
            VertexConsumer vc = buf.getBuffer(p.kind == 2 ? RenderType.entityTranslucentEmissive(tex) : p.kind == 3 ? RenderType.entityTranslucent(tex) : RenderType.entityCutoutNoCull(tex));
            int li = p.kind == 1 || p.kind == 2 ? 0xF000F0 : light;
            float[] v = p.v, t = T;
            float be = bend[b];
            boolean bent = b >= 2 && Math.abs(be) > 1e-3f;
            for (int i = 0; i < v.length; i += 8) {
                float x = v[i], y = v[i + 1], z = v[i + 2], nx = v[i + 3], ny = v[i + 4], nz = v[i + 5];
                if (bent) {
                    t[0] = x * 16; t[1] = y * 16; t[2] = z * 16; t[3] = nx; t[4] = ny; t[5] = nz;
                    NpcPose.bendPoint(b, be, t, 0);
                    x = t[0] / 16; y = t[1] / 16; z = t[2] / 16; nx = t[3]; ny = t[4]; nz = t[5];
                }
                vc.vertex(M, x, y, z).color(255, 255, 255, 255).uv(v[i + 6], v[i + 7]).overlayCoords(ov).uv2(li).normal(N, nx, ny, nz).endVertex();
            }
            ps.popPose();
        }
    }
}
