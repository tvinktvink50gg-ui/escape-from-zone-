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
 * Рисует руку от первого лица вместо ванильного «бруска».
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
    static boolean enabled = true, suitSleeve = true;
    static float rightYaw = 90, leftYaw = 0, handScale = 1f, handOut = 0.03f;
    static float[] tint = {1, 1, 1};
    static long cfgStamp = -1, cfgCheck;

    static void config() {
        long now = System.currentTimeMillis();
        if (now < cfgCheck) return;
        cfgCheck = now + 2000;                                  // раз в 2 с смотрим, не поменялся ли файл
        Path f = FMLPaths.CONFIGDIR.get().resolve("stalarms.properties");
        try {
            if (!Files.exists(f) || !Files.readString(f).contains("version=2")) {
                Files.writeString(f, String.join("\n",
                        "# Руки Зоны (stalarms) — меняется на лету, перезапуск не нужен", "version=2",
                        "# включить реалистичные руки от первого лица",
                        "enabled=true",
                        "# рукав надетого костюма stalmil вместо куртки",
                        "suitSleeve=true",
                        "# поворот кисти на оружии вокруг оси руки, градусы (если ладонь «смотрит не туда»: 0, 90, 180, 270)",
                        "gunRightTurn=90", "gunLeftTurn=0",
                        "# насколько отодвинуть кисть от оружия наружу, блоки (чтобы не заходила внутрь)",
                        "gunHandOut=0.03",
                        "# размер кисти (1 = как задумано)",
                        "handScale=1.0",
                        "# оттенок куртки R,G,B (1,1,1 — без изменений)",
                        "tint=1,1,1", ""));
            }
            long st = Files.getLastModifiedTime(f).toMillis();
            if (st == cfgStamp) return;
            cfgStamp = st;
            Properties p = new Properties();
            try (Reader r = Files.newBufferedReader(f)) { p.load(r); }
            enabled = Boolean.parseBoolean(p.getProperty("enabled", "true"));
            suitSleeve = Boolean.parseBoolean(p.getProperty("suitSleeve", "true"));
            rightYaw = Float.parseFloat(p.getProperty("gunRightTurn", "90"));
            leftYaw = Float.parseFloat(p.getProperty("gunLeftTurn", "0"));
            handOut = Float.parseFloat(p.getProperty("gunHandOut", "0.03"));
            handScale = Math.max(0.5f, Math.min(2f, Float.parseFloat(p.getProperty("handScale", "1"))));
            String[] t = p.getProperty("tint", "1,1,1").split(",");
            for (int i = 0; i < 3 && i < t.length; i++) tint[i] = Float.parseFloat(t[i].trim());
        } catch (Exception ignored) {}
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
        boolean suitDone = false;
        if (suitSleeve) suitDone = SuitSleeve.render(pl, right, pm, nm, buf, light, ov, WRIST_Y - 0.02f);
        if (!suitDone) {
            VertexConsumer vc = buf.getBuffer(RenderType.entityCutoutNoCull(TEX));
            emit(vc, MESH.get("sleeve" + side), pm, nm, light, ov, null, tint);
        }

        // --- кисть: снять растяжение руки вокруг запястья, повернуть по настройке
        Vector3f ax = pm.transformDirection(new Vector3f(1, 0, 0)), ay = pm.transformDirection(new Vector3f(0, 1, 0));
        float stretch = ay.length() / Math.max(1e-6f, ax.length());
        float yaw = (float) Math.toRadians(right ? rightYaw : leftYaw);
        float cx = right ? -ARM_X : ARM_X;
        float[] hand = MESH.get(pose + side);
        if (hand != null) {
            VertexConsumer vc = buf.getBuffer(RenderType.entityCutoutNoCull(TEX));
            float out = gun ? handOut * (right ? -1 : 1) : 0;
            float[] xf = {cx, WRIST_Y, 0, 1f / stretch * handScale, handScale, (float) Math.cos(gun ? yaw : 0), (float) Math.sin(gun ? yaw : 0), out};
            emit(vc, hand, pm, nm, light, ov, xf, null);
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
    static float[] blend(float[] out, String sfx, float wo, float wr, float wg) {
        float[] o = MESH.get("hand_open" + sfx), r = MESH.get("hand_relaxed" + sfx), g = MESH.get("hand_grip" + sfx);
        if (o == null || r == null || g == null || o.length != r.length || g.length != r.length) return r;
        float s = wo + wr + wg; if (s < 1e-4f) { wr = 1; s = 1; }
        wo /= s; wr /= s; wg /= s;
        if (out == null || out.length != r.length) out = r.clone();
        for (int i = 0; i < r.length; i += 11) {
            for (int k = 0; k < 6; k++) out[i + k] = o[i + k] * wo + r[i + k] * wr + g[i + k] * wg;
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
