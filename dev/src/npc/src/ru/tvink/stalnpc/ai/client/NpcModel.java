package ru.tvink.stalnpc.ai.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.world.entity.HumanoidArm;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import ru.tvink.stalnpc.NpcEntity;

/** Модель игрока, которую ставит NpcPose (после ванили и миксинов TACZ). Оружие держится за рукоятку там, где её рассчитала поза. */
public final class NpcModel extends PlayerModel<NpcEntity> {
    NpcPose pose;

    public NpcModel(ModelPart root, boolean slim) { super(root, slim); }

    @Override
    public void setupAnim(NpcEntity e, float swing, float amount, float age, float headYaw, float headPitch) {
        crouching = false;
        super.setupAnim(e, swing, amount, age, headYaw, headPitch);
        pose = NpcAnim.of(e).pose;
        put(head, 0); put(body, 1); put(rightArm, 2); put(leftArm, 3); put(rightLeg, 4); put(leftLeg, 5);
        hat.copyFrom(head); jacket.copyFrom(body); rightSleeve.copyFrom(rightArm); leftSleeve.copyFrom(leftArm); rightPants.copyFrom(rightLeg); leftPants.copyFrom(leftLeg);
    }

    private void put(ModelPart m, int b) {
        float[] o = pose.bone[b];
        m.x = o[0]; m.y = o[1]; m.z = o[2]; m.xRot = o[3]; m.yRot = o[4]; m.zRot = o[5];
    }

    private static final Quaternionf Z180 = Axis.ZP.rotationDegrees(180), UNHAND = Axis.YP.rotationDegrees(-180).mul(Axis.XP.rotationDegrees(90));

    @Override
    public void translateToHand(HumanoidArm arm, PoseStack ps) {
        if (pose == null) { super.translateToHand(arm, ps); return; }
        boolean right = arm == HumanoidArm.RIGHT;
        if (right && pose.gun) {
            // дальше ItemInHandLayer сделает Rx(-90)·Ry(180)·сдвиг(1/16, 1/8, -5/8) — заранее отменяем, чтобы рукоятка встала ровно в gunM
            Vector3f t = pose.gunM.getTranslation(new Vector3f());
            ps.translate(t.x / 16, t.y / 16, t.z / 16);
            ps.mulPose(pose.gunM.getUnnormalizedRotation(new Quaternionf()).normalize());
            ps.scale(pose.gs, pose.gs, pose.gs);
            ps.mulPose(Z180);
            ps.translate(-1 / 16f, -0.125f, 0.625f);
            ps.mulPose(UNHAND);
            return;
        }
        int b = right ? 2 : 3;                                                    // предмет — в кисти согнутой руки
        (right ? rightArm : leftArm).translateAndRotate(ps);
        ps.translate(0, pose.elbow / 16, 0);
        ps.mulPose(Axis.XP.rotation(-pose.bend[b]));
        ps.translate(0, -pose.elbow / 16, 0);
    }
}
