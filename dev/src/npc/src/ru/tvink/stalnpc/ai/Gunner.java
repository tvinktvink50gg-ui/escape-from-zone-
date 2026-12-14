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

    private static final java.util.Map<NpcEntity, Boolean> READY = new java.util.WeakHashMap<>();

    /**
     * Достать оружие заранее (в патруле, при шорохе): TACZ не даёт стрелять, пока ствол не «достан», а доставание длится
     * до секунды — раньше это съедало первую секунду боя. Один раз на сущность (повторный draw сбросил бы готовность).
     */
    public static void ready(NpcEntity n) {
        if (READY.containsKey(n) || n.level().isClientSide || !TaczBridge.isGun(n.getMainHandItem())) return;
        READY.put(n, Boolean.TRUE);
        TaczBridge.draw(n);
    }

    void updateWeapon() { weapon = WeaponProfile.of(npc.getMainHandItem()); }

    /** обычный огонь по видимой цели */
    public void fireAtTarget() {
        if (npc.level().getGameTime() < bb.stunUntil) return;
        LivingEntity t = bb.target;
        if (t == null || !bb.sees || bb.dist > Math.min(AiConfig.range, weapon.maxRange) + 4) { shots = 0; return; }
        boolean assault = npc.level().getGameTime() < bb.assaultUntil;
        if (bb.panic) return;                                                      // в панике не до стрельбы
        if (!assault && bb.seeTicks < AiConfig.reaction * bb.persona.reaction * 20 && bb.dist > 5) return;   // время на реакцию; вплотную и при штурме — сразу
        // упреждение: где цель будет, когда долетит пуля
        double flight = bb.dist / weapon.bulletSpeed;
        double k = AiConfig.lead / 100.0 * flight;
        double lx = bb.targetVel.x * k, lz = bb.targetVel.z * k;
        // линия огня: пуля должна долететь — сначала в корпус, иначе в голову (из-за подоконника/забора), иначе не стрелять
        Vec3 eye = npc.getEyePosition();
        Vec3 aim = new Vec3(t.getX() + lx, t.getY(0.6), t.getZ() + lz);
        if (!clear(eye, new Vec3(t.getX(), t.getY(0.6), t.getZ()), 0)) {
            aim = new Vec3(t.getX() + lx, t.getEyeY() - 0.1, t.getZ() + lz);
            if (!clear(eye, new Vec3(t.getX(), t.getEyeY() - 0.1, t.getZ()), 0)) { shots = 0; return; }
        }
        shoot(aim, 1f);
    }

    /** огонь на подавление: по месту, где цель спряталась (без линии видимости, реже и шире) */
    public void fireSuppressive() {
        if (npc.level().getGameTime() < bb.stunUntil) return;
        if (bb.lastSeen == null || bb.dist > weapon.maxRange) return;
        if (npc.getRandom().nextInt(3) != 0 && pause == 0) return;                // экономит патроны: стреляет реже
        Vec3 aim = bb.lastSeen.add(0, 1.2, 0);
        // по укрытию цели — да, в свою же стену или в стену посреди пути — нет
        if (!clear(npc.getEyePosition(), aim, 2.0)) return;
        shoot(aim, 2.2f);
    }

    /** огонь вслепую из-за укрытия: ствол над укрытием, по месту, где видели врага, с большим разбросом */
    public void fireBlind() {
        if (npc.level().getGameTime() < bb.stunUntil || bb.panic || bb.lastSeen == null) return;
        Vec3 aim = bb.lastSeen.add(0, 1.1, 0);
        if (!clear(npc.getEyePosition(), aim, 1000)) return;                       // в своё же укрытие не палить
        shoot(aim, 3.5f);
    }

    /** луч от глаз до точки свободен от блоков; nearEnd > 0 — можно упереться в блок не дальше nearEnd от точки */
    private boolean clear(Vec3 from, Vec3 to, double nearEnd) {
        net.minecraft.world.phys.HitResult h = npc.level().clip(new net.minecraft.world.level.ClipContext(from, to,
                net.minecraft.world.level.ClipContext.Block.COLLIDER, net.minecraft.world.level.ClipContext.Fluid.NONE, npc));
        if (h.getType() == net.minecraft.world.phys.HitResult.Type.MISS) return true;
        if (nearEnd <= 0) return false;
        return h.getLocation().distanceToSqr(to) < nearEnd * nearEnd && h.getLocation().distanceToSqr(from) > 9;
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
        float spread = ((100f - AiConfig.accuracy) / 100f * 4.0f + 0.3f) * weapon.spread * spreadMul * bb.persona.spread;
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
            if (weapon == WeaponProfile.SNIPER) bb.postShots++;
            boolean close = bb.dist < 8;                   // вплотную — длинные очереди почти без пауз
            if (burstLen == 0) burstLen = Math.max(close ? 3 : 1, Math.round(weapon.burst * AiConfig.burst / 5f * (0.6f + r.nextFloat() * 0.8f) * (close ? 2f : 1f)));
            if (shots >= burstLen) {                       // очередь кончилась — пауза: перевести дух, поправить прицел
                shots = 0; recoil = 0; burstLen = 0;
                pause = (int) (weapon.burstPause * AiConfig.burstPause / 0.8f * 20 * (0.6f + r.nextFloat() * 0.8f) * (bb.dist > 30 ? 1.4f : bb.dist < 8 ? 0.3f : 1f));
            }
        } else if (res == TaczBridge.NOT_DRAW) { TaczBridge.draw(npc); READY.put(npc, Boolean.TRUE); }
        else if (res == TaczBridge.NEED_BOLT) TaczBridge.bolt(npc);
        else if (res == TaczBridge.NO_AMMO) {
            NpcAccess.setReload(npc, npc.level().getGameTime() < bb.assaultUntil ? 35 : 50); shots = 0; recoil = 0; burstLen = 0; // в штурме меняют магазин быстрее
            bb.reloading = true;                            // Brain на следующем «размышлении» уведёт в укрытие
        }
    }
}
