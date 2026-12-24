package ru.tvink.stalnpc.ai;

import net.minecraft.world.phys.Vec3;

import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Pose;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcAccess;
import ru.tvink.stalnpc.NpcEntity;

import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * «Мозг» НПС — Utility AI.
 *
 *   Perception (сенсоры) ──► Blackboard (память) ──► Brain.think(): у каждого действия своя оценка 0..1,
 *                                                   выигрывает лучшее ──► Action.tick() каждый тик
 *                                                                          ├─ Nav (движение, анти-застревание)
 *                                                                          └─ Gunner (очереди, разброс)
 *
 * Выбор действия — раз в thinkInterval тиков (по умолчанию 5), а не каждый тик.
 * Чтобы НПС не «дёргался» между двумя близкими вариантами — гистерезис: текущее действие получает +0.15
 * и не прерывается раньше своего minTicks (кроме срочных: граната рядом, сдача).
 */
public final class Brain {
    private static final Map<NpcEntity, Brain> ALL = Collections.synchronizedMap(new WeakHashMap<>());
    public static Brain of(NpcEntity n) { return ALL.get(n); }
    public static Iterable<Brain> all() { synchronized (ALL) { return List.copyOf(ALL.values()); } }

    public final NpcEntity npc;
    public final Blackboard bb = new Blackboard();
    final Perception perception;
    public final Gunner gun;
    public final Nav nav;
    private final List<Actions.Action> actions = Actions.all();
    Actions.Action current;
    boolean relocatingNow;            // перебегает внутри действия (отход перекатами) — напарники прикрывают
    private int currentTicks;
    private long lastShout = -1000;
    long throwTill = -1000;           // бросает гранату — для анимации

    public Brain(NpcEntity npc) {
        this.npc = npc;
        perception = new Perception(npc, bb);
        gun = new Gunner(npc, bb);
        nav = new Nav(npc, bb);
        bb.lastHp = npc.getHealth();
        bb.grenades = Math.round(AiConfig.grenadeCount); bb.flashbangs = AiConfig.flashbangs;
        bb.persona = Persona.of(npc); bb.rank = Rank.of(npc);
        if (bb.persona == Persona.MANIAC) bb.grenades++;
        ALL.put(npc, this);
    }

    public long now() { return npc.level().getGameTime(); }
    public boolean mobile() { return !NpcAccess.stationary(npc); }
    /** снайпер держит дистанцию: не наступает, не штурмует, не обходит */
    /** враг виден и достаём из своего оружия — стрелять со своей позиции; наступать и обходить только когда он пропал из виду */
    public boolean openShot() { return bb.sees && bb.dist <= Math.min(AiConfig.range, gun.weapon.maxRange); }
    /** то же, но враг не в помещении, не вплотную и выстрелу ничто не мешает — штурм не нужен */
    public boolean inOpen() { return openShot() && !bb.targetEnclosed && bb.dist > 3.5 && now() - gun.wallAt >= 4; }
    /** враг на виду и никуда не бежит — держать позицию, а не лезть на него; пуш — когда убегает или спрятался */
    public boolean holdGround() { return openShot() && !bb.fleeing; }
    /** в отряде вперёд идёт половина, вторая держит сектор; меняются раз в 3 с */
    public boolean myTurn() { return bb.squadSize < 2 || bb.squadIdx % 2 == now() / 60 % 2; }
    /** враг давно на виду, а я далеко — можно подобраться на одно укрытие ближе: по одному и не чаще раза в 10–15 с */
    public boolean mayCreep() {
        return !sniper() && gun.weapon != WeaponProfile.LMG && !wounded() && bb.suppression < 0.5f && bb.dist > Math.max(13, gun.weapon.bestRange * 0.6)
                && now() - bb.combatStart > 120 && now() - bb.creepAt > 200 + (npc.getId() * 37 & 127) && (bb.squadSize < 2 || bb.squadIdx == now() / 120 % bb.squadSize);
    }
    private final Vec3[] fleeP = new Vec3[20]; private int fleeN = -1;
    private void watchFlee() {
        if ((now() + npc.getId()) % 5 == 0) {
            boolean mate = false; String sq = NpcAccess.squad(npc);
            if (!bb.sees && !sq.isEmpty()) for (Brain o : all()) if (o != this && o.bb.target == bb.target && o.bb.sees && !o.bb.fleeing && !o.bb.targetEnclosed && o.npc.isAlive() && o.npc.distanceToSqr(npc) < 1600 && sq.equalsIgnoreCase(NpcAccess.squad(o.npc))) { mate = true; break; }
            if (bb.sees) bb.checkedAt = -1000;
            else if (bb.lastSeen != null && !mate && bb.lostTicks > 10 && !CoverFinder.blocked(npc.level(), npc.getEyePosition(), bb.lastSeen.add(0, 1.4, 0), npc)) bb.checkedAt = now();   // место видно, а его нет
            bb.stillOpen = !bb.sees && !bb.targetEnclosed && bb.checkedAt < 0 && (mate || (bb.lostVel < 0.07 && bb.lostTicks < 160));
        }
        if (bb.sees) bb.lostVel = bb.targetVel.horizontalDistance();
        if (!bb.sees) { if (bb.fleeT > 0 && now() % 3 == 0) bb.fleeT--; bb.fleeing = bb.fleeT > 3 && bb.fleeing; fleeN = -1; return; }
        // ушёл за последнюю секунду (по прямой от нас) — не по мгновенной скорости: она скачет
        Vec3 p = bb.target.position(); if (fleeN < 0 || p.distanceToSqr(fleeP[(fleeN + 19) % 20] == null ? p : fleeP[(fleeN + 19) % 20]) > 16) { java.util.Arrays.fill(fleeP, p); fleeN = 0; }
        Vec3 o = fleeP[fleeN]; fleeP[fleeN] = p; fleeN = (fleeN + 1) % 20;
        double dx = p.x - npc.getX(), dz = p.z - npc.getZ(), len = Math.max(0.5, Math.sqrt(dx * dx + dz * dz)), away = ((p.x - o.x) * dx + (p.z - o.z) * dz) / len / 20;
        bb.fleeT = away > 0.1 ? Math.min(40, bb.fleeT + 1) : Math.max(0, bb.fleeT - 2);                  // быстрее, чем крадётся
        bb.fleeing = bb.dist > 7 && bb.fleeT > (bb.fleeing ? 4 : 8);
    }
    public boolean sniper() { return gun.weapon == WeaponProfile.SNIPER; }
    /** ранен и есть чем лечиться (или совсем плох) — сначала укрытие и аптечка, а не штурм. Отморозок/фанатик терпят дольше (persona.retreat). */
    public boolean wounded() {
        float pct = npc.getHealth() / npc.getMaxHealth() * 100f;
        return bb.lowHp || (pct < AiConfig.healHp * Math.min(1.2f, bb.persona.retreat) && Actions.Heal.kits(this) > 0) || now() < bb.disengageUntil
                || (Wounds.bleeding(npc) && bb.persona.retreat > 0.5f);            // кровь надо остановить
    }
    public boolean isRelocating() { return current != null && (current.relocating || relocatingNow); }
    public boolean isHealing() { return current instanceof Actions.Heal; }

    /** светошумовая: оглушён на ticks тиков — бросает текущее действие */
    public void stun(int ticks) {
        bb.stunUntil = Math.max(bb.stunUntil, now() + ticks);
        if (current != null) { current.stop(this); current = null; }
        nav.stop(); crouch(false);
    }

    public void start() {
        bb.lastHp = npc.getHealth(); gun.updateWeapon(); bb.mood = bb.mood == Blackboard.Mood.SURRENDER ? bb.mood : Blackboard.Mood.COMBAT;
        refreshZone(true); bb.farTicks = 0; bb.combatStart = now();
        bb.persona = Persona.of(npc); bb.rank = Rank.of(npc);
        bb.aggression = Math.max(bb.aggression, bb.persona.aggr);
        Gunner.ready(npc);
        rememberLonger();
        alertSquad();
    }

    private boolean memorySet;
    /**
     * Ванильные цели выбора врага (mustSee) забывают его через 3 с без прямой видимости — НПС тут же «терял» спрятавшегося
     * игрока и не шёл за ним. Даём памяти 30 с: за это время ИИ обходит, ищет, а потом сам бросает цель (см. tick).
     */
    private void rememberLonger() {
        if (memorySet) return;
        memorySet = true;
        try {
            net.minecraft.world.entity.ai.goal.GoalSelector ts = net.minecraftforge.fml.util.ObfuscationReflectionHelper
                    .getPrivateValue(net.minecraft.world.entity.Mob.class, npc, "f_21346_");
            if (ts != null) for (var w : ts.getAvailableGoals())
                if (w.getGoal() instanceof net.minecraft.world.entity.ai.goal.target.TargetGoal g) g.setUnseenMemoryTicks((int) (AiConfig.memory * 20));
        } catch (Exception ignored) {}
    }

    void refreshZone(boolean force) {
        long t = now();
        if (force || t - bb.zoneAt >= 40) { bb.zoneAt = t; bb.zone = ZoneData.forNpc(npc); }
    }

    /** заметил врага — поднять свой отряд (кто рядом и ещё без цели): все вместе, а не по одному */
    private void alertSquad() {
        net.minecraft.world.entity.LivingEntity t = npc.getTarget();
        String sq = NpcAccess.squad(npc);
        if (t == null || sq.isEmpty()) return;
        double r = Math.max(AiConfig.squadRadius * 1.5, bb.zone != null && !bb.zone.home ? bb.zone.radius : 0);
        for (NpcEntity m : ZoneData.members(npc.level(), sq, npc.position(), r))
            if (m != npc && m.getTarget() == null && m.canAttack(t)) m.setTarget(t);
    }

    public void stop() {
        if (current != null) current.stop(this);
        current = null; nav.stop(); crouch(false);
        Tells.setAim(npc, false);
        bb.resetCombat();
        bb.grenades = Math.round(AiConfig.grenadeCount) + (bb.persona == Persona.MANIAC ? 1 : 0); bb.flashbangs = AiConfig.flashbangs;  // после боя «пополнил» гранаты
        bb.panic = false;
        if (bb.mood == Blackboard.Mood.COMBAT) bb.mood = Blackboard.Mood.CALM;
    }

    public void tick() {
        long now = now();
        perception.tick(now);
        if (now < bb.stunUntil) {                                           // ослеплён — топчется, крутит головой, не стреляет
            nav.stop();
            if (now % 8 == 0) { var l = npc.getEyePosition().add(Vec3.directionFromRotation((npc.getRandom().nextFloat() - 0.5f) * 60, npc.getRandom().nextFloat() * 360).scale(4));
                npc.getLookControl().setLookAt(l.x, l.y, l.z, 40f, 40f); }
            return;
        }
        nav.tick();
        if (bb.target == null) return;
        watchFlee();
        gun.cycle();
        gun.settle();
        if (AiConfig.hard()) Tells.setAim(npc, !(nav.moving() && isRelocating()) && !bb.reloading);   // бежит — от бедра, иначе целится
        refreshZone(false);
        if (bb.zone != null && (now + npc.getId()) % 20 == 0) {             // цель ушла далеко за свою территорию — бросить
            boolean far = bb.zone.distXZ(bb.target.position()) > bb.zone.limit() + AiConfig.engage + 8;
            bb.farTicks = far ? bb.farTicks + 20 : 0;
            if (bb.farTicks >= 100 || (far && !bb.sees && bb.lostTicks > 60)) { npc.setTarget(null); return; }
        }
        if ((now + npc.getId()) % 20 == 0 && !Sense.keep(npc, bb.target)) { npc.setTarget(null); return; } // забыли — назад к патрулю
        if (now % 40 == 0) gun.updateWeapon();
        if ((now + npc.getId()) % 20 == 0) bb.morale = AiConfig.morale ? Morale.get(npc) : 1f;
        if (bb.panic && now > bb.panicUntil) bb.panic = false;
        if (!bb.panic && AiConfig.morale && bb.morale < 0.25f && bb.persona.panic > 0 && (bb.allies == 0 || bb.lowHp) && now > bb.panicRollAt) {
            bb.panicRollAt = now + 100;                                     // раз в 5 с — не сорвался ли
            if (npc.getRandom().nextFloat() < bb.persona.panic) { bb.panic = true; bb.panicUntil = now + 200 + npc.getRandom().nextInt(120); shout("panic"); }
        }
        if (AiConfig.breach && bb.sees && !inOpen() && !bb.lowHp && !bb.panic && mobile()) {                // дробовик и ПП — сближаться и давить
            if ((gun.weapon == WeaponProfile.SHOTGUN && bb.dist < 16) || (gun.weapon == WeaponProfile.SMG && bb.dist < 10))
                bb.assaultUntil = Math.max(bb.assaultUntil, now + 60);
        }
        if (bb.sees && (current == null || !current.ownsLook)) npc.getLookControl().setLookAt(bb.target, 30f, 30f);
        else if (now < bb.assaultUntil && bb.dist < 8 && (current == null || !current.ownsLook)) npc.getLookControl().setLookAt(bb.target, 40f, 40f); // ствол туда, где он есть

        boolean finished = current != null && current.done;
        if (bb.thinkNow) { bb.thinkNow = false; urgent = true; think(finished); urgent = false; }   // попали — решить сразу
        else if (current == null || finished || (now + npc.getId()) % (int) AiConfig.thinkInterval == 0) think(finished);
        if (current == null && !bb.sees && bb.lastSeen != null && now % 10 == 0)   // делать нечего — хотя бы держать на прицеле, где он был
            npc.getLookControl().setLookAt(bb.lastSeen.x, bb.lastSeen.y + 1.4, bb.lastSeen.z, 20f, 20f);
        if (current != null) {
            currentTicks++;
            if (!current.tick(this)) {
                current.done = true;
                if (currentTicks < 10) cool.put(current, now() + 40);         // сорвалось сразу (не пройти, нет земли) — не хвататься снова 2 с
            }
        }
    }

    /** выбрать лучшее действие */
    /** действия, которые только что сорвались, — на паузе (иначе мозг выбирает их каждый тик по кругу) */
    private final java.util.Map<Actions.Action, Long> cool = new java.util.HashMap<>();

    private boolean urgent;
    private void think(boolean finished) {
        Actions.Action best = null; float bestScore = 0.01f;
        for (Actions.Action a : actions) {
            if (a.needsMove && !mobile()) continue;
            Long cd = cool.get(a);
            if (cd != null && now() < cd) continue;
            float s = a.score(this);
            if (a == current && !finished) s += 0.15f;                       // гистерезис
            if (s > bestScore) { bestScore = s; best = a; }
        }
        if (best == current && !finished) return;
        // не бросать начатое раньше времени, если новое не срочное
        if (current != null && !finished && currentTicks < current.minTicks && bestScore < 0.95f && !urgent) return;
        if (current != null) current.stop(this);
        current = best; currentTicks = 0;
        if (current != null) {
            current.done = false;
            if (AiConfig.debug) Log.info(String.format("[ИИ] %s#%d -> %s (%.2f) роль=%s видит=%s дист=%d хп=%d подавл=%.1f", npc.getName().getString(), npc.getId(), current.name, bestScore, bb.role, bb.sees, (int) bb.dist, (int) npc.getHealth(), bb.suppression));
            TestBench.action(npc, current.name);
            current.start(this);
        }
    }

    public void crouch(boolean c) {
        if (!AiConfig.crouch) c = false;
        Pose want = c ? Pose.CROUCHING : Pose.STANDING;
        if (npc.getPose() != want) npc.setPose(want);
    }

    /** короткая реплика ближайшим игрокам (не чаще раза в 5 с) */
    private static final java.util.Map<NpcEntity, Long> SAID = new java.util.WeakHashMap<>();

    /** выкрик от имени любого НПС (и без «мозга» — в патруле), не чаще раза в 5 с на НПС */
    public static boolean shoutAs(NpcEntity n, String key) {
        AiConfig.ensure();
        long t = n.level().getGameTime();
        Long last = SAID.get(n);
        if (!AiConfig.shout || (last != null && t - last < 100)) return false;
        String line = Triggers.shout(key, n.getRandom());
        if (line == null) return false;
        SAID.put(n, t);
        net.minecraft.network.chat.Component msg = net.minecraft.network.chat.Component.literal("§7<" + n.getName().getString() + "> §f" + line);
        for (net.minecraft.server.level.ServerPlayer p : n.level().getEntitiesOfClass(net.minecraft.server.level.ServerPlayer.class, n.getBoundingBox().inflate(20)))
            p.sendSystemMessage(msg);
        return true;
    }

    public void shout(String key) {
        if (!AiConfig.shout || now() - lastShout < 100) return;
        String line = Triggers.shout(key, npc.getRandom());
        if (line == null) return;
        lastShout = now();
        say(line);
    }

    /** сказать фразу игрокам в 24 блоках (в чат, от имени НПС) */
    public void say(String line) {
        Component msg = Component.literal("§7<" + npc.getName().getString() + "> §f" + line);
        for (ServerPlayer p : npc.level().getEntitiesOfClass(ServerPlayer.class, npc.getBoundingBox().inflate(24))) p.sendSystemMessage(msg);
    }
}
