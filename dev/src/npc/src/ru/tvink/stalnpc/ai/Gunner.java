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

    // ---- магазин (для тактической перезарядки) ----
    private int magMax;
    /** доля патронов в магазине 0..1 (−1 — неизвестно) */
    public float magFrac() {
        var tag = npc.getMainHandItem().getTag();
        if (tag == null || !tag.contains("GunCurrentAmmoCount")) return -1;
        int n = tag.getInt("GunCurrentAmmoCount") + (tag.getBoolean("HasBulletInBarrel") ? 1 : 0);
        magMax = Math.max(magMax, n);
        return magMax <= 0 ? -1 : n / (float) magMax;
    }

    // ---- линия огня: свой на пути — не стрелять ----
    public long blockedAt = -1000;        // когда последний раз мешал свой (Engage/CoverFight шагают вбок)
    public Vec3 blocker;                  // где стоял мешающий свой
    public long wallAt = -1000;           // когда последний раз видел цель, но стене/углу было не выстрелить (Breach/Engage — сместиться)
    private long ffCheckAt = -10; private boolean ffBlocked;
    /** между глазами и точкой прицела стоит свой (НПС-друг или игрок-друг) */
    boolean friendInLine(Vec3 eye, Vec3 aim) {
        if (AiConfig.friendlyFire) return false;
        long now = npc.level().getGameTime();
        if (now == ffCheckAt) return ffBlocked;
        ffCheckAt = now; ffBlocked = false;
        Vec3 d = aim.subtract(eye); double len = d.length();
        if (len < 1e-3) return false;
        Vec3 u = d.scale(1 / len);
        for (LivingEntity e : npc.level().getEntitiesOfClass(LivingEntity.class, new net.minecraft.world.phys.AABB(eye, aim).inflate(1.2),
                e -> e != npc && e != bb.target && e.isAlive() && (npc.isFriend(e) || (e instanceof NpcEntity o && !NpcAccess.squad(npc).isEmpty() && NpcAccess.squad(npc).equalsIgnoreCase(NpcAccess.squad(o)))))) {
            Vec3 c = e.position().add(0, e.getBbHeight() * 0.55, 0);
            double t = c.subtract(eye).dot(u);
            if (t < 0.3 || t > len - 0.3) continue;
            double r = e.getBbWidth() * 0.5 + 0.6 + t * 0.045;                     // запас на разброс: дальше — шире
            if (c.distanceToSqr(eye.add(u.scale(t))) < r * r) { ffBlocked = true; blockedAt = now; blocker = e.position(); TestBench.blocked(npc); break; }
        }
        return ffBlocked;
    }

    // ---- «жетоны атаки»: по одному игроку прицельно бьют не больше AiConfig.attackSlots НПС, остальные — шире, на подавление ----
    private static final java.util.Map<java.util.UUID, java.util.Map<Integer, double[]>> AIMERS = new java.util.HashMap<>();
    /** true — у этого НПС «жетон»: он из ближних к цели среди тех, кто стрелял в неё за последние 1,5 с */
    boolean hasSlot(LivingEntity t) {
        if (!(t instanceof net.minecraft.world.entity.player.Player)) return true;          // НПС против НПС — без ограничений
        long now = npc.level().getGameTime();
        var m = AIMERS.computeIfAbsent(t.getUUID(), k -> new java.util.HashMap<>());
        m.values().removeIf(v -> now - v[0] > 30);
        m.put(npc.getId(), new double[] { now, bb.dist });
        int closer = 0;
        for (var en : m.entrySet()) if (en.getKey() != npc.getId() && (en.getValue()[1] < bb.dist || (en.getValue()[1] == bb.dist && en.getKey() < npc.getId()))) closer++;
        return closer < AiConfig.attackSlots;
    }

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
            if (!clear(eye, new Vec3(t.getX(), t.getEyeY() - 0.1, t.getZ()), 0)) { shots = 0; wallAt = npc.level().getGameTime(); return; }
        }
        if (friendInLine(eye, aim)) { shots = 0; return; }                           // свой на линии — не палить ему в спину
        shoot(aim, hasSlot(t) ? 1f : 1.9f);
    }

    /** огонь на подавление: по месту, где цель спряталась (без линии видимости, реже и шире) */
    public void fireSuppressive() {
        if (npc.level().getGameTime() < bb.stunUntil) return;
        if (bb.lastSeen == null || bb.dist > weapon.maxRange) return;
        if (npc.getRandom().nextInt(3) != 0 && pause == 0) return;                // экономит патроны: стреляет реже
        Vec3 aim = bb.lastSeen.add(0, 1.2, 0);
        // по укрытию цели — да, в свою же стену или в стену посреди пути — нет
        if (!clear(npc.getEyePosition(), aim, 2.0) || friendInLine(npc.getEyePosition(), aim)) return;
        shoot(aim, 2.2f);
    }

    /** огонь вслепую из-за укрытия: ствол над укрытием, по месту, где видели врага, с большим разбросом */
    public void fireBlind() {
        if (npc.level().getGameTime() < bb.stunUntil || bb.panic || bb.lastSeen == null) return;
        Vec3 aim = bb.lastSeen.add(0, 1.1, 0);
        if (!clear(npc.getEyePosition(), aim, 1000) || friendInLine(npc.getEyePosition(), aim)) return; // в своё же укрытие и в своих не палить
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
        boolean scoped = weapon == WeaponProfile.SNIPER;           // оптика: дистанция почти не мешает, зато стреляет редко
        spread *= 1f + (float) bb.dist / (scoped ? 120f : 40f);
        if (npc.getDeltaMovement().horizontalDistanceSqr() > 0.003) spread *= 1.7f;
        if (bb.targetVel.horizontalDistanceSqr() > 0.01) spread *= 1.25f;
        if (npc.isCrouching()) spread *= 0.7f;
        spread *= 1f + bb.suppression * 1.5f;
        boolean vsPlayer = bb.target instanceof net.minecraft.world.entity.player.Player;
        if (vsPlayer) {
            // по игроку — «честнее» (Halo/BioShock): первые очереди после обнаружения заметно шире, сужаются за ~4 с,
            // отдача в очереди растёт быстрее, бегущего труднее достать; нижний предел разброса, чтобы не было «лазера»
            spread *= 1f + recoil * 0.2f;
            spread *= Math.max(0.75f, 2.2f - Math.min(bb.seeTicks, 80) / 80f * 1.45f);
            if (bb.target.isSprinting()) spread *= 1.5f;
            spread = Math.max(spread, scoped ? 0.6f + (float) bb.dist * 0.008f : 1.4f + (float) bb.dist * 0.02f);
        } else {
            spread *= 1f + recoil * 0.12f;
            spread *= Math.max(0.6f, 1.4f - Math.min(bb.seeTicks, 60) / 60f * 0.8f);
        }
        RandomSource r = npc.getRandom();
        yaw += (float) r.nextGaussian() * spread;
        pitch += (float) r.nextGaussian() * spread * 0.8f - recoil * 0.15f;

        npc.setYRot(yaw); npc.yBodyRot = yaw; npc.yHeadRot = yaw;
        int res = TaczBridge.shoot(npc, pitch, yaw);
        if (res == TaczBridge.OK) {
            shots++; recoil++;
            TestBench.shot(npc);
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
            TestBench.reload(npc);
        }
    }
}
