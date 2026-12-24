package ru.tvink.stalloot.client;

import com.mojang.blaze3d.vertex.*;
import com.mojang.math.Axis;
import java.io.*;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.blockentity.*;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.*;
import net.minecraft.core.particles.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.ViewportEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import org.joml.*;
import java.lang.Math;
import ru.tvink.stalloot.LootMod;
import ru.tvink.stalloot.gate.*;

/** Рисует шлюз от главного блока: рама, створки, засовы, диск, шестерни, маячки. Свет — по сетке перед и за воротами, от маячков — бегущие блики */
public final class GateRenderer implements BlockEntityRenderer<GateBE> {
    static ResourceLocation r(String s) { return new ResourceLocation(LootMod.ID, s); } static final ResourceLocation GLOW = r("textures/gate/glow.png"), BEAM = r("textures/gate/beam.png");
    /** часть: q×4 вершин по 8 чисел (x y z u v nx ny nz) и нормаль каждой грани */
    static final class Part { float[] v, n; int q; } static final Map<String, Map<String, Part>> MESH = new HashMap<>();
    static Map<String, Part> mesh(String id) {
        return MESH.computeIfAbsent(id, k -> { Map<String, Part> m = new LinkedHashMap<>(); try (DataInputStream d = new DataInputStream(new BufferedInputStream(Minecraft.getInstance().getResourceManager().open(r("gate/" + k + ".bin")), 1 << 16))) { int c = d.readInt(); for (int i = 0; i < c; i++) { String s = new String(d.readNBytes(d.readUnsignedByte())); Part p = new Part(); p.q = d.readInt(); p.v = new float[p.q * 32]; for (int j = 0; j < p.v.length; j++) p.v[j] = d.readFloat(); p.n = new float[p.q * 3]; float[] v = p.v; for (int j = 0; j < p.q; j++) { int o = j * 32; Vector3f a = new Vector3f(v[o + 8] - v[o], v[o + 9] - v[o + 1], v[o + 10] - v[o + 2]).cross(v[o + 16] - v[o], v[o + 17] - v[o + 1], v[o + 18] - v[o + 2]).normalize(); p.n[j * 3] = a.x; p.n[j * 3 + 1] = a.y; p.n[j * 3 + 2] = a.z; } m.put(s, p); } } catch (IOException e) { LootMod.LOG.error("[шлюзы] " + k, e); } return m; });
    }
    public GateRenderer(BlockEntityRendererProvider.Context c) { }
    @Override public int getViewDistance() { return 160; } @Override public boolean shouldRenderOffScreen(GateBE e) { return true; }

    /** свет перед (0) и за (1) воротами: блочный и небесный по клеткам */
    static final class Light { int w, h; float[][] b = new float[2][], s = new float[2][]; long at = -100; }
    static Light light(GateBE e) {
        Light l = e.client instanceof Light q ? q : new Light(); e.client = l; long now = e.getLevel().getGameTime(); if (now - l.at < 6 && now >= l.at) return l; l.at = now; Direction f = e.face(); l.w = e.kind.w + 2; l.h = e.kind.h + 1; Level w = e.getLevel();
        for (int k = 0; k < 2; k++) { float[] b = new float[l.w * l.h], s = new float[l.w * l.h]; for (int x = 0; x < l.w; x++) for (int y = 0; y < l.h; y++) { BlockPos p = Gates.at(e.getBlockPos(), f, x - l.w / 2, y).relative(f, k == 0 ? 1 : -1); if (w.getBlockState(p).isSolidRender(w, p)) p = p.relative(f, k == 0 ? 1 : -1); b[y * l.w + x] = w.getBrightness(LightLayer.BLOCK, p); s[y * l.w + x] = w.getBrightness(LightLayer.SKY, p); } l.b[k] = b; l.s[k] = s; } return l;
    }
    static float at(float[] a, int w, int h, float x, float y) { x = Mth.clamp(x, 0, w - 1.001f); y = Mth.clamp(y, 0, h - 1.001f); int i = (int) x, j = (int) y; float u = x - i, v = y - j; float p = a[j * w + i] * (1 - u) + a[j * w + i + 1] * u, q = a[(j + 1) * w + i] * (1 - u) + a[(j + 1) * w + i + 1] * u; return p * (1 - v) + q * v; }

    @Override public void render(GateBE e, float pt, PoseStack ps, MultiBufferSource bs, int packed, int ov) {
        if (!e.isCore()) return; var K = e.kind; float t = Mth.lerp(pt, e.t0, e.t); Map<String, Part> M = mesh(K.id); Light L = light(e); Minecraft mc = Minecraft.getInstance(); Vec3 c = mc.gameRenderer.getMainCamera().getPosition(); BlockPos o = e.getBlockPos(); float yaw = -e.face().toYRot(); boolean act = e.moving(); double time = e.getLevel().getGameTime() + pt;
        Vector3f cam = new Vector3f((float) (c.x - o.getX() - .5), (float) (c.y - o.getY()), (float) (c.z - o.getZ() - .5)).rotateY((float) Math.toRadians(-yaw)); boolean near = cam.x * cam.x + (cam.y - 2) * (cam.y - 2) + cam.z * cam.z < 15 * 15; ps.pushPose(); ps.translate(.5, 0, .5); ps.mulPose(Axis.YP.rotationDegrees(yaw)); VertexConsumer vc = bs.getBuffer(GateTex.type(K.id));
        float lx = K.w / 2f + (K == Gates.Kind.VAULT ? -.2f : .2f), ly = K.h + .82f; float[] beam = act ? new float[]{(float) Math.cos(time * .21), (float) Math.sin(time * .21), lx, ly} : null;
        for (var x : M.entrySet()) { String n = x.getKey(); boolean det = n.endsWith(".d"); if (det && !near) continue; if (det) n = n.substring(0, n.length() - 2); draw(ps, vc, x.getValue(), move(K, n, t), cam, L, beam, act && n.equals("lamp")); }
        if (act) { VertexConsumer g = bs.getBuffer(RenderType.eyes(GLOW)); for (int i = 0; i < 4; i++) { float x = i % 2 == 0 ? lx : -lx, z = i < 2 ? .68f : -.68f; if (z * cam.z < 0) continue; ps.pushPose(); ps.translate(x, ly, z); Vector3f q = new Vector3f(cam).sub(x, ly, z); ps.mulPose(Axis.YP.rotation((float) Math.atan2(q.x, q.z))); ps.mulPose(Axis.XP.rotation(-(float) Math.atan2(q.y, Math.hypot(q.x, q.z)))); float sz = .55f + .5f * Math.max(0, (beam[0] * (i % 2 == 0 ? 1 : -1) * q.x + beam[1] * q.z) / q.length()); quad(ps, g, sz, 0, .12f); ps.popPose(); }
            VertexConsumer m = bs.getBuffer(RenderType.eyes(BEAM)); for (int i = 0; i < 4; i++) { float x = i % 2 == 0 ? lx : -lx, z = i < 2 ? .68f : -.68f, a = (float) Math.atan2(beam[1], beam[0] * (i % 2 == 0 ? 1 : -1)); for (int k = 0; k < 2; k++) { ps.pushPose(); ps.translate(x, ly, z); ps.mulPose(Axis.YP.rotation(-a - (float) Math.PI / 2 + k * (float) Math.PI)); for (int j = 0; j < 2; j++) { ps.mulPose(Axis.ZP.rotationDegrees(90 * j + 45)); fan(ps, m, .95f, 3.4f); } ps.popPose(); } } }
        ps.popPose();
    }
    static void quad(PoseStack ps, VertexConsumer b, float s, float y, float z) { Matrix4f m = ps.last().pose(); Matrix3f n = ps.last().normal(); for (int i = 0; i < 4; i++) { float u = i == 0 || i == 3 ? 0 : 1, v = i < 2 ? 1 : 0; b.vertex(m, (u * 2 - 1) * s, (1 - v * 2) * s + y, z).color(255, 255, 255, 255).uv(u, v).overlayCoords(OverlayTexture.NO_OVERLAY).uv2(15728880).normal(n, 0, 1, 0).endVertex(); } }
    static void fan(PoseStack ps, VertexConsumer b, float w, float l) { Matrix4f m = ps.last().pose(); Matrix3f n = ps.last().normal(); for (int k = 0; k < 2; k++) for (int j = 0; j < 4; j++) { int i = k == 0 ? j : 3 - j; float u = i == 0 || i == 3 ? 0 : 1, v = i < 2 ? 0 : 1; b.vertex(m, (u * 2 - 1) * w, 0, -v * l).color(255, 255, 255, 255).uv(u, v).overlayCoords(OverlayTexture.NO_OVERLAY).uv2(15728880).normal(n, 0, 1, 0).endVertex(); } }

    /** где часть в этот миг */
    static Matrix4f move(Gates.Kind K, String n, float t) {
        Matrix4f m = new Matrix4f(); if (n.equals("frame") || n.equals("lamp")) return m; float d = (float) Math.toRadians(K.disc(t));
        if (K == Gates.Kind.VAULT) { m.translate(-2.72f, 0, .70f + K.pop(t)).rotateY((float) -Math.toRadians(K.swing(t))).translate(2.72f, 0, -.70f); if (n.equals("disc")) m.translate(0, 2.38f, 0).rotateZ(-d).translate(0, -2.38f, 0); if (n.equals("bolts")) { float k = 1 - K.bolt(t) / 2.4f; m.translate(0, 2.38f, 0).scale(k, k, 1).translate(0, -2.38f, 0); } return m; }
        float l = K.leaf(t), h = K.h / 2f; return switch (n) { case "right" -> m.translate(l, 0, 0); case "left" -> m.translate(-l, 0, 0); case "bolts" -> m.translate(l + K.bolt(t), 0, 0); case "disc" -> m.translate(l, h, 0).rotateZ(-d).translate(0, -h, 0); case "gear0", "gear1" -> { float x = K.w * (n.equals("gear0") ? -.31f : .31f), y = K.h + .5f; yield m.translate(x, y, 0).rotateZ((n.equals("gear0") ? 1 : -1) * l / .29f).translate(-x, -y, 0); } default -> m; };
    }
    static void draw(PoseStack ps, VertexConsumer vc, Part p, Matrix4f T, Vector3f cam, Light L, float[] beam, boolean glow) {
        Matrix4f P = ps.last().pose(); Matrix3f N = ps.last().normal(); float[] v = p.v, fn = p.n; boolean id = (T.properties() & Matrix4fc.PROPERTY_IDENTITY) != 0; Matrix3f R = T.normal(new Matrix3f()); Vector3f a = new Vector3f(), n = new Vector3f(), q = new Vector3f();
        for (int i = 0; i < p.q; i++) {
            int o = i * 32; n.set(fn[i * 3], fn[i * 3 + 1], fn[i * 3 + 2]); a.set(v[o], v[o + 1], v[o + 2]); if (!id) { R.transform(n); T.transformPosition(a); } if (n.x * (cam.x - a.x) + n.y * (cam.y - a.y) + n.z * (cam.z - a.z) <= 0) continue; int side = n.z > .25f || n.z > -.25f && a.z > 0 ? 0 : 1; float[] lb = L.b[side], ls = L.s[side];
            for (int j = 0; j < 4; j++) {
                int k = o + j * 8; a.set(v[k], v[k + 1], v[k + 2]); n.set(v[k + 5], v[k + 6], v[k + 7]); if (!id) { T.transformPosition(a); R.transform(n); } float x = a.x, y = a.y, z = a.z, b, s, r = 1, g = 1, u = 1;
                if (glow) { b = s = 15; } else { float gx = x + (L.w - 1) / 2f, gy = y - .5f; b = at(lb, L.w, L.h, gx, gy); s = at(ls, L.w, L.h, gx, gy); if (beam != null) { float add = 0; for (int m = -1; m <= 1; m += 2) { float dx = x - m * beam[2], dy = y - beam[3], dz = z - (z > 0 ? .68f : -.68f), d2 = dx * dx + dy * dy + dz * dz, c = (dx * beam[0] * m + Math.abs(dz) * beam[1] * (z > 0 ? 1 : -1) * 1) / (float) Math.sqrt(dx * dx + dz * dz + .02f); c = Math.abs(c); c = c * c; c *= c; add += c / (1 + d2 * .16f); } add = Math.min(1, add); b = Math.max(b, b + (13 - b) * add); g = 1 - .28f * add; u = 1 - .62f * add; } }
                N.transform(n); P.transformPosition(a, q); vc.vertex(q.x, q.y, q.z, r, g, u, 1, v[k + 3], v[k + 4], OverlayTexture.NO_OVERLAY, (int) (b * 16) | (int) (s * 16) << 16, n.x, n.y, n.z);
            }
        }
    }

    // ------------------------------------------------------------------ пар, пыль, дрожь
    static float shake; static float jolt;
    public static void tick(GateBE e) {
        if (e.dir == 0) return; var mc = Minecraft.getInstance(); if (mc.player == null) return; double d = Math.sqrt(mc.player.distanceToSqr(e.mid())); var K = e.kind; float t = e.t; Direction f = e.face(), r = f.getCounterClockWise(); Vec3 c = Vec3.atBottomCenterOf(e.getBlockPos()); RandomSource q = e.getLevel().random; Level w = e.getLevel(); boolean v = K == Gates.Kind.VAULT;
        if (t > 50 && t < K.time - 8 && d < 22) shake = Math.max(shake, (float) (.10 * (1 - d / 22))); if ((e.dir > 0 && t >= K.time - 8 && t < K.time - 7 || e.dir < 0 && t <= 52 && t > 51) && d < 30) jolt = (float) (1.1 * (1 - d / 30)); if (d > 48) return;
        if (e.dir > 0 && t > (v ? 46 : 40) && t < (v ? 58 : 54)) for (int i = 0; i < 7; i++) { double x = (q.nextDouble() - .5) * .3, y = q.nextDouble() * K.h; if (v) { double a = q.nextDouble() * 6.28; x = Math.cos(a) * 2.25; y = Math.max(.1, 2.38 + Math.sin(a) * 2.25); } int k = q.nextBoolean() ? 1 : -1; double o = k * (v ? .66 : .54), vx = v ? x * .035 : (q.nextDouble() - .5) * .10, vz = k * (.05 + q.nextDouble() * .11), vy = v ? (y - 2.38) * .03 : (q.nextDouble() - .4) * .04; puff(c.x + r.getStepX() * x + f.getStepX() * o, c.y + y, c.z + r.getStepZ() * x + f.getStepZ() * o, r.getStepX() * vx + f.getStepX() * vz, vy, r.getStepZ() * vx + f.getStepZ() * vz, .10f + q.nextFloat() * .1f, 26 + q.nextInt(26), .5f); }
        if ((e.dir > 0 && t >= K.time - 8 && t < K.time - 7 || e.dir < 0 && t <= 52 && t > 51)) for (int i = 0; i < 26; i++) { double x = (q.nextDouble() - .5) * K.w, o = (q.nextBoolean() ? 1 : -1) * (.6 + q.nextDouble() * .3); puff(c.x + r.getStepX() * x + f.getStepX() * o, c.y + .1 + q.nextDouble() * .2, c.z + r.getStepZ() * x + f.getStepZ() * o, f.getStepX() * o * .05, .01, f.getStepZ() * o * .05, .15f + q.nextFloat() * .15f, 30 + q.nextInt(30), .22f); }
        if (t > 50 && t < K.time - 6 && q.nextInt(2) == 0) { double x = (q.nextDouble() - .5) * K.w, o = (q.nextBoolean() ? 1 : -1) * .62; w.addParticle(new BlockParticleOption(ParticleTypes.FALLING_DUST, net.minecraft.world.level.block.Blocks.GRAVEL.defaultBlockState()), c.x + r.getStepX() * x + f.getStepX() * o, c.y + K.h - .1, c.z + r.getStepZ() * x + f.getStepZ() * o, 0, 0, 0); }
    }
    // ---- мягкие клубы пара и пыли: обычные частицы игры — глубину не пишут, поэтому сквозь них не «проваливаются» стены, и шейдеры рисуют их как дым
    static final ResourceLocation SOFT = r("textures/gate/puff.png"); private static net.minecraft.client.renderer.ShaderInstance soft;
    /** свой шейдер: игровой отбрасывает всё прозрачнее 0,1 — у клубов были резаные края */
    static void shaders(net.minecraftforge.client.event.RegisterShadersEvent e) { try { e.registerShader(new net.minecraft.client.renderer.ShaderInstance(e.getResourceProvider(), r("puff"), com.mojang.blaze3d.vertex.DefaultVertexFormat.PARTICLE), q -> soft = q); } catch (IOException x) { LootMod.LOG.error("[шлюзы] шейдер пара", x); } }
    private static java.lang.invoke.MethodHandle pack; private static Object iris; static { try { Class<?> c = Class.forName("net.irisshaders.iris.api.v0.IrisApi"); iris = c.getMethod("getInstance").invoke(null); pack = java.lang.invoke.MethodHandles.publicLookup().unreflect(c.getMethod("isShaderPackInUse")); } catch (Throwable ignored) { } }
    private static boolean packs() { if (pack == null) return false; try { return (boolean) pack.invoke(iris); } catch (Throwable t) { pack = null; return false; } }
    private static final net.minecraft.client.particle.ParticleRenderType SHEET = new net.minecraft.client.particle.ParticleRenderType() {
        @Override public void begin(com.mojang.blaze3d.vertex.BufferBuilder b, net.minecraft.client.renderer.texture.TextureManager t) { com.mojang.blaze3d.systems.RenderSystem.depthMask(false); if (soft != null && !packs()) com.mojang.blaze3d.systems.RenderSystem.setShader(() -> soft); com.mojang.blaze3d.systems.RenderSystem.setShaderTexture(0, SOFT); com.mojang.blaze3d.systems.RenderSystem.enableBlend(); com.mojang.blaze3d.systems.RenderSystem.defaultBlendFunc(); b.begin(com.mojang.blaze3d.vertex.VertexFormat.Mode.QUADS, com.mojang.blaze3d.vertex.DefaultVertexFormat.PARTICLE); }
        @Override public void end(com.mojang.blaze3d.vertex.Tesselator t) { t.end(); com.mojang.blaze3d.systems.RenderSystem.depthMask(true); }
        @Override public String toString() { return "stalloot:gate_steam"; }
    };
    static void puff(double x, double y, double z, double vx, double vy, double vz, float s, int max, float a) { Minecraft mc = Minecraft.getInstance(); if (mc.level != null) mc.particleEngine.add(new Puff(mc.level, x, y, z, vx, vy, vz, s, max, a)); }
    static final class Puff extends net.minecraft.client.particle.Particle {
        private final float s, a, rot; private final double[] box = new double[6];                                  // box — свободное место вокруг: клуб не выходит за стены, пол и сам шлюз
        Puff(net.minecraft.client.multiplayer.ClientLevel w, double x, double y, double z, double vx, double vy, double vz, float s, int max, float a) { super(w, x, y, z); xd = vx; yd = vy; zd = vz; this.s = s; this.a = a; lifetime = max; rot = (float) (Math.random() * 6.28); hasPhysics = false; setSize(3, 3); room(); }
        private double free(int ax, int k) { double p = ax == 0 ? x : ax == 1 ? y : z, e = Math.floor(p) + (k > 0 ? 1 : 0); var m = new BlockPos.MutableBlockPos(Mth.floor(x), Mth.floor(y), Mth.floor(z)); for (int i = 0; i < 3; i++) { m.move(ax == 0 ? k : 0, ax == 1 ? k : 0, ax == 2 ? k : 0); var b = level.getBlockState(m); if (b.getBlock() instanceof ru.tvink.stalloot.gate.GateBlock || b.isCollisionShapeFullBlock(level, m)) break; e += k; } return e - k * .015; }
        private void room() { for (int i = 0; i < 6; i++) box[i] = free(i / 2, i % 2 == 0 ? -1 : 1); }
        @Override public void tick() { xo = x; yo = y; zo = z; if (++age >= lifetime) { remove(); return; } setPos(Mth.clamp(x + xd, box[0], box[1]), Mth.clamp(y + yd, box[2], box[3]), Mth.clamp(z + zd, box[4], box[5])); xd *= .9; zd *= .9; yd = yd * .9 + .0016; if (age % 4 == 0) room(); }
        @Override public net.minecraft.client.particle.ParticleRenderType getRenderType() { return SHEET; }
        @Override public void render(VertexConsumer b, net.minecraft.client.Camera cam, float pt) {
            Vec3 c = cam.getPosition(); double px = Mth.lerp(pt, xo, x), py = Mth.lerp(pt, yo, y), pz = Mth.lerp(pt, zo, z); float k = (age + pt) / lifetime, q = s * (1 + 5.5f * (float) Math.sqrt(k)), al = a * Math.min(1, k * 8) * (1 - k) * (1 - k) * (float) Mth.clamp(Math.sqrt(c.distanceToSqr(px, py, pz)) * .8 - .25, 0, 1); if (al < .01f) return;
            int li = getLightColor(pt); Vector3f v = new Vector3f(); float ro = rot + k * .6f, cs = Mth.cos(ro), sn = Mth.sin(ro);
            for (int i = 3; i >= 0; i--) { float u = i == 0 || i == 3 ? 0 : 1, w = i < 2 ? 1 : 0, X = (u * 2 - 1) * q, Y = (1 - w * 2) * q; v.set(X * cs - Y * sn, X * sn + Y * cs, 0).rotate(cam.rotation()); b.vertex(Mth.clamp(px + v.x, box[0], box[1]) - c.x, Mth.clamp(py + v.y, box[2], box[3]) - c.y, Mth.clamp(pz + v.z, box[4], box[5]) - c.z).uv(u, w).color(.93f, .94f, .95f, al).uv2(li).endVertex(); }
        }
    }
    @SubscribeEvent public static void angles(ViewportEvent.ComputeCameraAngles e) { if (shake < .002 && jolt < .005) return; double t = (System.nanoTime() / 1e9) % 1000; e.setPitch((float) (e.getPitch() + Math.sin(t * 61) * shake + Math.sin(t * 38) * jolt)); e.setYaw((float) (e.getYaw() + Math.cos(t * 53) * shake * .7 + Math.cos(t * 29) * jolt * .5)); e.setRoll((float) (e.getRoll() + Math.sin(t * 47) * (shake * .5 + jolt * .6))); shake *= .94f; jolt *= .93f; }

    /** пульт: кнопка, лампы */
    public static final class Panel implements BlockEntityRenderer<PanelBE> {
        public Panel(BlockEntityRendererProvider.Context c) { }
        @Override public void render(PanelBE e, float pt, PoseStack ps, MultiBufferSource bs, int light, int ov) {
            GateBE g = e.gate(); double now = e.getLevel().getGameTime() + pt; float k = (float) (now - e.pressed), push = k < 0 || k > 10 ? 0 : k < 2 ? k / 2 : k < 5 ? 1 : 1 - (k - 5) / 5; boolean blink = g != null && g.moving() && (now % 10) < 5; boolean red = g != null && (g.moving() ? blink : !g.open()), green = g != null && (g.moving() ? blink : g.open()); ps.pushPose(); ps.translate(.5, .55, .5); ps.mulPose(Axis.YP.rotationDegrees(-e.getBlockState().getValue(HorizontalDirectionalBlock.FACING).toYRot())); ps.translate(0, 0, -.5); VertexConsumer vc = bs.getBuffer(GateTex.type("panel")); Matrix4f P = ps.last().pose(); Matrix3f N = ps.last().normal();
            for (var x : mesh("panel").entrySet()) { Part p = x.getValue(); float dz = x.getKey().equals("button") ? -.022f * push : 0, c = x.getKey().equals("lamp0") ? red ? 1 : .3f : x.getKey().equals("lamp1") ? green ? 1 : .3f : 1; int l = c == 1 && x.getKey().startsWith("lamp") ? 15728880 : light; float[] v = p.v; Vector3f a = new Vector3f(), n = new Vector3f(); for (int i = 0; i < p.q * 4; i++) { int o = i * 8; P.transformPosition(v[o], v[o + 1], v[o + 2] + dz, a); N.transform(v[o + 5], v[o + 6], v[o + 7], n); vc.vertex(a.x, a.y, a.z, c, c, c, 1, v[o + 3], v[o + 4], ov, l, n.x, n.y, n.z); } } ps.popPose();
        }
    }
}
