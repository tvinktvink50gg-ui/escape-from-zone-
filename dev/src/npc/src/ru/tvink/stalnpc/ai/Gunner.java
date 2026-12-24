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
    public long blindAt = -1000;          // последний выстрел не глядя (только он рисуется с оружием над головой)
    public long lastShot = -1000;         // когда последний раз выстрелил (анимация, темп бега)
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
        Vec3 who = friendBetween(eye, aim);
        if (who != null) { ffBlocked = true; blockedAt = now; blocker = who; TestBench.blocked(npc); }
        return ffBlocked;
    }
    /** где стоит свой, мешающий стрелять из eye в aim (null — чисто); без кэша — примерить другую точку */
    Vec3 friendBetween(Vec3 eye, Vec3 aim) {
        Vec3 d = aim.subtract(eye); double len = d.length();
        if (len < 1e-3) return null;
        Vec3 u = d.scale(1 / len);
        for (LivingEntity e : npc.level().getEntitiesOfClass(LivingEntity.class, new net.minecraft.world.phys.AABB(eye, aim).inflate(1.2),
                e -> e != npc && e != bb.target && e.isAlive() && (npc.isFriend(e) || (e instanceof NpcEntity o && !NpcAccess.squad(npc).isEmpty() && NpcAccess.squad(npc).equalsIgnoreCase(NpcAccess.squad(o)))))) {
            Vec3 c = e.position().add(0, e.getBbHeight() * 0.55, 0);
            double t = c.subtract(eye).dot(u);
            if (t < 0.3 || t > len - 0.3) continue;
            double r = AiConfig.hard() ? e.getBbWidth() * 0.5 + 0.35 + t * 0.02 : e.getBbWidth() * 0.5 + 0.6 + t * 0.045;                     // запас на разброс: дальше — шире
            if (c.distanceToSqr(eye.add(u.scale(t))) < r * r) return e.position();
        }
        return null;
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

    // =================================================================================================
    // Прицел «как в Tarkov»: у ствола есть ошибка (yaw, pitch), которая сходится к нулю, пока враг на виду.
    //  • ствол уже смотрел в этот угол (держал его) — ошибка мала, высунулся там же — получил сразу;
    //  • смотрел в другую сторону — первые пули мимо, есть время уйти;
    //  • цель бежит вбок — прицел отстаёт (Rank.lag); попали в самого — прицел сбит (flinch); подавление мешает сводить.
    // Никаких поблажек сверх этого: стоять на открытом месте нельзя.
    // =================================================================================================
    private float errYaw, errPitch;
    private boolean onTarget;
    private double lagYaw;                 // отставание за бегущей целью, градусов
    private double partY = 0.68;           // куда целится в этой очереди, доля роста
    private long boltAt = -1;
    /** затвор и помпа — сразу после выстрела (раньше — только при следующей попытке выстрелить: снайпер терял до 2 с) */
    void cycle() { if (boltAt > 0 && npc.level().getGameTime() >= boltAt) { boltAt = -1; TaczBridge.bolt(npc); } }
    /** каждый тик боя (Brain.tick): свести прицел */
    void settle() {
        LivingEntity t = bb.target;
        if (t == null || !AiConfig.hard()) return;
        Rank rk = bb.rank;
        if (!bb.sees) { onTarget = false; lagYaw = 0; return; }
        double dx = t.getX() - npc.getX(), dz = t.getZ() - npc.getZ();
        float to = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f;
        if (!onTarget) {                                                          // враг только что показался
            onTarget = true;
            float off = Math.abs(Mth.wrapDegrees(to - npc.getYHeadRot()));       // насколько ствол смотрел не туда
            float k = Mth.clamp(off / 50f, 0.18f, 1f) * (bb.ambushReady ? 0.5f : 1f);
            var r = npc.getRandom();
            errYaw = rk.err * k * (0.6f + r.nextFloat() * 0.6f) * (r.nextBoolean() ? 1 : -1);
            errPitch = rk.err * k * 0.35f * (float) r.nextGaussian();
            pickPart();
        }
        boolean sn = weapon == WeaponProfile.SNIPER;                              // оптика и упор: сводит быстрее, под огнём сбивается слабее
        float tau = rk.settle * Rank.hard() * 20f * (sn ? 0.7f : 1f) * (1f + (float) bb.dist / (sn ? 160f : 70f)) * (1f + bb.suppression * (sn ? 0.6f : 1.2f)) * (Wounds.arm(npc) ? 1.5f : 1f);
        float d = (float) Math.exp(-1f / tau);
        errYaw *= d; errPitch *= d;
        Vec3 los = new Vec3(dx, 0, dz);
        double len = Math.max(1, los.length());
        double lateral = (bb.targetVel.x * -dz + bb.targetVel.z * dx) / len;     // скорость вбок, блоков/тик
        double want = -Math.toDegrees(Math.atan2(lateral * rk.lag * Rank.hard() * (sn ? 0.4f : 1f), len));
        lagYaw += (want - lagYaw) * 0.25;
    }
    /** попали — прицел сбит */
    void flinch(float dmg) {
        float k = (1f - bb.rank.steady) * Math.min(1f, 0.4f + dmg / 10f);
        var r = npc.getRandom();
        errYaw += (float) r.nextGaussian() * 5f * k; errPitch += (float) r.nextGaussian() * 2.5f * k;
    }
    private void pickPart() {
        float f = npc.getRandom().nextFloat();
        partY = bb.dist < 30 && f < bb.rank.head ? 0.90 : f > 1 - bb.rank.legs ? 0.28 : 0.66;
    }
    private float hardSpread(float mul) {
        float s = bb.rank.disp * Rank.hard() * (0.15f + 0.85f * (100f - AiConfig.accuracy) / 45f) * (weapon == WeaponProfile.SNIPER ? 0.2f : weapon.spread);
        if (npc.getDeltaMovement().horizontalDistanceSqr() > 0.003) s *= 1.9f;      // на бегу — неточно
        if (npc.isCrouching()) s *= 0.75f;
        if (Wounds.arm(npc)) s *= 1.6f;
        return s * (1f + bb.suppression * 0.9f) * (1f + Math.min(recoil, 10) * (weapon == WeaponProfile.SNIPER ? 0 : 0.09f)) * mul;
    }

    /** обычный огонь по видимой цели */
    public void fireAtTarget() {
        why = ""; whyAt = npc.level().getGameTime();
        if (npc.level().getGameTime() < bb.stunUntil) return;
        LivingEntity t = bb.target;
        if (t == null || !bb.sees || bb.dist > Math.min(AiConfig.range, weapon.maxRange) + 4) { shots = 0; why = "далеко"; return; }
        boolean assault = npc.level().getGameTime() < bb.assaultUntil;
        if (bb.panic) return;                                                      // в панике не до стрельбы
        boolean hard = AiConfig.hard();
        float react = hard ? bb.rank.react * Rank.hard() * (AiConfig.reaction / 0.25f) : AiConfig.reaction * bb.persona.reaction;
        if (!assault && bb.seeTicks < react * 20 && bb.dist > 5) { why = "реакция"; return; }             // время на реакцию; вплотную и при штурме — сразу
        // упреждение: где цель будет, когда долетит пуля
        float[] ball = hard ? Tells.ballistics(npc.getMainHandItem()) : null;
        double flight = bb.dist / (ball != null ? ball[0] : weapon.bulletSpeed);
        double k = (hard ? 1 : AiConfig.lead / 100.0) * flight;
        double lx = bb.targetVel.x * k, lz = bb.targetVel.z * k;
        // линия огня: пуля должна долететь — сначала в корпус, иначе в голову (из-за подоконника/забора), иначе не стрелять
        Vec3 eye = npc.getEyePosition();
        double py = hard ? partY : 0.6;
        Vec3 aim = new Vec3(t.getX() + lx, t.getY(py), t.getZ() + lz);
        if (!clear(eye, new Vec3(t.getX(), t.getY(py), t.getZ()), 0)) {
            Vec3 te = t.getEyePosition();                                            // выглядывает (stallean) — голова сбоку от тела
            aim = new Vec3(te.x + lx, te.y - 0.1, te.z + lz);
            if (!clear(eye, new Vec3(te.x, te.y - 0.1, te.z), 0)) { shots = 0; wallAt = npc.level().getGameTime(); why = "стена"; return; }
        }
        if (weapon == WeaponProfile.SNIPER && bb.dist > 9) {                  // снайпер: с места и только когда навёл — одна пуля, одна цель
            if (npc.getDeltaMovement().horizontalDistanceSqr() > 0.003) { why = "снайпер идёт"; return; }
            double off = Math.hypot(errYaw + lagYaw, errPitch) * bb.dist / 57.3;      // на сколько блоков мимо, если выстрелить сейчас
            if (off > 0.22 && bb.seeTicks < 70) { why = "сводит прицел"; return; }
        }
        if (ball != null && flight > 1) aim = aim.add(0, ball[1] * flight * (flight - 1) / 2, 0);   // поправка на падение пули
        if (friendInLine(eye, aim)) { shots = 0; why = "свой на линии"; return; }                           // свой на линии — не палить ему в спину
        aimed = true;
        shoot(aim, hasSlot(t) || (hard && weapon == WeaponProfile.SNIPER) ? 1f : hard ? 1.5f : 1.9f);
        aimed = false;
    }
    /** почему сейчас не стрелял (для стенда) */
    String why = ""; long whyAt = -10;
    /** пауза между очередями */
    boolean pausing() { return pause > 4; }
    private boolean aimed;                 // стреляет по видимой цели (а не на подавление) — действует ошибка прицела

    /** режим огня по дистанции: вплотную — поливает, средняя — короткие очереди, дальше — по 1–2 патрона */
    private int hardBurst(RandomSource r) {
        float k = AiConfig.burst / 5f * weapon.burst / 4f;                          // автомат = 1
        if (weapon == WeaponProfile.SNIPER || weapon == WeaponProfile.SHOTGUN) return 1;
        double d = bb.dist;
        float n = d < 8 ? 9 + r.nextInt(8) : d < 18 ? 4 + r.nextInt(4) : d < 35 ? 2 + r.nextInt(3) : 1 + r.nextInt(2);
        if (r.nextFloat() > bb.rank.smart && d > 12) n *= 2;                        // дикий жмёт на спуск дольше, чем надо
        return Math.max(1, Math.round(n * k));
    }
    private int hardPause(RandomSource r) {
        float base = weapon == WeaponProfile.SNIPER ? 0.75f : weapon == WeaponProfile.SHOTGUN ? 0.6f : bb.dist < 8 ? 0.12f : bb.dist < 18 ? 0.35f : 0.5f;
        return Math.round(base * AiConfig.burstPause / 0.8f * 20 * (0.7f + r.nextFloat() * 0.6f));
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
        if (npc.level().getGameTime() < bb.stunUntil || bb.panic || bb.lastSeen == null || weapon == WeaponProfile.SNIPER) return;   // снайпер не глядя не стреляет
        Vec3 aim = bb.lastSeen.add(0, 1.1, 0);
        if (!clear(npc.getEyePosition(), aim, 1000) || friendInLine(npc.getEyePosition(), aim)) return; // в своё же укрытие и в своих не палить
        long was = lastShot; shoot(aim, 3.5f); if (lastShot != was) blindAt = lastShot;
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
        if (NpcAccess.reloadLeft(npc) > 0) { why = "перезарядка"; return; }
        if (bb.target != null && bb.ceasefireFor != null && bb.ceasefireFor.equals(bb.target.getUUID())
                && npc.level().getGameTime() < bb.ceasefireUntil) return;          // игрок сдался — не стреляем
        if (pause > 0) { why = "пауза"; pause--; recoil = Math.max(0, recoil - 2); return; }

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
        if (AiConfig.hard()) {
            spread = hardSpread(aimed ? spreadMul : spreadMul * 1.4f);
            if (aimed) { yaw += errYaw + (float) lagYaw; pitch += errPitch; }
        }
        RandomSource r = npc.getRandom();
        yaw += (float) r.nextGaussian() * spread;
        pitch += (float) r.nextGaussian() * spread * 0.8f - recoil * 0.15f;

        npc.setYRot(yaw); npc.yBodyRot = yaw; npc.yHeadRot = yaw;
        int res = TaczBridge.shoot(npc, pitch, yaw);
        if (res != TaczBridge.OK) why = "TACZ " + res;
        if (res == TaczBridge.OK) {
            shots++; recoil++; lastShot = npc.level().getGameTime();
            TestBench.shot(npc);
            if (weapon == WeaponProfile.SNIPER || weapon == WeaponProfile.SHOTGUN) boltAt = lastShot + 6;
            if (weapon == WeaponProfile.SNIPER) bb.postShots++;
            boolean close = bb.dist < 8;                   // вплотную — длинные очереди почти без пауз
            if (burstLen == 0) burstLen = AiConfig.hard() ? hardBurst(r) : Math.max(close ? 3 : 1, Math.round(weapon.burst * AiConfig.burst / 5f * (0.6f + r.nextFloat() * 0.8f) * (close ? 2f : 1f)));
            if (shots >= burstLen) {                       // очередь кончилась — пауза: перевести дух, поправить прицел
                shots = 0; recoil = 0; burstLen = 0;
                pickPart();
                pause = AiConfig.hard() ? hardPause(r) : (int) (weapon.burstPause * AiConfig.burstPause / 0.8f * 20 * (0.6f + r.nextFloat() * 0.8f) * (bb.dist > 30 ? 1.4f : bb.dist < 8 ? 0.3f : 1f));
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
