package ru.tvink.stalnpc.ai;

import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcAccess;
import ru.tvink.stalnpc.NpcEntity;
import ru.tvink.stalnpc.TaczBridge;

/**
 * Стрельба: очереди, паузы, прицеливание со временем, упреждение, разброс.
 * Стреляет через TaczBridge (пушки TACZ в руках НПС), поэтому урон/звук/анимации — как у игрока.
 */
public final class Gunner {
    private final NpcEntity npc;
    private final Blackboard bb;
    public WeaponProfile weapon = WeaponProfile.RIFLE;
    private int shots, pause, recoil, burstLen;

    Gunner(NpcEntity npc, Blackboard bb) { this.npc = npc; this.bb = bb; }

    void updateWeapon() { weapon = WeaponProfile.of(npc.getMainHandItem()); }

    /** обычный огонь по видимой цели */
    public void fireAtTarget() {
        LivingEntity t = bb.target;
        if (t == null || !bb.sees || bb.dist > Math.min(AiConfig.range, weapon.maxRange) + 4) { shots = 0; return; }
        if (bb.seeTicks < AiConfig.reaction * 20 && bb.dist > 5) return;          // время на реакцию; вплотную — сразу
        // упреждение: где цель будет, когда долетит пуля
        double flight = bb.dist / weapon.bulletSpeed;
        double k = AiConfig.lead / 100.0 * flight;
        Vec3 aim = new Vec3(t.getX() + bb.targetVel.x * k, t.getY(0.6), t.getZ() + bb.targetVel.z * k);
        shoot(aim, 1f);
    }

    /** огонь на подавление: по месту, где цель спряталась (без линии видимости, реже и шире) */
    public void fireSuppressive() {
        if (bb.lastSeen == null || bb.dist > weapon.maxRange) return;
        if (npc.getRandom().nextInt(3) != 0 && pause == 0) return;                // экономит патроны: стреляет реже
        Vec3 aim = bb.lastSeen.add(0, 1.2, 0);
        shoot(aim, 2.2f);
    }

    private void shoot(Vec3 aim, float spreadMul) {
        if (NpcAccess.reloadLeft(npc) > 0) return;
        if (bb.target != null && bb.ceasefireFor != null && bb.ceasefireFor.equals(bb.target.getUUID())
                && npc.level().getGameTime() < bb.ceasefireUntil) return;          // игрок сдался — не стреляем
        if (pause > 0) { pause--; recoil = Math.max(0, recoil - 2); return; }

        double dx = aim.x - npc.getX(), dz = aim.z - npc.getZ(), dy = aim.y - npc.getEyeY();
        float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);

        // разброс в градусах: меткость × оружие × дистанция × движение × поза × подавление × отдача × прицеливание
        float spread = ((100f - AiConfig.accuracy) / 100f * 4.0f + 0.3f) * weapon.spread * spreadMul;
        spread *= 1f + (float) bb.dist / 40f;
        if (npc.getDeltaMovement().horizontalDistanceSqr() > 0.003) spread *= 1.7f;
        if (bb.targetVel.horizontalDistanceSqr() > 0.01) spread *= 1.25f;
        if (npc.isCrouching()) spread *= 0.7f;
        spread *= 1f + bb.suppression * 1.5f;
        spread *= 1f + recoil * 0.12f;
        spread *= Math.max(0.6f, 1.4f - Math.min(bb.seeTicks, 60) / 60f * 0.8f);
        RandomSource r = npc.getRandom();
        yaw += (float) r.nextGaussian() * spread;
        pitch += (float) r.nextGaussian() * spread * 0.8f - recoil * 0.15f;

        npc.setYRot(yaw); npc.yBodyRot = yaw; npc.yHeadRot = yaw;
        int res = TaczBridge.shoot(npc, pitch, yaw);
        if (res == TaczBridge.OK) {
            shots++; recoil++;
            if (burstLen == 0) burstLen = Math.max(1, Math.round(weapon.burst * AiConfig.burst / 5f * (0.6f + r.nextFloat() * 0.8f)));
            if (shots >= burstLen) {                       // очередь кончилась — пауза: перевести дух, поправить прицел
                shots = 0; recoil = 0; burstLen = 0;
                pause = (int) (weapon.burstPause * AiConfig.burstPause / 0.8f * 20 * (0.6f + r.nextFloat() * 0.8f) * (bb.dist > 30 ? 1.4f : 1f));
            }
        } else if (res == TaczBridge.NOT_DRAW) TaczBridge.draw(npc);
        else if (res == TaczBridge.NEED_BOLT) TaczBridge.bolt(npc);
        else if (res == TaczBridge.NO_AMMO) {
            NpcAccess.setReload(npc, 50); shots = 0; recoil = 0; burstLen = 0;
            bb.reloading = true;                            // Brain на следующем «размышлении» уведёт в укрытие
        }
    }
}
