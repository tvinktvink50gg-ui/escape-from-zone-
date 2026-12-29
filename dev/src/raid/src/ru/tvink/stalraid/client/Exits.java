package ru.tvink.stalraid.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.Font;
import net.minecraft.client.renderer.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;

/** Выходы в мире: вблизи — светящаяся кромка по земле и подпись, по клавише N — подписи всех выходов сквозь стены. */
final class Exits {
    static final int N = 48; static final double NEAR = 72;
    private static float[] H = new float[0]; private static long at = Long.MIN_VALUE, when; private static int rad;

    static void world(PoseStack ps, Camera cam) {
        Minecraft mc = Minecraft.getInstance(); CompoundTag r = ClientData.raid; if (r == null || mc.player == null || mc.level == null || mc.options.hideGui) return;
        long now = System.currentTimeMillis(); double all = Mth.clamp((ClientData.listUntil - now) / 500.0, 0, 1); Vec3 c = cam.getPosition(); ListTag l = r.getList("exits", 10); CompoundTag best = null; double bd = NEAR;
        for (Tag t : l) { CompoundTag e = (CompoundTag) t; BlockPos p = BlockPos.of(e.getLong("p")); double d = Math.sqrt(p.distToCenterSqr(c)); if (d < bd) { bd = d; best = e; } }
        if (best == null && all <= 0) return;
        ps.pushPose(); ps.translate(-c.x, -c.y, -c.z);
        if (best != null) rim(ps, mc, best, bd, now);
        var bs = mc.renderBuffers().bufferSource(); boolean any = false; java.util.List<Vec3> used = new java.util.ArrayList<>(); RenderSystem.disableDepthTest();
        for (Tag t : l) {
            CompoundTag e = (CompoundTag) t; Vec3 p = Vec3.atBottomCenterOf(BlockPos.of(e.getLong("p"))).add(0, 3.4, 0); double d = p.distanceTo(c), a = Math.max(all, e == best ? Mth.clamp((NEAR - d) / 14, 0, 1) : 0); if (a < .03) continue; int st = e.getInt("st"), row = 0; any = true; Vec3 u = p.subtract(c).normalize(); for (Vec3 o : used) if (o.dot(u) > .985) row++; used.add(u);      // в одну сторону — строкой выше
           
            label(ps, cam, bs, p, c, d, "Выход: " + e.getString("name"), (int) d + " м  ·  " + Hud.state(e), Hud.color(st), a, row);
        }
        if (any) bs.endBatch(); RenderSystem.enableDepthTest(); ps.popPose();
    }

    /** кромка: по кругу выхода, высота — по земле; закрытый — тусклая и невысокая */
    private static void rim(PoseStack ps, Minecraft mc, CompoundTag e, double d, long now) {
        BlockPos p = BlockPos.of(e.getLong("p")); int st = e.getInt("st"), c = Hud.color(st); float r = Math.max(2, e.contains("r") ? e.getInt("r") : 3) + .5f; double x = p.getX() + .5, z = p.getZ() + .5;
        if (at != e.getLong("p") || rad != (int) r || now - when > 3000) { at = e.getLong("p"); rad = (int) r; when = now; H = new float[N]; for (int i = 0; i < N; i++) H[i] = ground(mc, x + Math.cos(i * Math.PI * 2 / N) * r, z + Math.sin(i * Math.PI * 2 / N) * r, p.getY()); }
        float k = (float) (Mth.clamp((NEAR - d) / 14, 0, 1) * (.86 + .14 * Math.sin(now / 420.0))); boolean open = st == 1 || st == 3; float h = open ? 3f : 1.2f, a = open ? .6f : .3f; Matrix4f m = ps.last().pose();
        RenderSystem.enableBlend(); RenderSystem.blendFunc(com.mojang.blaze3d.platform.GlStateManager.SourceFactor.SRC_ALPHA, com.mojang.blaze3d.platform.GlStateManager.DestFactor.ONE_MINUS_SRC_ALPHA); RenderSystem.disableCull(); RenderSystem.enableDepthTest(); RenderSystem.depthMask(false); RenderSystem.setShader(GameRenderer::getPositionColorShader);
        BufferBuilder b = Tesselator.getInstance().getBuilder(); b.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_COLOR);
        for (int i = 0; i < N; i++) {
            int j = (i + 1) % N; double u = i * Math.PI * 2 / N, v = (i + 1) * Math.PI * 2 / N, x0 = x + Math.cos(u) * r, z0 = z + Math.sin(u) * r, x1 = x + Math.cos(v) * r, z1 = z + Math.sin(v) * r, y0 = H[i] + .03, y1 = H[j] + .03;
            Tool.q(b, m, x0, y0, z0, x1, y1, z1, x1, y1 + h, z1, x0, y0 + h, z0, c, a * k, 0); Tool.q(b, m, x0, y0, z0, x1, y1, z1, x1, y1 + .09, z1, x0, y0 + .09, z0, c, .95f * k, .95f * k);
            double q = (r - .35) / r, X0 = x + (x0 - x) * q, Z0 = z + (z0 - z) * q, X1 = x + (x1 - x) * q, Z1 = z + (z1 - z) * q; Tool.q(b, m, x0, y0, z0, x1, y1, z1, X1, y1, Z1, X0, y0, Z0, c, .55f * k, .1f * k);
        }
        Tesselator.getInstance().end(); RenderSystem.depthMask(true); RenderSystem.enableCull(); RenderSystem.disableBlend(); RenderSystem.defaultBlendFunc();
    }
    /** земля рядом с высотой выхода: под навесом и в помещении — не крыша, а пол */
    private static float ground(Minecraft mc, double x, double z, int y) {
        int X = Mth.floor(x), Z = Mth.floor(z), top = mc.level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, X, Z); BlockPos.MutableBlockPos q = new BlockPos.MutableBlockPos(); int s = Math.min(top, y + 5);
        for (int k = s; k > y - 7; k--) { var b = mc.level.getBlockState(q.set(X, k - 1, Z)); var v = b.getCollisionShape(mc.level, q); if (!v.isEmpty() && v.max(net.minecraft.core.Direction.Axis.Y) > .05) { if (k < y + 3 || k == top) return (float) (k - 1 + Math.min(1, v.max(net.minecraft.core.Direction.Axis.Y))); } else if (!b.getFluidState().isEmpty()) return k - .1f; }
        return y;
    }
    /** подпись одной и той же величины на экране; далёкая рисуется ближе, чтобы не обрезалась дальностью прорисовки */
    private static void label(PoseStack ps, Camera cam, MultiBufferSource bs, Vec3 p, Vec3 c, double d, String s, String t, int col, double a, int row) {
        Vec3 w = d > 40 ? c.add(p.subtract(c).scale(40 / d)) : p; double n = Math.max(1, w.distanceTo(c)); float k = (float) (.0034 * Math.max(n, 4)); Font f = Gui.font(); Component x = Gui.t(s, Gui.BOLD), y = Gui.t(t, Gui.UI); int bg = (int) (a * 170) << 24 | 0x0B0D0E; ps.pushPose(); ps.translate(w.x, w.y, w.z); ps.mulPose(cam.rotation()); ps.scale(-k, -k, k); Matrix4f m = ps.last().pose();
        for (int i = 0; i < 2; i++) { f.drawInBatch(x, -f.width(x) / 2f, -11 - row * 25, Hud.alpha(a, col), false, m, bs, Font.DisplayMode.SEE_THROUGH, i == 0 ? bg : 0, 15728880); f.drawInBatch(y, -f.width(y) / 2f, -row * 25, Hud.alpha(a, 0xE6E8E0), false, m, bs, Font.DisplayMode.SEE_THROUGH, i == 0 ? bg : 0, 15728880); if (bs instanceof MultiBufferSource.BufferSource q) q.endBatch(); }      // подложка ложится поверх букв — буквы второй раз
        ps.popPose();
    }
}
