package ru.tvink.stalmut.client;

import com.mojang.blaze3d.vertex.*;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.entity.*;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import ru.tvink.stalmut.*;
import ru.tvink.stalmut.anim.*;

/** Мутант: поза считается раз в кадр, сетка гнётся на процессоре. Уровни: вблизи 5600 граней и шерсть, дальше 2000, вдали 700 */
public class MutRenderer extends EntityRenderer<Mutant> {
    final Kind k; final ResourceLocation tex; Pose pose; Rig rig; float[] pos = new float[0], nrm = new float[0]; final Pose.In in = new Pose.In();
    public MutRenderer(EntityRendererProvider.Context c, Kind k) { super(c); this.k = k; tex = new ResourceLocation(StalMut.MODID, "textures/entity/" + k.id + ".png"); shadowRadius = k.w * .55f; }
    @Override public ResourceLocation getTextureLocation(Mutant e) { return tex; }
    static float near(float a) { return a < 0 ? 0 : a > 1 ? 1 : a; }
    @Override public void render(Mutant e, float yaw, float pt, PoseStack ps, MultiBufferSource bs, int light) {
        Rig g = MutClient.rig(k); if (g == null) return; if (g != rig) { rig = g; pose = new Pose(g); } float vis = Mth.lerp(pt, e.vis0, e.vis), a = e.ghost() ? .8f : vis; if (a < .02f) return; double d = Math.sqrt(entityRenderDispatcher.distanceToSqr(e)) / (k == Kind.RAT ? .55 : k.h > 2.5 ? 1.5 : 1); boolean low = Boolean.getBoolean("zone.lowpc"); int lod = d < (low ? 7 : 14) ? 0 : d < (low ? 18 : 34) ? 1 : 2;
        float body = Mth.rotLerp(pt, e.yBodyRotO, e.yBodyRot), head = Mth.rotLerp(pt, e.yHeadRotO, e.yHeadRot); in.style = k.style; in.time = e.tickCount + pt; in.phase = Mth.lerp(pt, e.phase0, e.phase); in.speed = Mth.lerp(pt, e.spd0, e.spd); in.turn = Mth.lerp(pt, e.turn0, e.turn); in.yaw = -Mth.wrapDegrees(head - body) * Mth.DEG_TO_RAD; in.pitch = Mth.lerp(pt, e.xRotO, e.getXRot()) * Mth.DEG_TO_RAD; in.hurt = Mth.lerp(pt, e.hurtA0, e.hurtA); in.dead = Mth.lerp(pt, e.dead0, e.dead); in.air = k == Kind.RAT || e.act == Pose.LEAP ? 0 : Mth.lerp(pt, e.air0, e.air) * .35f; in.action = e.act; in.act = e.actT + pt - 1; in.mix = Mth.lerp(pt, e.mix0, e.mix); in.seed = e.seed; pose.set(in);
        ps.pushPose(); if (e.deathTime > Mutant.CORPSE - 40) ps.translate(0, -(e.deathTime + pt - Mutant.CORPSE + 40) * .02, 0); ps.mulPose(Axis.YP.rotationDegrees(-body)); boolean clear = a < .98f; int ov = OverlayTexture.pack(0, e.hurtTime > 6 && e.isAlive() ? 3 : 10); VertexConsumer vc = bs.getBuffer(clear ? RenderType.entityTranslucent(tex) : RenderType.entityCutoutNoCull(tex)); int A = (int) (a * 255); draw(rig.lod[lod], ps.last(), vc, light, ov, A, false); if (rig.fur != null && d < (low ? 5 : 11) && vis > .9f) draw(rig.fur, ps.last(), vc, light, ov, A, true); ps.popPose();
        if (vis > .5f) super.render(e, yaw, pt, ps, bs, light);
    }
    void draw(Rig.Lod l, PoseStack.Pose p, VertexConsumer vc, int light, int ov, int a, boolean fur) {
        int n = l.nv * 3; if (pos.length < n) { pos = new float[n]; nrm = new float[n]; } Pose.skin(l, pose.m, pos, nrm); Matrix4f M = p.pose(); Matrix3f N = p.normal(); float m00 = M.m00(), m10 = M.m10(), m20 = M.m20(), m30 = M.m30(), m01 = M.m01(), m11 = M.m11(), m21 = M.m21(), m31 = M.m31(), m02 = M.m02(), m12 = M.m12(), m22 = M.m22(), m32 = M.m32(); Vector3f q = new Vector3f();
        for (int i = 0; i < n; i += 3) { float x = pos[i], y = pos[i + 1], z = pos[i + 2]; pos[i] = m00 * x + m10 * y + m20 * z + m30; pos[i + 1] = m01 * x + m11 * y + m21 * z + m31; pos[i + 2] = m02 * x + m12 * y + m22 * z + m32; q.set(nrm[i], nrm[i + 1], nrm[i + 2]).mul(N); nrm[i] = q.x; nrm[i + 1] = q.y; nrm[i + 2] = q.z; }
        if (fur) { for (int v = 0; v < l.nv; v++) { int i = v * 3; vc.vertex(pos[i], pos[i + 1], pos[i + 2], (l.rgb[i] & 255) / 255f, (l.rgb[i + 1] & 255) / 255f, (l.rgb[i + 2] & 255) / 255f, a / 255f, l.uv[v * 2], l.uv[v * 2 + 1], ov, light, nrm[i], nrm[i + 1], nrm[i + 2]); } return; }
        for (int t = 0; t < l.nt; t++) for (int j = 0; j < 4; j++) { int c = t * 3 + (j == 3 ? 2 : j), i = l.tri[c] * 3; vc.vertex(pos[i], pos[i + 1], pos[i + 2], 1, 1, 1, a / 255f, l.uv[c * 2], l.uv[c * 2 + 1], ov, light, nrm[i], nrm[i + 1], nrm[i + 2]); }
    }
    @Override protected boolean shouldShowName(Mutant e) { return e.hasCustomName() && super.shouldShowName(e); }
}
