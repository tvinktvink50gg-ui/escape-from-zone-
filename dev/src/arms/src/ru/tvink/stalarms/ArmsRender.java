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
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.fml.loading.FMLPaths;
import net.minecraftforge.registries.ForgeRegistries;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.joml.Vector4f;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.InputStream;
import java.io.Reader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;
import java.util.Properties;

/**
 * Рисует руку от первого лица вместо ванильного «бруска». Стиль body — BodyArm; ниже — стиль glove:
 *
 *  • Рукав: если надет костюм stalmil — его собственный рукав (меш zm_&lt;id&gt;.bin, без кисти),
 *    иначе — рукав куртки из arms.bin (складки у локтя, манжета с липучкой).
 *  • Кисть: перчатка с пальцами в позе по ситуации: на оружии TACZ — правая сжимает рукоятку, левая держит цевьё;
 *    без оружия — расслабленная.
 *  • TACZ растягивает руку вдоль (масштаб 1.5 в анимациях), чтобы достать до оружия: рукав тянется вместе с ней,
 *    а кисть — нет (масштаб снимается вокруг запястья), поэтому пальцы не вытягиваются.
 *
 * Меш — локальные координаты ModelPart руки (как у костюмов): позиция, нормаль, UV, цвет вершины (запечённое затенение).
 * Левая рука — зеркало правой. Настройки — config/stalarms.properties, перечитываются на лету.
 */
public final class ArmsRender {
    private ArmsRender() {}

    static final ResourceLocation TEX = new ResourceLocation("stalarms", "textures/arms.png");
    static final float WRIST_Y = ((24f - 14.3f) - 2f) / 16f;   // запястье по длине руки (см. arms.py)
    static final float ARM_X = 1f / 16f;                       // ось руки от точки поворота плеча

    static Map<String, float[]> MESH;                          // имя → вершины (по 11 float), "…_L" — зеркальные
    static boolean failed;

    // ---------------------------------------------------------------- настройки
    static boolean enabled = true, suitSleeve = true, body = true, human = false, fingers = false;      // body — рука персонажа (BodyArm), иначе перчатка с пальцами
    static float handScale = 1f, armScale = 0.85f;
    /** движения (бег, присед, лёжа…): включены, сила покачивания камеры и оружия */
    static boolean motion = true, weaponMotion = false;
    static float cameraMotion = 1f, gunMotion = 1f;
    /**
     * кисть на оружии: куда смотрит ладонь (x,y,z в системе камеры: x вправо, y вверх, z к себе),
     * где центр хвата относительно запястья (к ладони, вдоль руки — в долях руки), пальцы: раскрыты, расслаблены, кулак, цевьё
     */
    static float[] gunR = {-1, -0.15f, 0, 0.082f, 0.145f, 0, 0, 1, 0}, gunL = {0.35f, 1, 0, 0.09f, 0.13f, 0, 0, 0, 1};
    static float[] tint = {1, 1, 1};
    static long cfgStamp = -1, cfgCheck;

    static void config() {
        long now = System.currentTimeMillis();
        if (now < cfgCheck) return;
        cfgCheck = now + 2000;                                  // раз в 2 с смотрим, не поменялся ли файл
        Path f = FMLPaths.CONFIGDIR.get().resolve("stalarms.properties");
        try {
            if (!Files.exists(f) || !Files.readString(f).contains("version=8")) {
                Properties o = new Properties();                                // старые значения игрока сохраняются
                if (Files.exists(f)) try (Reader r = Files.newBufferedReader(f)) { o.load(r); }
                Files.writeString(f, String.join("\n",
                        "# Руки Зоны (stalarms) — меняется на лету, перезапуск не нужен", "version=8",
                        "# включить руки от первого лица",
                        "enabled=" + o.getProperty("enabled", "true"),
                        "# вид: body — скруглённая рука персонажа, как от третьего лица; glove — рукав и перчатка с пальцами",
                        "style=" + o.getProperty("style", "body"),
                        "# руки человека в одежде, как на теле (нужен stalface); false — прежние",
                        "human=false",
                        "# пальцы у пустых рук; false — скруглённая рука, как от третьего лица",
                        "fingers=false",
                        "# движения пустых рук и предметов: бег, шаг, присед, лечь и встать, ползком, прыжок",
                        "motion=true",
                        "# то же для оружия (false — движения с оружием рисует TACZ, как раньше)",
                        "weaponMotion=false",
                        "# сила движений: оружие и руки; камера (0 — камера не качается, 1 — как задумано)",
                        "gunMotion=1.0", "cameraMotion=1.0",
                        "# толщина руки персонажа (1 = как от третьего лица)",
                        "armScale=" + o.getProperty("armScale", "0.85"),
                        "# рукав надетого костюма вместо куртки / голой руки",
                        "suitSleeve=" + o.getProperty("suitSleeve", "true"),
                        "# кисть на оружии (правая/левая): куда смотрит ладонь x,y,z (камера: x вправо, y вверх, z к себе),",
                        "# центр хвата от запястья (к ладони, вдоль руки), пальцы: раскрыты, расслаблены, кулак, цевьё",
                        "gunRight=" + o.getProperty("gunRight", "-1,-0.15,0,0.082,0.145,0,0,1,0"), "gunLeft=" + o.getProperty("gunLeft", "0.35,1,0,0.09,0.13,0,0,0,1"),
                        "# размер кисти (1 = как задумано)",
                        "handScale=" + o.getProperty("handScale", "1.0"),
                        "# оттенок куртки R,G,B (1,1,1 — без изменений)",
                        "tint=" + o.getProperty("tint", "1,1,1"), ""));
            }
            long st = Files.getLastModifiedTime(f).toMillis();
            if (st == cfgStamp) return;
            cfgStamp = st;
            Properties p = new Properties();
            try (Reader r = Files.newBufferedReader(f)) { p.load(r); }
            enabled = Boolean.parseBoolean(p.getProperty("enabled", "true"));
            suitSleeve = Boolean.parseBoolean(p.getProperty("suitSleeve", "true"));
            body = !"glove".equals(p.getProperty("style", "body").trim());
            human = Boolean.parseBoolean(p.getProperty("human", "false").trim()); fingers = Boolean.parseBoolean(p.getProperty("fingers", "false").trim());
            motion = Boolean.parseBoolean(p.getProperty("motion", "true").trim());
            weaponMotion = motion && Boolean.parseBoolean(p.getProperty("weaponMotion", "false").trim());
            cameraMotion = Math.max(0, Math.min(2, Float.parseFloat(p.getProperty("cameraMotion", "1"))));
            gunMotion = Math.max(0, Math.min(1.5f, Float.parseFloat(p.getProperty("gunMotion", "1"))));
            armScale = Math.max(0.5f, Math.min(1.3f, Float.parseFloat(p.getProperty("armScale", "0.85"))));
            arr(p.getProperty("gunRight"), gunR); arr(p.getProperty("gunLeft"), gunL);
            handScale = Math.max(0.5f, Math.min(2f, Float.parseFloat(p.getProperty("handScale", "1"))));
            String[] t = p.getProperty("tint", "1,1,1").split(",");
            for (int i = 0; i < 3 && i < t.length; i++) tint[i] = Float.parseFloat(t[i].trim());
        } catch (Exception ignored) {}
    }

    static void arr(String v, float[] out) {
        if (v == null) return;
        String[] t = v.split(",");
        for (int i = 0; i < out.length && i < t.length; i++) try { out[i] = Float.parseFloat(t[i].trim()); } catch (Exception ignored) {}
    }

    // ---------------------------------------------------------------- загрузка меша
    static void load() {
        if (MESH != null || failed) return;
        Map<String, float[]> m = new HashMap<>();
        try {
            var res = Minecraft.getInstance().getResourceManager().getResource(new ResourceLocation("stalarms", "arms.bin"));
            if (res.isEmpty()) { failed = true; return; }
            try (InputStream raw = res.get().open(); DataInputStream in = new DataInputStream(new BufferedInputStream(raw, 1 << 16))) {
                if (in.readInt() != 0x53544131) throw new IllegalStateException("not STA1");
                int n = in.readInt();
                for (int c = 0; c < n; c++) {
                    byte[] nb = new byte[in.readShort()]; in.readFully(nb);
                    String name = new String(nb, java.nio.charset.StandardCharsets.UTF_8);
                    int cnt = in.readInt();
                    float[] a = new float[cnt * 11];
                    for (int i = 0; i < a.length; i++) a[i] = in.readFloat();
                    m.put(name, a);
                    m.put(name + "_L", mirror(a));
                }
            }
        } catch (Exception e) { failed = true; org.slf4j.LoggerFactory.getLogger("stalarms").error("arms.bin", e); return; }
        MESH = m;
    }

    /** левая рука: x → −x, нормаль тоже, порядок вершин квада обратный (иначе грани вывернутся) */
    static float[] mirror(float[] a) {
        float[] b = new float[a.length];
        for (int q = 0; q < a.length / 44; q++) {
            for (int k = 0; k < 4; k++) {
                int src = (q * 4 + (3 - k)) * 11, dst = (q * 4 + k) * 11;
                System.arraycopy(a, src, b, dst, 11);
                b[dst] = -b[dst]; b[dst + 3] = -b[dst + 3];
            }
        }
        return b;
    }

    // ---------------------------------------------------------------- отрисовка
    public static boolean render(PlayerRenderer pr, PoseStack ps, MultiBufferSource buf, int light, AbstractClientPlayer pl, boolean right) {
        config();
        if (!enabled) return false;
        if (isGun(pl.getMainHandItem()) && Human.gun(ps, buf, light, pl, right)) return true;
        if (body) return BodyArm.render(pr, ps, buf, light, pl, right);   // со stalface — Block
        load();
        if (MESH == null) return false;

        PlayerModel<AbstractClientPlayer> model = pr.getModel();
        model.attackTime = 0; model.crouching = false; model.swimAmount = 0;
        model.setupAnim(pl, 0, 0, 0, 0, 0);
        ModelPart part = right ? model.rightArm : model.leftArm;
        part.xRot = 0;

        boolean gun = isGun(pl.getMainHandItem());
        String pose = gun ? (right ? "hand_grip" : "hand_support") : "hand_relaxed";
        String side = right ? "" : "_L";

        float sx = part.xScale, sy = part.yScale, sz = part.zScale;
        part.xScale = 1; part.yScale = 1; part.zScale = 1;          // stalzone прячет «бруски» игрока масштабом 0
        ps.pushPose();
        part.translateAndRotate(ps);
        part.xScale = sx; part.yScale = sy; part.zScale = sz;

        Matrix4f pm = ps.last().pose(); Matrix3f nm = ps.last().normal();
        int ov = OverlayTexture.NO_OVERLAY;

        // --- рукав
        // на оружии рукав сдвигается вдоль руки так, чтобы манжета встала к запястью у рукоятки
        float[] g = right ? gunR : gunL;
        Vector3f ax = pm.transformDirection(new Vector3f(1, 0, 0)), ay = pm.transformDirection(new Vector3f(0, 1, 0));
        float sc = ax.length(), stretch = ay.length() / Math.max(1e-6f, sc);
        float yW = gun ? 0.625f - g[4] / stretch : WRIST_Y;
        if (gun) { ps.translate(0, yW - WRIST_Y, 0); pm = ps.last().pose(); nm = ps.last().normal(); }
        boolean suitDone = false;
        if (suitSleeve) suitDone = SuitSleeve.render(pl, right, pm, nm, buf, light, ov, WRIST_Y - 0.02f);
        if (!suitDone) {
            VertexConsumer vc = buf.getBuffer(RenderType.entityCutoutNoCull(TEX));
            emit(vc, MESH.get("sleeve" + side), pm, nm, light, ov, null, tint);
        }

        // --- кисть
        float cx = right ? -ARM_X : ARM_X;
        if (gun) {
            // строим кисть прямо в системе камеры: пальцы — по оси руки, ладонь — к оружию (настройка), хват — на конце руки
            ps.translate(0, WRIST_Y - yW, 0);                                     // вернуть сдвиг рукава
            Matrix4f m0 = ps.last().pose();
            Vector3f end = m0.transformPosition(new Vector3f(cx, 0.625f, 0));
            Vector3f d = new Vector3f(ay).normalize();
            Vector3f palm = new Vector3f(g[0], g[1], g[2]);
            palm.sub(new Vector3f(d).mul(palm.dot(d))).normalize();
            Vector3f hX = new Vector3f(palm).mul(right ? 1 : -1), hY = d, hZ = new Vector3f(hX).cross(hY);
            Vector3f w = new Vector3f(end).sub(new Vector3f(d).mul(g[4] * sc)).sub(new Vector3f(palm).mul(g[3] * sc));
            float s2 = sc * handScale;
            float jx = cx, jy = WRIST_Y;
            Matrix4f hm = new Matrix4f(hX.x * s2, hX.y * s2, hX.z * s2, 0, hY.x * s2, hY.y * s2, hY.z * s2, 0, hZ.x * s2, hZ.y * s2, hZ.z * s2, 0,
                    w.x - (hX.x * jx + hY.x * jy) * s2, w.y - (hX.y * jx + hY.y * jy) * s2, w.z - (hX.z * jx + hY.z * jy) * s2, 1);
            Matrix3f hn = new Matrix3f(hX.x, hX.y, hX.z, hY.x, hY.y, hY.z, hZ.x, hZ.y, hZ.z);
            float[] hand = right ? (bufR = blend(bufR, side, g[5], g[6], g[7], g[8])) : (bufL = blend(bufL, side, g[5], g[6], g[7], g[8]));
            emit(buf.getBuffer(RenderType.entityCutoutNoCull(TEX)), hand, hm, hn, light, ov, null, null);
        } else {
            float[] hand = MESH.get("hand_relaxed" + side);
            ps.pushPose();
            ps.translate(cx, WRIST_Y, 0);
            ps.scale(handScale, handScale / stretch, handScale);
            ps.translate(-cx, -WRIST_Y, 0);
            emit(buf.getBuffer(RenderType.entityCutoutNoCull(TEX)), hand, ps.last().pose(), ps.last().normal(), light, ov, null, null);
            ps.popPose();
        }
        ps.popPose();
        return true;
    }

    /**
     * Вывод вершин. xf (для кисти): {cx, wristY, 0, масштаб по длине, масштаб общий, cos, sin} —
     * поворот вокруг оси руки и масштаб относительно запястья.
     */
    static void emit(VertexConsumer vc, float[] v, Matrix4f pm, Matrix3f nm, int light, int ov, float[] xf, float[] col) {
        if (v == null) return;
        Vector4f p = new Vector4f(); Vector3f n = new Vector3f();
        float tr = col == null ? 1 : col[0], tg = col == null ? 1 : col[1], tb = col == null ? 1 : col[2];
        for (int i = 0; i < v.length; i += 11) {
            float x = v[i], y = v[i + 1], z = v[i + 2], nx = v[i + 3], ny = v[i + 4], nz = v[i + 5];
            if (xf != null) {
                float dx = (x - xf[0]) * xf[4], dy = (y - xf[1]) * xf[3], dz = z * xf[4];
                float c = xf[5], s = xf[6];
                dx += xf.length > 7 ? xf[7] : 0;
                x = xf[0] + dx * c + dz * s; z = -dx * s + dz * c; y = xf[1] + dy;
                float nx2 = nx * c + nz * s; nz = -nx * s + nz * c; nx = nx2;
            }
            pm.transform(p.set(x, y, z, 1f));
            nm.transform(n.set(nx, ny, nz)).normalize();
            vc.vertex(p.x(), p.y(), p.z(), v[i + 8] * tr, v[i + 9] * tg, v[i + 10] * tb, 1f, v[i + 6], v[i + 7], ov, light, n.x(), n.y(), n.z());
        }
    }

    /** смесь поз пальцев (топология у поз одна): позиции и нормали — взвешенно, UV и цвет — как у расслабленной */
    static float[] bufR, bufL;
    static float[] blend(float[] out, String sfx, float wo, float wr, float wg) { return blend(out, sfx, wo, wr, wg, 0); }
    static float[] blend(float[] out, String sfx, float wo, float wr, float wg, float ws) {
        float[] o = MESH.get("hand_open" + sfx), r = MESH.get("hand_relaxed" + sfx), g = MESH.get("hand_grip" + sfx), su = MESH.get("hand_support" + sfx);
        if (o == null || r == null || g == null || su == null || o.length != r.length || g.length != r.length || su.length != r.length) return r;
        float s = wo + wr + wg + ws; if (s < 1e-4f) { wr = 1; s = 1; }
        wo /= s; wr /= s; wg /= s; ws /= s;
        if (out == null || out.length != r.length) out = r.clone();
        for (int i = 0; i < r.length; i += 11) {
            for (int k = 0; k < 6; k++) out[i + k] = o[i + k] * wo + r[i + k] * wr + g[i + k] * wg + su[i + k] * ws;
        }
        return out;
    }

    /** оружие TACZ в руке (предметы tacz:*gun*) */
    static boolean isGun(ItemStack st) {
        if (st.isEmpty()) return false;
        ResourceLocation id = ForgeRegistries.ITEMS.getKey(st.getItem());
        return id != null && id.getNamespace().equals("tacz") && id.getPath().contains("gun");
    }

    static boolean wearing(AbstractClientPlayer pl) { return !pl.getItemBySlot(EquipmentSlot.CHEST).isEmpty(); }
}
