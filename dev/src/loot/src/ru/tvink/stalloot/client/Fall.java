package ru.tvink.stalloot.client;

import com.mojang.blaze3d.vertex.*;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.*;
import net.minecraft.core.BlockPos;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.*;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import org.joml.*;
import java.lang.Math;

/** Открытый навесной замок падает на пол, подпрыгивает и лежит несколько секунд */
final class Fall {
    static final class F { Vec3 p, v; Quaternionf a, b; double born, floor; long last; float turn; int hits; }
    static final List<F> ALL = new ArrayList<>();
    /** M — замок в мире (лицом по +z) в миг, когда соскочил */
    static void drop(Matrix4f M, Vector3f n) {
        var mc = Minecraft.getInstance(); F f = new F(); Vector3f o = M.getTranslation(new Vector3f()); f.p = new Vec3(o.x, o.y, o.z).add(n.x * .03, 0, n.z * .03); f.a = M.getNormalizedRotation(new Quaternionf()); f.b = new Quaternionf(f.a).rotateX((float) -Math.PI / 2).rotateZ(.5f); f.v = new Vec3(n.x * .55 + n.z * .12, .25, n.z * .55 - n.x * .12); f.born = Reach.now(mc.getFrameTime()); f.last = System.nanoTime(); Vec3 q = f.p.add(n.x * .3, 0, n.z * .3);
        var h = mc.level.clip(new ClipContext(q, q.add(0, -4, 0), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, mc.player)); f.floor = h.getType() == HitResult.Type.MISS ? q.y - 4 : h.getLocation().y; ALL.add(f);
    }
    static void draw(RenderLevelStageEvent e) {
        if (ALL.isEmpty()) return; var mc = Minecraft.getInstance(); if (mc.level == null) { ALL.clear(); return; } double now = Reach.now(e.getPartialTick()); Vec3 c = e.getCamera().getPosition(); PoseStack ps = e.getPoseStack(); var bs = mc.renderBuffers().bufferSource(); long t = System.nanoTime(); ALL.removeIf(f -> now - f.born > 160 || now < f.born - 5);
        for (F f : ALL) {
            double dt = mc.isPaused() ? 0 : Math.min(.05, (t - f.last) / 1e9); f.last = t; if (f.hits < 3) { f.v = f.v.add(0, -9.8 * dt, 0); f.p = f.p.add(f.v.scale(dt)); f.turn = Math.min(1, f.turn + (float) dt * 2.6f); if (f.p.y < f.floor + .012 && f.v.y < 0) { f.p = new Vec3(f.p.x, f.floor + .012, f.p.z); f.v = new Vec3(f.v.x * .45, f.hits < 2 ? -f.v.y * .26 : 0, f.v.z * .45); if (f.hits++ == 0) mc.level.playLocalSound(f.p.x, f.p.y, f.p.z, ru.tvink.stalloot.gate.Gates.snd("lock_drop"), SoundSource.BLOCKS, .9f, .95f + mc.level.random.nextFloat() * .1f, false); f.turn = 1; } }
            float sink = (float) Math.max(0, (now - f.born - 140) / 20) * .09f; int light = LevelRenderer.getLightColor(mc.level, BlockPos.containing(f.p.x, f.p.y + .2, f.p.z)); ps.pushPose(); ps.translate(f.p.x - c.x, f.p.y - c.y - sink, f.p.z - c.z); ps.mulPose(new Quaternionf(f.a).slerp(f.b, f.turn)); ps.scale(1.5f, 1.5f, 1.5f); LockClient.lock(mc, ps, bs.getBuffer(Sheets.cutoutBlockSheet()), light, 1, 1); ps.popPose();
        }
        bs.endBatch(Sheets.cutoutBlockSheet());
    }
}
