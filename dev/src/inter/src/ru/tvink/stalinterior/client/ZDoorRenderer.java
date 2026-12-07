package ru.tvink.stalinterior.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.state.BlockState;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import ru.tvink.stalinterior.ZDoor;
import ru.tvink.stalinterior.ZDoorBE;

import java.util.HashMap;
import java.util.Map;

/** Полотно двери: коробка 13 x 40 x 2.5 px с текстурой, латунные ручки, поворот на петлях. */
public class ZDoorRenderer implements BlockEntityRenderer<ZDoorBE> {
    static final Map<String, RenderType> RT = new HashMap<>();
    static final float TH = 176f; static float TWv = 64f;
    static final Map<String, RenderType> GL = new HashMap<>();

    public ZDoorRenderer(BlockEntityRendererProvider.Context c) {}

    @Override public void render(ZDoorBE be, float pt, PoseStack pose, MultiBufferSource buf, int light, int overlay) {
        BlockState s = be.getBlockState();
        if (!(s.getBlock() instanceof ZDoor d)) return;
        RenderType rt = RT.computeIfAbsent(d.variant, v -> RenderType.entityCutoutNoCull(new ResourceLocation("stalinterior", "textures/entity/door_" + v + ".png")));
        VertexConsumer vc = buf.getBuffer(rt);
        float yrot = switch (s.getValue(ZDoor.FACING)) { case EAST -> 90; case SOUTH -> 180; case WEST -> 270; default -> 0; };
        boolean right = s.getValue(ZDoor.RIGHT);
        float ang = be.prevAngle + (be.angle - be.prevAngle) * pt;
        if (ZDoor.wide(d.variant) && be.getLevel() != null) {
            // вставка: половина бокового блока, дальняя от двери, — копия соседнего блока стены (закрывает просвет)
            net.minecraft.core.Direction sd = ZDoor.sideDir(s);
            BlockState prev = null;
            for (int y = 0; y < 2; y++) {
                net.minecraft.core.BlockPos q = be.getBlockPos().relative(sd).above(y);
                BlockState f = be.getLevel().getBlockState(q.relative(sd));
                if (!ZDoor.filler(f)) f = prev;          // сверху стена «особенная» (тонкая/мимик) — берём материал снизу
                if (f == null) continue;
                prev = f;
                pose.pushPose();
                pose.translate(sd.getStepX(), y, sd.getStepZ());
                int ax = sd.getAxis() == net.minecraft.core.Direction.Axis.X ? 0 : 2;
                float lo = (ax == 0 ? sd.getStepX() : sd.getStepZ()) > 0 ? 0.5f : 0f;
                halfBlock(be.getLevel(), q, f, pose, buf, ax, lo, lo + 0.5f);
                pose.popPose();
            }
        }
        if (be.top != null && be.getLevel() != null) {
            // вставка над дверью: от верха полотна (2.25) до потолка блока
            net.minecraft.core.Direction sd = ZDoor.sideDir(s);
            int cols = ZDoor.wide(d.variant) ? 2 : 1;
            for (int k = 0; k < cols; k++) {
                net.minecraft.core.BlockPos q = be.getBlockPos().above(2).relative(sd, k);
                BlockState above = be.getLevel().getBlockState(q);
                if (!above.isAir() && !(above.getBlock() instanceof ZDoor)) continue;
                pose.pushPose(); pose.translate(k * sd.getStepX(), 2, k * sd.getStepZ());
                halfBlock(be.getLevel(), q, be.top, pose, buf, 1, 0.25f, 1f);
                pose.popPose();
            }
        }
        pose.pushPose();
        pose.translate(0.5, 0, 0.5);
        pose.mulPose(Axis.YP.rotationDegrees(-yrot));
        pose.translate(-0.5, 0, -0.5);
        if (right) { pose.translate(1, 0, 0); pose.scale(-1, 1, 1); }
        // петли: внутренний край левого косяка, задняя грань полотна
        float T = ZDoor.thick(d.variant);
        pose.translate(0, 0, (8 - T / 2) / 16);
        pose.mulPose(Axis.YP.rotationDegrees(ang));
        String v = d.variant;
        TWv = v.equals("podezd_metal") || v.equals("podezd_wood") || v.equals("kitchen_glass") ? 128f : 64f;
        if (v.equals("podezd_metal")) {
            // узкая неподвижная створка (8 px в соседнем блоке)
            pose.pushPose(); pose.mulPose(Axis.YP.rotationDegrees(-ang));
            Matrix4f m0 = pose.last().pose(); Matrix3f n0 = pose.last().normal();
            box(vc, m0, n0, light, 16, 0, 0, 24, 36, T, new float[]{64, 0, 84, 160}, new float[]{84, 0, 64, 160}, new float[]{60, 0, 64, 160});
            float[] ic = {16, 164, 24, 176};
            box(vc, m0, n0, light, 18, 20, T, 22, 25, T + 0.7f, ic, ic, new float[]{8, 164, 16, 172});   // домофон
            pose.popPose();
        }
        Matrix4f m = pose.last().pose(); Matrix3f n = pose.last().normal();
        float W = ZDoor.width(v), H = 36;
        box(vc, m, n, light, 0, 0, 0, W, H, T,
                new float[]{0, 0, 60, 160}, new float[]{60, 0, 0, 160}, new float[]{60, 0, 64, 160});
        float[] br = {0, 164, 8, 172}, ir = {8, 164, 16, 172};
        H_vc = vc; H_m = m; H_n = n; H_l = light; H_T = T;
        float hy = 15.5f;   // ~1 м от пола
        switch (v) {
            case "podezd_metal" -> {
                float hx = W - 2f;
                // снаружи: длинная вертикальная труба-ручка на двух стойках
                hb(1, hx - 0.3f, 10, 0, hx + 0.3f, 10.6f, 1.3f, br); hb(1, hx - 0.3f, 22.4f, 0, hx + 0.3f, 23, 1.3f, br);
                hb(1, hx - 0.4f, 9.2f, 1.3f, hx + 0.4f, 23.8f, 2.1f, br);
                hb(1, hx - 0.5f, hy - 4, 0, hx + 0.5f, hy - 3, 0.25f, ir);          // личинка замка
                // внутри: нажимная ручка на планке + вертушок
                lever(-1, hx, hy, br); hb(-1, hx - 0.6f, hy - 5, 0, hx + 0.6f, hy - 3.8f, 0.7f, br);
            }
            case "podezd", "podezd_wood" -> {
                float hx = W - 2.6f;
                for (int sd : new int[]{1, -1}) {             // скоба с двух сторон
                    hb(sd, hx - 0.35f, hy - 3.2f, 0, hx + 0.35f, hy - 2.6f, 1.4f, br);
                    hb(sd, hx - 0.35f, hy + 2.6f, 0, hx + 0.35f, hy + 3.2f, 1.4f, br);
                    hb(sd, hx - 0.4f, hy - 3.2f, 1.4f, hx + 0.4f, hy + 3.2f, 2f, br);
                }
                hb(1, hx - 0.9f, hy - 7.5f, 0, hx + 0.9f, hy - 4.5f, 0.3f, ir);       // накладка замка
                hb(1, hx - 0.25f, hy - 6.6f, 0.3f, hx + 0.25f, hy - 5.6f, 0.45f, br);
                hb(-1, hx - 1.4f, hy - 7.5f, 0, hx + 1.4f, hy - 4.2f, 1.1f, ir);      // накладной замок изнутри
                hb(-1, hx - 0.4f, hy - 6.2f, 1.1f, hx + 0.4f, hy - 5.4f, 1.6f, br);
            }
            case "basement" -> {
                float hx = W - 2.6f;
                for (int sd : new int[]{1, -1}) {
                    hb(sd, hx - 0.35f, hy - 3, 0, hx + 0.35f, hy - 2.4f, 1.3f, ir);
                    hb(sd, hx - 0.35f, hy + 2.4f, 0, hx + 0.35f, hy + 3, 1.3f, ir);
                    hb(sd, hx - 0.4f, hy - 3, 1.3f, hx + 0.4f, hy + 3, 1.9f, ir);
                }
                hb(1, W - 6f, hy + 5, 0, W + 0.4f, hy + 6.2f, 0.4f, ir);             // засов
                hb(1, W - 3.4f, hy + 4.6f, 0, W - 2.6f, hy + 6.6f, 1f, ir);
                hb(1, W - 1.6f, hy + 2.4f, 0.4f, W - 0.2f, hy + 4.4f, 1.1f, br);      // навесной замок
                hb(1, W - 1.3f, hy + 4.4f, 0.6f, W - 0.5f, hy + 5.3f, 0.9f, ir);
            }
            case "steel", "dermatin" -> {
                float hx = W - 2.4f;
                lever(1, hx, hy, br); lever(-1, hx, hy, br);
                for (float ly : new float[]{hy + 4.5f, hy - 6.5f}) {               // два замка: броненакладки и личинки
                    hb(1, hx - 0.7f, ly - 0.7f, 0, hx + 0.7f, ly + 0.7f, 0.3f, br); hb(1, hx - 0.25f, ly - 0.45f, 0.3f, hx + 0.25f, ly + 0.45f, 0.4f, ir);
                    hb(-1, hx - 0.45f, ly - 0.9f, 0, hx + 0.45f, ly + 0.9f, 0.8f, br);   // вертушок
                }
                hb(1, W / 2 - 0.45f, 24.5f, 0, W / 2 + 0.45f, 25.4f, 0.35f, br);       // глазок
                hb(-1, W / 2 - 0.45f, 24.5f, 0, W / 2 + 0.45f, 25.4f, 0.35f, br);
            }
            default -> { float hx = W - 2.2f; lever(1, hx, hy, br); lever(-1, hx, hy, br); }
        }
        // петли
        box(vc, m, n, light, -0.3f, 5, -0.2f, 0.3f, 7.5f, T + 0.2f, ir, ir, ir);
        box(vc, m, n, light, -0.3f, 28.5f, -0.2f, 0.3f, 31f, T + 0.2f, ir, ir, ir);
        if (v.equals("kitchen_glass")) {
            // рифлёное стекло — полупрозрачное, в середине толщины полотна
            VertexConsumer gv = buf.getBuffer(GL.computeIfAbsent(v, k -> RenderType.entityTranslucent(new ResourceLocation("stalinterior", "textures/entity/door_" + k + ".png"))));
            float z = T / 2 / 16, x0 = 9 * W / 60 / 16, x1 = 51 * W / 60 / 16, y0 = H * (160 - 118) / 160 / 16, y1 = H * (160 - 10) / 160 / 16;
            quad(gv, m, n, light, x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z, new float[]{73, 10, 115, 118}, 0, 0, 1);
            quad(gv, m, n, light, x1, y0, z, x0, y0, z, x0, y1, z, x1, y1, z, new float[]{115, 10, 73, 118}, 0, 0, -1);
        }
        pose.popPose();
    }

    /** Половина блока как есть (обрезка геометрии и UV, без сжатия), со светом и затенением как у блоков мира. */
    static void halfBlock(net.minecraft.world.level.Level lv, net.minecraft.core.BlockPos q, BlockState f, PoseStack pose, MultiBufferSource buf,
                          int ax, float lo, float hi) {
        net.minecraft.client.resources.model.BakedModel model = net.minecraft.client.Minecraft.getInstance().getBlockRenderer().getBlockModel(f);
        RenderType rt = net.minecraft.client.renderer.ItemBlockRenderTypes.getChunkRenderType(f);
        VertexConsumer vc = buf.getBuffer(rt);
        net.minecraft.util.RandomSource rnd = net.minecraft.util.RandomSource.create(42);
        Matrix4f m = pose.last().pose(); Matrix3f nm = pose.last().normal();
        int tint = net.minecraft.client.Minecraft.getInstance().getBlockColors().getColor(f, lv, q.relative(net.minecraft.core.Direction.UP, 0), 0);
        java.util.List<net.minecraft.client.renderer.block.model.BakedQuad> quads = new java.util.ArrayList<>(model.getQuads(f, null, rnd));
        for (net.minecraft.core.Direction dir : net.minecraft.core.Direction.values()) quads.addAll(model.getQuads(f, dir, rnd));
        float[] px = new float[4], py = new float[4], pz = new float[4], pu = new float[4], pv = new float[4];
        for (net.minecraft.client.renderer.block.model.BakedQuad bq : quads) {
            int[] v = bq.getVertices(); int st = v.length / 4;
            for (int i = 0; i < 4; i++) {
                px[i] = Float.intBitsToFloat(v[i * st]); py[i] = Float.intBitsToFloat(v[i * st + 1]); pz[i] = Float.intBitsToFloat(v[i * st + 2]);
                pu[i] = Float.intBitsToFloat(v[i * st + 4]); pv[i] = Float.intBitsToFloat(v[i * st + 5]);
            }
            float[] c = ax == 0 ? px : ax == 1 ? py : pz;
            float cmin = Math.min(Math.min(c[0], c[1]), Math.min(c[2], c[3])), cmax = Math.max(Math.max(c[0], c[1]), Math.max(c[2], c[3]));
            net.minecraft.core.Direction qd = bq.getDirection();
            int qa = qd.getAxis() == net.minecraft.core.Direction.Axis.X ? 0 : qd.getAxis() == net.minecraft.core.Direction.Axis.Y ? 1 : 2;
            float cap = Float.NaN;   // грань на срезе: берём наружную грань той же стороны и переносим в плоскость среза — блок не «полый»
            if (qa == ax && cmax - cmin < 1e-4f) {
                if (lo > 1e-4f && qd.getAxisDirection() == net.minecraft.core.Direction.AxisDirection.NEGATIVE && cmax <= lo + 1e-4f) cap = lo;
                else if (hi < 1 - 1e-4f && qd.getAxisDirection() == net.minecraft.core.Direction.AxisDirection.POSITIVE && cmin >= hi - 1e-4f) cap = hi;
            }
            if (Float.isNaN(cap) && (cmax <= lo + 1e-4f || cmin >= hi - 1e-4f)) continue;
            float[] nc = new float[4], nu = new float[4], nv = new float[4];
            if (!Float.isNaN(cap)) { for (int i = 0; i < 4; i++) { nc[i] = cap; nu[i] = pu[i]; nv[i] = pv[i]; } }
            else
            for (int i = 0; i < 4; i++) {
                nc[i] = c[i]; nu[i] = pu[i]; nv[i] = pv[i];
                float tgt = c[i] < lo ? lo : c[i] > hi ? hi : c[i];
                if (tgt == c[i]) continue;
                // соседняя вершина, отличающаяся по оси: по ней интерполируем UV до границы
                int j = Math.abs(c[(i + 1) & 3] - c[i]) > 1e-5f ? (i + 1) & 3 : (i + 3) & 3;
                float t = (tgt - c[i]) / (c[j] - c[i]);
                nc[i] = tgt; nu[i] = pu[i] + (pu[j] - pu[i]) * t; nv[i] = pv[i] + (pv[j] - pv[i]) * t;
            }
            net.minecraft.core.Direction d = bq.getDirection();
            float shade = lv.getShade(d, bq.isShade());
            float r = shade, g = shade, b = shade;
            if (bq.isTinted() && tint != -1) { r *= (tint >> 16 & 255) / 255f; g *= (tint >> 8 & 255) / 255f; b *= (tint & 255) / 255f; }
            int light = net.minecraft.client.renderer.LevelRenderer.getLightColor(lv, q.relative(d));
            for (int i = 0; i < 4; i++) {
                float x = ax == 0 ? nc[i] : px[i], yy = ax == 1 ? nc[i] : py[i], z = ax == 2 ? nc[i] : pz[i];
                vc.vertex(m, x, yy, z).color(r, g, b, 1f).uv(nu[i], nv[i]).overlayCoords(OverlayTexture.NO_OVERLAY).uv2(light)
                        .normal(nm, d.getStepX(), d.getStepY(), d.getStepZ()).endVertex();
            }
        }
    }

    static VertexConsumer H_vc; static Matrix4f H_m; static Matrix3f H_n; static int H_l; static float H_T;
    /** деталь фурнитуры: sd=1 — лицевая сторона, -1 — обратная; d0..d1 — отступ от поверхности полотна */
    static void hb(int sd, float x0, float y0, float d0, float x1, float y1, float d1, float[] uv) {
        float z0 = sd > 0 ? H_T + d0 : -d1, z1 = sd > 0 ? H_T + d1 : -d0;
        box(H_vc, H_m, H_n, H_l, x0, y0, z0, x1, y1, z1, uv, uv, uv);
    }
    /** советская нажимная ручка: длинная планка, розетка, ручка к петлям с загнутым концом, скважина */
    static void lever(int sd, float hx, float hy, float[] uv) {
        hb(sd, hx - 0.55f, hy - 4.2f, 0, hx + 0.55f, hy + 1.6f, 0.25f, uv);        // планка
        hb(sd, hx - 0.18f, hy - 3.3f, 0.25f, hx + 0.18f, hy - 2.5f, 0.3f, new float[]{8, 164, 16, 172}); // скважина
        hb(sd, hx - 0.4f, hy - 0.4f, 0.25f, hx + 0.4f, hy + 0.4f, 0.75f, uv);     // розетка
        hb(sd, hx - 3.4f, hy - 0.22f, 0.65f, hx + 0.2f, hy + 0.32f, 1.05f, uv);   // рычаг
        hb(sd, hx - 3.4f, hy - 0.6f, 0.55f, hx - 2.9f, hy + 0.32f, 1.0f, uv);     // загнутый конец
    }

    /** коробка в пикселях; uv: перед, зад, бока (верх/низ берут бока) */
    static void box(VertexConsumer vc, Matrix4f m, Matrix3f n, int light, float x0, float y0, float z0, float x1, float y1, float z1,
                    float[] front, float[] back, float[] side) {
        x0 /= 16; y0 /= 16; z0 /= 16; x1 /= 16; y1 /= 16; z1 /= 16;
        quad(vc, m, n, light, x0, y0, z1, x1, y0, z1, x1, y1, z1, x0, y1, z1, front, 0, 0, 1);
        quad(vc, m, n, light, x1, y0, z0, x0, y0, z0, x0, y1, z0, x1, y1, z0, back, 0, 0, -1);
        quad(vc, m, n, light, x1, y0, z1, x1, y0, z0, x1, y1, z0, x1, y1, z1, side, 1, 0, 0);
        quad(vc, m, n, light, x0, y0, z0, x0, y0, z1, x0, y1, z1, x0, y1, z0, side, -1, 0, 0);
        quad(vc, m, n, light, x0, y1, z1, x1, y1, z1, x1, y1, z0, x0, y1, z0, side, 0, 1, 0);
        quad(vc, m, n, light, x0, y0, z0, x1, y0, z0, x1, y0, z1, x0, y0, z1, side, 0, -1, 0);
    }

    static void quad(VertexConsumer vc, Matrix4f m, Matrix3f n, int light,
                     float ax, float ay, float az, float bx, float by, float bz, float cx, float cy, float cz, float dx, float dy, float dz,
                     float[] uv, float nx, float ny, float nz) {
        float u0 = uv[0] / TWv, v1 = uv[3] / TH, u1 = uv[2] / TWv, v0 = uv[1] / TH;
        v(vc, m, n, light, ax, ay, az, u0, v1, nx, ny, nz);
        v(vc, m, n, light, bx, by, bz, u1, v1, nx, ny, nz);
        v(vc, m, n, light, cx, cy, cz, u1, v0, nx, ny, nz);
        v(vc, m, n, light, dx, dy, dz, u0, v0, nx, ny, nz);
    }

    static void v(VertexConsumer vc, Matrix4f m, Matrix3f n, int light, float x, float y, float z, float u, float v, float nx, float ny, float nz) {
        vc.vertex(m, x, y, z).color(255, 255, 255, 255).uv(u, v).overlayCoords(OverlayTexture.NO_OVERLAY).uv2(light).normal(n, nx, ny, nz).endVertex();
    }

    @Override public boolean shouldRenderOffScreen(ZDoorBE be) { return true; }
    @Override public int getViewDistance() { return 96; }
}
