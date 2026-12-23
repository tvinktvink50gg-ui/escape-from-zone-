package ru.tvink.stalraid.client;

import com.mojang.blaze3d.vertex.*;
import com.mojang.math.Axis;
import java.io.*;
import net.minecraft.client.*;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.sounds.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.*;
import net.minecraft.world.phys.Vec3;
import org.joml.*;
import org.joml.Math;
import ru.tvink.stalraid.*;

/** Вертолёт с грузом: летит только на экране, сервер сообщает куда и когда. Прилёт → зависание → сброс → уход */
final class Heli {
    static final ResourceLocation TEX = r("textures/entity/heli.png"), ROTOR = r("textures/entity/rotor.png"), TAIL = r("textures/entity/rotor_tail.png"); static ResourceLocation r(String s) { return new ResourceLocation(StalRaid.ID, s); }
    static final double SPEED = 1.15; static float[] v; static short[] idx; static boolean on; static Vec3 at, dir; static int t, in, wait; static float yaw; static Loop snd;

    static void start(CompoundTag c) { BlockPos p = BlockPos.of(c.getLong("p")); yaw = c.getFloat("dir"); dir = new Vec3(-Math.sin(Math.toRadians(yaw)), 0, Math.cos(Math.toRadians(yaw))); at = new Vec3(p.getX() + .5, p.getY() + 40, p.getZ() + .5); in = c.getInt("in"); wait = c.getInt("wait"); t = 0; on = true; load(); Minecraft.getInstance().getSoundManager().play(snd = new Loop()); }
    static void stop() { on = false; }
    static void tick() { if (on && ++t > in + wait + 420) on = false; }
    /** расстояние до точки сброса вдоль курса: подлетает, тормозит, висит, уходит */
    static double along(double q) { double brake = 70, x = q - in; if (x < -brake) return (x + brake) * SPEED - brake * SPEED / 2; if (x < 0) return -SPEED * x * x / (2 * brake); if (x < wait) return 0; x -= wait; return x < brake ? SPEED * x * x / (2 * brake) : SPEED * brake / 2 + (x - brake) * SPEED; }
    static Vec3 pos(double q) { double s = along(q), far = Math.max(0, Math.abs(s) - 40) * .12; return at.add(dir.scale(s)).add(Math.sin(q * .031) * .5, far + Math.sin(q * .047) * .35, Math.cos(q * .027) * .5); }

    static void load() {
        if (v != null) return; try (DataInputStream d = new DataInputStream(new BufferedInputStream(Minecraft.getInstance().getResourceManager().open(r("heli.bin"))))) { int n = d.readInt(), f = d.readInt(); float[] a = new float[n * 8]; for (int i = 0; i < a.length; i++) a[i] = d.readFloat(); short[] b = new short[f * 3]; for (int i = 0; i < b.length; i++) b[i] = d.readShort(); idx = b; v = a; } catch (IOException e) { StalRaid.LOG.error("[рейды] heli.bin", e); on = false; }
    }
    static void render(PoseStack ps, Camera cam, float pt) {
        if (!on || v == null) return; Minecraft mc = Minecraft.getInstance(); if (mc.level == null) return; double q = t + pt; Vec3 p = pos(q), c = cam.getPosition(); double acc = (along(q + 1.5) - 2 * along(q) + along(q - 1.5)) / 2.25; MultiBufferSource.BufferSource bs = mc.renderBuffers().bufferSource(); int light = LightTexture.pack(0, 15);
        double dx = p.x - c.x, dy = p.y - c.y, dz = p.z - c.z, d = Math.sqrt(dx * dx + dy * dy + dz * dz), far = mc.options.getEffectiveRenderDistance() * 16 * .86; float k = 1; if (d > far) { k = (float) (far / d); dx *= k; dy *= k; dz *= k; }                          // дальше прорисовки: рисуем ближе и меньше, чтобы не съел туман
        ps.pushPose(); ps.translate(dx, dy, dz); ps.scale(k, k, k); ps.mulPose(Axis.YP.rotationDegrees(-yaw)); ps.mulPose(Axis.XP.rotationDegrees((float) Mth.clamp(acc * 620 + (Math.abs(along(q + 1) - along(q)) > .9 ? 5 : 0), -12, 12))); ps.mulPose(Axis.ZP.rotationDegrees((float) Math.sin(q * .04) * 1.6f)); ps.translate(0, -2, 0);
        Matrix4f m = ps.last().pose(); Matrix3f nm = ps.last().normal(); VertexConsumer b = bs.getBuffer(RenderType.entityCutoutNoCull(TEX)); for (int i = 0; i < idx.length; i += 3) { put(b, m, nm, idx[i], light); put(b, m, nm, idx[i + 1], light); put(b, m, nm, idx[i + 2], light); put(b, m, nm, idx[i + 2], light); } bs.endBatch(RenderType.entityCutoutNoCull(TEX));
        ps.pushPose(); ps.translate(0, 6.0, 2.4); ps.mulPose(Axis.XP.rotationDegrees(3)); ps.mulPose(Axis.YP.rotationDegrees((float) (-q * 58.7 % 360))); disc(ps, bs, ROTOR, 10.5f, light); ps.popPose(); ps.pushPose(); ps.translate(.75, 4.84, -8.05); ps.mulPose(Axis.ZP.rotationDegrees(90)); ps.mulPose(Axis.YP.rotationDegrees((float) (q * 131 % 360))); disc(ps, bs, TAIL, 1.95f, light); ps.popPose(); ps.popPose();
    }
    static void put(VertexConsumer b, Matrix4f m, Matrix3f n, int i, int l) { int o = (i & 0xFFFF) * 8; b.vertex(m, v[o], v[o + 1], v[o + 2]).color(255, 255, 255, 255).uv(v[o + 3], v[o + 4]).overlayCoords(OverlayTexture.NO_OVERLAY).uv2(l).normal(n, v[o + 5], v[o + 6], v[o + 7]).endVertex(); }
    static void disc(PoseStack ps, MultiBufferSource.BufferSource bs, ResourceLocation tex, float r, int l) { RenderType t = RenderType.entityTranslucent(tex); VertexConsumer b = bs.getBuffer(t); Matrix4f m = ps.last().pose(); Matrix3f n = ps.last().normal(); for (int i = 0; i < 4; i++) { float x = i == 0 || i == 3 ? -r : r, z = i < 2 ? -r : r; b.vertex(m, x, 0, z).color(255, 255, 255, 255).uv(x < 0 ? 0 : 1, z < 0 ? 0 : 1).overlayCoords(OverlayTexture.NO_OVERLAY).uv2(l).normal(n, 0, 1, 0).endVertex(); } bs.endBatch(t); }

    static final class Loop extends AbstractTickableSoundInstance {
        Loop() { super(Sfx.HELI.get(), SoundSource.AMBIENT, SoundInstance.createUnseededRandom()); looping = true; delay = 0; volume = .01f; attenuation = Attenuation.NONE; tick(); }
        @Override public boolean canStartSilent() { return true; }
        @Override public void tick() { if (!on || Minecraft.getInstance().player == null) { stop(); return; } Vec3 p = pos(t), e = Minecraft.getInstance().player.getEyePosition(); double d = p.distanceTo(e); Vec3 u = p.subtract(e).normalize().scale(4).add(e); x = u.x; y = u.y; z = u.z; volume = (float) Mth.clamp(1.15 - java.lang.Math.pow(d / 300, .55), 0, 1); double rel = (p.distanceTo(e) - pos(t - 1).distanceTo(e)); pitch = (float) Mth.clamp(1 - rel * .055, .88, 1.1); }
    }
}
