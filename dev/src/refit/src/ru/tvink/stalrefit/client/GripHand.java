package ru.tvink.stalrefit.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.tacz.guns.api.item.IGun;
import com.tacz.guns.api.item.attachment.AttachmentType;
import com.tacz.guns.client.model.BedrockGunModel;
import com.tacz.guns.client.model.bedrock.BedrockPart;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix4f;
import org.joml.Vector3f;

import java.util.ArrayDeque;
import java.util.Deque;

/** Кисть переезжает с цевья на рукоятку. В модели: lefthand_rest — где кисть лежит в покое, lefthand_grip — где кулак держит рукоятку (guns/modfit.py hands).
 *  Чем дальше кисть от места покоя (перезарядка, осмотр), тем слабее сдвиг — анимация доигрывается как есть. Плечо остаётся на месте: рука тянется. */
public final class GripHand {
    static Matrix4f chain(BedrockPart p) { Deque<BedrockPart> d = new ArrayDeque<>(); for (BedrockPart q = p; q != null; q = q.getParent()) d.push(q); PoseStack s = new PoseStack(); for (BedrockPart q : d) q.translateAndRotateAndScale(s); return new Matrix4f(s.last().pose()); }
    static Vector3f at(BedrockPart p) { Matrix4f m = chain(p); return new Vector3f(m.m30(), m.m31(), m.m32()); }
    /** вертикальную держат кулаком, на наклонной и на упоре ладонь остаётся под цевьём */
    static float share(String id) { return id.endsWith("grip_angle") ? .55f : id.endsWith("grip_stop") ? .3f : id.endsWith("bipod") ? 0 : id.startsWith("zone:grip") || id.startsWith("tacz:grip") ? 1 : 0; }

    public static void apply(PoseStack ps, BedrockGunModel g) {
        BedrockPart rest = g.getNode("lefthand_rest"), pos = g.getNode("lefthand_pos"); if (rest == null || pos == null) return;
        BedrockPart to = g.getNode("lefthand_always"); float k = 1;
        if (to == null) { to = g.getNode("lefthand_grip"); ItemStack gun = g.getCurrentGunItem(); IGun ig = gun == null ? null : IGun.getIGunOrNull(gun); if (to == null || ig == null) return; k = share(String.valueOf(ig.getAttachmentId(gun, AttachmentType.GRIP))); if (k == 0) return; }
        Matrix4f c = chain(pos), hand = new Matrix4f(c).rotateZ((float) Math.PI); Vector3f h = hand.transformPosition(new Vector3f(6 / 16f, 12 / 16f, 0)), s = hand.transformPosition(new Vector3f(6 / 16f, 0, 0)), r = at(rest);
        float d = h.distance(r) * 16, w = d < .8f ? 1 : d > 5 ? 0 : 1 - (d - .8f) / 4.2f; w = w * w * (3 - 2 * w) * k; if (w <= 0) return;
        Vector3f a = new Vector3f(h).sub(s); float L = a.length(); if (L < 1e-4f) return; a.div(L); Vector3f D = at(to).sub(r).mul(w / L);
        // точка x сдвигается на D·(доля пути от плеча к кисти)
        float q = a.dot(s); Matrix4f m = new Matrix4f(1 + D.x * a.x, D.y * a.x, D.z * a.x, 0, D.x * a.y, 1 + D.y * a.y, D.z * a.y, 0, D.x * a.z, D.y * a.z, 1 + D.z * a.z, 0, -D.x * q, -D.y * q, -D.z * q, 1);
        Matrix4f p = ps.last().pose(), base = new Matrix4f(p).mul(new Matrix4f(c).invert()); p.set(base.mul(m).mul(c));
    }
}
