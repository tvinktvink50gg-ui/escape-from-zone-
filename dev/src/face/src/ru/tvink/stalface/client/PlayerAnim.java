package ru.tvink.stalface.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.player.Player;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.Map;
import java.util.WeakHashMap;

/** Движения игрока от третьего лица: та же математика, что у НПС (Skel = NpcPose), плюс прыжок, ползком и позы других модов. */
public final class PlayerAnim {
    private static final Map<LivingEntity, PlayerAnim> ALL = new WeakHashMap<>();
    private final Skel pose = new Skel(); private float last = Float.NaN, crawl, phase; private int hurt; private boolean active, legacy; private final float[] bend = new float[6];

    static void init() { TaczLink.fire(e -> { PlayerAnim a = ALL.get(e); if (a != null) a.pose.shot(); }); }
    private static PlayerAnim of(LivingEntity e) { return ALL.computeIfAbsent(e, k -> new PlayerAnim()); }
    static float[] bend(LivingEntity e) { PlayerAnim a = ALL.get(e); return a == null || !a.active ? null : a.bend; }

    /** после ванили и чужих модов: расставить кости */
    public static void setup(PlayerModel<?> m, LivingEntity e, float age, float headYaw, float headPitch) {
        PlayerAnim a = of(e); a.active = false; if (!(e instanceof Player) || !Faces.drawing(e) || !Faces.human(e)) return; a.active = true; a.run(m, e, age, headYaw, headPitch);
        m.hat.copyFrom(m.head); m.jacket.copyFrom(m.body); m.rightSleeve.copyFrom(m.rightArm); m.leftSleeve.copyFrom(m.leftArm); m.rightPants.copyFrom(m.rightLeg); m.leftPants.copyFrom(m.leftLeg);
    }
    private void run(PlayerModel<?> m, LivingEntity e, float age, float headYaw, float headPitch) {
        float dt = Float.isNaN(last) ? 5 : (age - last) / 20f; if (dt < 0) dt = 0; last = age; Skel p = pose; p.human(true); p.seed = e.getId();
        var it = e.getMainHandItem(); boolean gun = TaczLink.gun(it), prone = e.getPose() == Pose.SWIMMING || e.getPose() == Pose.FALL_FLYING || e.getPose() == Pose.SLEEPING || m.swimAmount > .01f;
        p.gun = gun; p.item = !gun && !it.isEmpty(); if (gun) { var k = TaczLink.kind(it); p.pistol = k.pistol(); p.longGun = k.heavy(); p.support = k.support(); }
        double dx = e.getX() - e.xo, dz = e.getZ() - e.zo; p.speed = e.isPassenger() ? 0 : (float) Math.min(.5, Math.sqrt(dx * dx + dz * dz)); float partial = age - e.tickCount, by = Mth.rotLerp(partial, e.yBodyRotO, e.yBodyRot);
        if (p.speed > .01f) p.moveYaw = Mth.wrapDegrees((float) Math.toDegrees(Math.atan2(-dx, dz)) - by) * Mth.DEG_TO_RAD;
        boolean sprint = e.isSprinting() && p.speed > .12f;
        p.state = e.isPassenger() ? Skel.SIT : !gun ? Skel.RELAX : TaczLink.reloads(e) ? Skel.RELOAD : TaczLink.aims(e) ? Skel.AIM : sprint ? Skel.RELAX : Skel.READY;
        p.crouch = e.isCrouching(); p.headYaw = Mth.clamp(Mth.wrapDegrees(headYaw), -80, 80) * Mth.DEG_TO_RAD; p.headPitch = Mth.clamp(headPitch, -80, 80) * Mth.DEG_TO_RAD; p.air = !e.onGround() && !e.isInWater() && !e.isPassenger() && !(e instanceof Player q && q.getAbilities().flying); p.vy = (float) (e.getY() - e.yo); p.attack = gun ? 0 : e.getAttackAnim(partial);
        if (e.hurtTime > hurt) p.hit(); hurt = e.hurtTime;
        // позы других модов (КПК, ключи, лук, щит) — руки как у них, остальное наше
        boolean own = !gun && (other(m.rightArmPose) || other(m.leftArmPose) || e.isUsingItem()); float[][] arms = own || prone ? new float[][]{rot(m.rightArm), rot(m.leftArm)} : null;
        p.update(dt);
        if (Faces.corpse(e) || e.deathTime > 0) { dead(m, e); return; }
        legacy = prone; if (prone) {
            crawl(m, e, dt, arms); float k = Mth.clamp(m.swimAmount, 0, 1); if (k >= .999f || e.isInWater() || e.getPose() == Pose.SLEEPING || e.getPose() == Pose.FALL_FLYING) return;
            for (int i = 0; i < 6; i++) { ModelPart a = part(m, i); float[] o = p.bone[i]; a.x = Mth.lerp(k, o[0], a.x); a.y = Mth.lerp(k, o[1], a.y); a.z = Mth.lerp(k, o[2], a.z); if (i > 0) { a.xRot = turn(k, o[3], a.xRot); a.yRot = turn(k, o[4], a.yRot); a.zRot = turn(k, o[5], a.zRot); } bend[i] = Mth.lerp(k, p.bend[i], bend[i]); }   // ложится и встаёт плавно
            return;
        }
        for (int i = 0; i < 6; i++) { put(part(m, i), p.bone[i]); bend[i] = p.bend[i]; }
        if (own) for (int i = 0; i < 2; i++) { ModelPart a = i == 0 ? m.rightArm : m.leftArm; a.xRot = arms[i][0]; a.yRot = arms[i][1]; a.zRot = arms[i][2]; bend[2 + i] = 0; }
    }
    private static float turn(float k, float a, float b) { float d = (b - a) % Mth.TWO_PI; if (d > Mth.PI) d -= Mth.TWO_PI; if (d < -Mth.PI) d += Mth.TWO_PI; return a + d * k; }
    private static boolean other(HumanoidModel.ArmPose a) { return a != HumanoidModel.ArmPose.EMPTY && a != HumanoidModel.ArmPose.ITEM; }
    private static float[] rot(ModelPart p) { return new float[]{p.xRot, p.yRot, p.zRot}; }
    private static ModelPart part(PlayerModel<?> m, int i) { return switch (i) { case 0 -> m.head; case 1 -> m.body; case 2 -> m.rightArm; case 3 -> m.leftArm; case 4 -> m.rightLeg; default -> m.leftLeg; }; }
    private static void put(ModelPart m, float[] o) { m.x = o[0]; m.y = o[1]; m.z = o[2]; m.xRot = o[3]; m.yRot = o[4]; m.zRot = o[5]; }

    /** когда умер (номер существа → время), чтобы падение проигралось один раз, а не при каждой загрузке места */
    private static final Map<Integer, Long> DIED = new java.util.HashMap<>(), LAID = new java.util.HashMap<>();
    static void died(LivingEntity e) { int k = Faces.seed(e); long n = System.currentTimeMillis(); Long o = DIED.get(k); if (o == null || n - o > 60000) DIED.put(k, n); }
    /** тело уже лежит — самого умирающего не рисуем */
    static boolean laid(LivingEntity e) { Long o = LAID.get(Faces.seed(e)); return o != null && System.currentTimeMillis() - o < 400; }
    private void dead(PlayerModel<?> m, LivingEntity e) {
        int k = Faces.seed(e); if (Faces.corpse(e)) LAID.put(k, System.currentTimeMillis()); Long o = DIED.get(k); if (o == null && Faces.corpse(e) && e.tickCount < 12) { died(e); o = DIED.get(k); }
        legacy = false; pose.human(true); pose.die(o == null ? 9 : (System.currentTimeMillis() - o) / 1000f, k); for (int i = 0; i < 6; i++) { put(part(m, i), pose.bone[i]); bend[i] = pose.bend[i]; }
    }

    /** лёжа: локти под грудью, ноги отталкиваются по очереди; плывёт и спит — позы ванили на наших костях */
    private void crawl(PlayerModel<?> m, LivingEntity e, float dt, float[][] arms) {
        boolean ground = !e.isInWater() && e.getPose() != Pose.SLEEPING && e.getPose() != Pose.FALL_FLYING; phase += pose.speed * 20 * Math.min(dt, .25f) * 5.2f; float s = Mth.sin(phase), c = Mth.cos(phase), w = Mth.clamp(pose.speed / .04f, 0, 1); java.util.Arrays.fill(bend, 0);
        float top = 24 - 25.8f + 0; m.head.x = 0; m.head.y = top; m.head.z = 0; m.body.x = m.body.z = 0; m.body.y = top; m.body.xRot = 0; m.body.yRot = ground ? .10f * s * w : 0; m.body.zRot = ground ? .07f * c * w : 0;
        for (int i = 0; i < 2; i++) {
            float sg = i == 0 ? -1 : 1, q = i == 0 ? s : -s; ModelPart a = i == 0 ? m.rightArm : m.leftArm, l = i == 0 ? m.rightLeg : m.leftLeg;
            a.x = sg * 4.2f; a.y = top + 1.7f; a.z = 0; l.x = sg * 1.95f; l.y = top + 11.2f; l.z = 0;
            if (!ground) continue;
            if (!pose.gun) { a.xRot = -2.35f - .45f * q * w; a.yRot = 0; a.zRot = sg * -.35f; bend[2 + i] = 1.15f + .35f * q * w; } else { a.xRot = arms[i][0]; a.yRot = arms[i][1]; a.zRot = arms[i][2]; }
            l.xRot = .06f; l.yRot = 0; l.zRot = sg * -(.10f + .30f * Math.max(0, q) * w); bend[4 + i] = .12f + .9f * Math.max(0, q) * w;
        }
    }

    private static final Quaternionf Z180 = Axis.ZP.rotationDegrees(180), UNHAND = Axis.YP.rotationDegrees(-180).mul(Axis.XP.rotationDegrees(90));
    /** предмет в руке: оружие — ровно туда, куда его поставила поза, прочее — в кисть согнутой руки; false — пусть ставит ваниль */
    public static boolean hand(PlayerModel<?> m, HumanoidArm arm, PoseStack ps) {
        LivingEntity e = Faces.current(); PlayerAnim a = e == null ? null : ALL.get(e); if (a == null || !a.active) return false; boolean right = arm == HumanoidArm.RIGHT; Skel p = a.pose;
        if (right && p.gun && !a.legacy) {
            Vector3f t = p.gunM.getTranslation(new Vector3f()); ps.translate(t.x / 16, t.y / 16, t.z / 16); ps.mulPose(p.gunM.getUnnormalizedRotation(new Quaternionf()).normalize()); ps.scale(p.gs, p.gs, p.gs); ps.mulPose(Z180); ps.translate(-1 / 16f, -.125f, .625f); ps.mulPose(UNHAND); return true;
        }
        int b = right ? 2 : 3; (right ? m.rightArm : m.leftArm).translateAndRotate(ps); ps.translate(0, p.elbow / 16, 0); ps.mulPose(Axis.XP.rotation(-a.bend[b])); ps.translate(right ? .02f : -.02f, (.7f - p.elbow) / 16, 0); return true;
    }
}
