package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcAccess;

import java.util.List;

/**
 * Набор действий Utility AI. У каждого:
 *   score() — насколько действие уместно сейчас (0 — никак, ~0.5 — обычное, ≥0.95 — срочное, прерывает всё);
 *   start() — подготовка (тут дорогие вещи: поиск укрытия, расчёт броска);
 *   tick()  — каждый тик, дёшево; вернуть false — действие закончено.
 * Новое действие = новый класс здесь + строчка в all().
 */
public final class Actions {
    private Actions() {}

    static List<Action> all() {
        return List.of(new Surrender(), new Flee(), new Evade(), new ReturnToZone(), new Retreat(), new KeepAway(), new Medic(), new Ambush(), new ThrowGrenade(), new Heal(), new Breach(), new SniperPost(), new TakeCover(), new CoverFight(),
                new Flank(), new Suppress(), new Advance(), new Engage(), new Search(), new TacticalReload(), new ClearLine(), new Regain());
    }

    public abstract static class Action {
        final String name;
        int minTicks = 10;          // минимум тиков, прежде чем можно переключиться на несрочное
        boolean needsMove;          // стоячим НПС (stationary) недоступно
        boolean relocating;         // перебежка — союзники прикроют огнём
        boolean ownsLook;           // действие само управляет взглядом
        boolean done;
        int t;                      // тиков с начала
        Action(String name) { this.name = name; }
        abstract float score(Brain b);
        void start(Brain b) { t = 0; }
        abstract boolean tick(Brain b);
        void stop(Brain b) {}
    }

    // =====================================================================================================
    /** Сдался (после «сдавайся!» от игрока, если дела плохи): сидит, не стреляет. Ранят — снова в бой. */
    static final class Surrender extends Action {
        Surrender() { super("сдача"); ownsLook = true; }
        float score(Brain b) { return b.bb.mood == Blackboard.Mood.SURRENDER ? 2f : 0f; }
        void start(Brain b) { super.start(b); b.nav.stop(); b.shout("surrender"); }
        boolean tick(Brain b) {
            b.crouch(true);
            if (b.bb.target != null) b.npc.getLookControl().setLookAt(b.bb.target.getX(), b.bb.target.getY(), b.bb.target.getZ(), 10f, 10f);
            b.npc.setXRot(35f);                                   // голову вниз
            return b.bb.mood == Blackboard.Mood.SURRENDER;
        }
    }

    // =====================================================================================================
    /** Рядом граната/ТНТ — бежать прочь, лучше за укрытие. Самое срочное после сдачи. */
    static final class Evade extends Action {
        Evade() { super("уход от гранаты"); needsMove = true; relocating = true; minTicks = 20; }
        float score(Brain b) { return b.bb.dangerPos != null && b.now() < b.bb.dangerUntil ? 1.5f : 0f; }
        void start(Brain b) {
            super.start(b);
            Vec3 away = b.npc.position().subtract(b.bb.dangerPos).multiply(1, 0, 1);
            if (away.lengthSqr() < 0.01) away = new Vec3(1, 0, 0);
            away = away.normalize().yRot((b.npc.getRandom().nextFloat() - 0.5f) * 1.2f);
            Vec3 to = b.npc.position().add(away.scale(8));
            BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(to.x), b.npc.getBlockY(), Mth.floor(to.z));
            b.crouch(false);
            if (g != null) b.nav.go(g, 1.5); else b.nav.go(to, 1.5);
            b.shout("grenade_seen");
        }
        boolean tick(Brain b) {
            t++;
            return t < 45 && b.bb.dangerPos != null && b.npc.position().distanceToSqr(b.bb.dangerPos) < 64 && !b.nav.stuck;
        }
    }

    // =====================================================================================================
    /** Бросок гранаты: цель засела за укрытием, врагов кучка или игрок «напросился». Траектория считается заранее. */
    static final class ThrowGrenade extends Action {
        GrenadeSolver.Throw plan;
        ThrowGrenade() { super("граната"); ownsLook = true; minTicks = 16; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (!AiConfig.grenades || bb.grenades <= 0 || b.now() < bb.grenadeReadyAt || bb.lastSeen == null || !Intel.grenadeFree(b.npc)) return 0;
            double d = Math.sqrt(b.npc.distanceToSqr(bb.lastSeen));
            if (d < AiConfig.grenadeMinDist || d > AiConfig.grenadeMaxDist) return 0;
            float s = 0;
            if (bb.targetInCover) s += AiConfig.hard() && bb.lostTicks > 70 ? 0.75f : 0.6f;                                  // выкурить из-за укрытия
            if (bb.enemies >= 2) s += 0.35f;                                  // врагов кучка
            s += bb.grenadeUrge * 0.6f;                                        // провокации/команды из чата
            s *= bb.persona.grenade;
            if (bb.sees && bb.enemies < 2 && bb.grenadeUrge < 0.3f) s *= 0.3f; // видим одиночку — проще застрелить
            return Math.min(0.9f, s);
        }
        void start(Brain b) {
            super.start(b);
            plan = GrenadeSolver.solve(b.npc, b.bb.lastSeen);
            b.bb.grenadeReadyAt = b.now() + (plan == null ? 60 : (long) (AiConfig.grenadeCooldown * 20)); // нет безопасного броска — попробуем позже
            if (plan != null) { b.nav.stop(); b.crouch(false); b.throwTill = b.now() + 16; }
        }
        boolean tick(Brain b) {
            if (plan == null) return false;
            t++;
            Vec3 look = b.npc.getEyePosition().add(plan.velocity().normalize().scale(5));
            b.npc.getLookControl().setLookAt(look.x, look.y, look.z, 40f, 40f);
            if (t == 8) {                                                     // замах — и бросок
                b.npc.swing(InteractionHand.OFF_HAND);
                GrenadeEntity g = new GrenadeEntity(b.npc.level(), b.npc);
                g.setPos(plan.from().x, plan.from().y, plan.from().z);
                g.setDeltaMovement(plan.velocity());
                if (AiConfig.hard()) g.cook(plan.time() + 24 - Math.round(16 * b.bb.rank.smart));   // выдержал в руке: рванёт почти сразу, как упадёт
                b.npc.level().addFreshEntity(g);
                b.bb.grenades--; b.bb.grenadeUrge = 0; Intel.grenadeUsed(b.npc);
                b.shout("grenade"); TestBench.grenade(b.npc);
            }
            return t < 16;
        }
    }

    // =====================================================================================================
    /** Перебежка в укрытие: под огнём, перезарядка, мало здоровья, нас обошли или просто пора сменить позицию. */
    static final class TakeCover extends Action {
        boolean retreatOnly;                                                   // не укрытие, а просто отход подальше (ранен, укрытий нет)
        TakeCover() { super("в укрытие"); needsMove = true; relocating = true; minTicks = 20; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (!AiConfig.cover) return 0;
            if (bb.cover == null && b.now() - bb.coverSearchAt < (b.openShot() && !b.wounded() ? 80 : 30)) return 0;   // только что искали — не нашли
            boolean inCover = bb.cover != null && b.npc.blockPosition().closerThan(bb.cover.pos, 1.5) && !bb.coverCompromised;
            if (inCover && (bb.cover.full || !b.wounded() || !bb.sees || b.now() - bb.lastHurtAt > 30 || b.now() - bb.coverSearchAt < 160)) return 0;   // ранен, а низкая стенка не спасает — искать укрытие в рост
            if (b.current instanceof Engage e && e.running() && !b.wounded() && !bb.reloading) return 0;   // уже бежит к укрытию, отстреливаясь
            float s = bb.suppression * 0.6f;
            if (bb.reloading) s += 0.5f;
            if (bb.lowHp) s += 0.45f;
            if (Heal.wants(b)) s += 0.35f;                                      // ранен, есть аптечка — сначала за укрытие
            if (b.now() - bb.lastHurtAt < 40) s += 0.25f;
            if (bb.coverCompromised) s += 0.5f;
            if (bb.sees && bb.dist > 8 && bb.cover == null) s += 0.3f;          // в открытую стоять не стоит
            if (b.now() - bb.combatStart < 60 && bb.dist > 8) s += 0.35f;      // бой только начался — к укрытию, отстреливаясь
            if (bb.aggression > 0.5f) s *= 0.6f;                               // разозлили — меньше прячется
            if (b.now() < bb.assaultUntil && !bb.lowHp) s *= 0.2f;             // штурм — не прятаться
            s *= bb.persona.cover;
            if (b.wounded()) s = Math.max(s, 0.9f);                            // ранен — к укрытию и аптечке сразу, что бы ни делал
            if (bb.dist < 4) s *= 0.3f;                                        // вплотную бегать бесполезно — отстреливаться
            return Math.min(b.wounded() ? 0.97f : 0.9f, s);
        }
        void start(Brain b) {
            super.start(b);
            Blackboard bb = b.bb;
            bb.coverSearchAt = b.now();
            Vec3 threat = bb.target != null ? bb.target.getEyePosition() : bb.lastSeen;
            boolean hurt = b.wounded();
            retreatOnly = false;
            CoverFinder.Mode mode = bb.lowHp || bb.reloading || hurt || b.sniper() ? CoverFinder.Mode.AWAY
                    : !b.holdGround() && (bb.aggression > 0.3f || bb.role == Blackboard.Role.FLANKER) ? CoverFinder.Mode.FORWARD : CoverFinder.Mode.NEAR;
            // сначала ближнее укрытие (блок, угол стены — до 6 блоков), потом подальше
            bb.cover = threat == null ? null : CoverFinder.find(b.npc, threat, hurt ? CoverFinder.Mode.AWAY : CoverFinder.Mode.NEAR, 1, hurt ? 9 : 6, bb, b.gun.weapon.bestRange);
            if (bb.cover == null && threat != null) bb.cover = CoverFinder.find(b.npc, threat, mode, 2, bb.lowHp || hurt || b.sniper() ? 18 : 12, bb, b.gun.weapon.bestRange);
            bb.coverCompromised = false;
            // укрытия нет или до него далеко, а враг не дальше 24 блоков — не стоять в открытую, а сразу штурмовать
            double farR = 7 * bb.persona.cover;                                // осторожный и до дальнего укрытия добежит, отморозок — нет
            boolean far = bb.cover == null || b.npc.blockPosition().distSqr(bb.cover.pos) > farR * farR;
            if (far && b.openShot() && !hurt && !bb.lowHp && !bb.reloading && !b.sniper()) { bb.cover = null; done = true; return; }   // враг на виду, укрытие далеко — стрелять с места, а не бежать по открытому
            if (far && !b.openShot() && AiConfig.breach && !bb.lowHp && !hurt && !b.sniper() && !bb.reloading && bb.target != null && bb.dist <= (bb.targetEnclosed ? 24 : 10) * bb.persona.assault && b.mobile()) {   // штурм с ходу — вплотную или в помещение; дальше — наступление перекатами
                bb.cover = null; bb.assaultUntil = b.now() + 100; done = true; b.shout("breach");
                return;
            }
            if (bb.cover == null && hurt && threat != null) {                  // ранен, укрытия нет — хотя бы разорвать дистанцию, уйти с линии
                Vec3 away = b.npc.position().subtract(threat).multiply(1, 0, 1);
                if (away.lengthSqr() > 1e-3) {
                    away = away.normalize();
                    for (int k = 0; k < 3 && bb.cover == null; k++) {
                        Vec3 p = b.npc.position().add(away.yRot((float) Math.toRadians((k == 1 ? 40 : k == 2 ? -40 : 0))).scale(10));
                        BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(p.x), b.npc.getBlockY(), Mth.floor(p.z));
                        if (g != null && !bb.isBad(g) && bb.allowed(g)) { bb.cover = new CoverFinder.Spot(g, null, threat); retreatOnly = true; }
                    }
                }
            }
            if (bb.cover != null) { b.crouch(false); b.nav.goExact(Vec3.atBottomCenterOf(bb.cover.pos), bb.lowHp || hurt ? 1.45 : 1.3); if (bb.reloading) b.shout("reload"); else if (hurt) b.shout("heal"); }
        }
        boolean tick(Brain b) {
            Blackboard bb = b.bb;
            if (done) return false;
            if (bb.cover == null || b.nav.stuck) { bb.cover = null; return false; }
            t++;
            if (bb.sees && bb.dist < b.gun.weapon.maxRange && !bb.reloading) {
                runFire(b);
            }
            if (b.nav.reached(bb.cover.pos)) { b.nav.stop(); if (retreatOnly) bb.cover = null; return false; }
            return t < 140;
        }
    }

    /** прижаться к укрытию, если стоит рядом, и присесть (лечение, перезарядка) */
    static void tuck(Brain b) {
        Blackboard bb = b.bb;
        Vec3 c = bb.cover == null || bb.coverCompromised ? null : Vec3.atBottomCenterOf(bb.cover.pos);
        if (c != null && b.nav.at(c, 1.9) && !b.nav.at(c, 0.4)) { b.nav.goExact(c, 1.1); return; }
        b.nav.stop(); b.crouch(true);
    }

    /** огонь на бегу к укрытию: боком и вперёд — отстреливается на ходу; спиной к врагу — рядом пятится с огнём, далеко (или ранен) просто бежит */
    static void runFire(Brain b) {
        Blackboard bb = b.bb;
        if (bb.cover == null || bb.target == null) return;
        Vec3 way = Vec3.atBottomCenterOf(bb.cover.pos).subtract(b.npc.position()).multiply(1, 0, 1), foe = bb.target.position().subtract(b.npc.position()).multiply(1, 0, 1);
        boolean back = way.lengthSqr() > 0.01 && way.normalize().dot(foe.normalize()) < -0.35;
        if (!back || (way.lengthSqr() < 16 && !b.wounded())) b.gun.fireAtTarget();
    }

    // =====================================================================================================
    /** Бой из укрытия: сидит (перезарядка, пережидает огонь) → выглядывает (встаёт или шаг вбок) → очередь → снова прячется. */
    static final class CoverFight extends Action {
        boolean peeking, bait; int phaseT, phaseLen, held, maxPeeks; long relocateAt;
        CoverFight() { super("бой из укрытия"); minTicks = 30; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (bb.cover == null || bb.coverCompromised) return 0;
            if (!b.npc.blockPosition().closerThan(bb.cover.pos, 1.5)) return 0;
            if (!bb.sees && bb.lostTicks > 40 && !bb.reloading && !bb.lowHp) return 0.35f;   // цель пропала — сидеть незачем, искать
            return 0.7f;
        }
        void start(Brain b) {
            super.start(b); peeking = false; bait = false; phaseT = 0; phaseLen = hideLen(b); held = 0; b.bb.peeks = 0; maxPeeks = 2 + b.npc.getRandom().nextInt(2);
            relocateAt = b.now() + (long) (AiConfig.reposition * 20 * (0.7 + b.npc.getRandom().nextFloat() * 0.6));
        }
        int hideLen(Brain b) {
            int h = (int) (AiConfig.hideTime * 20 * (0.6 + b.npc.getRandom().nextFloat() * 0.8) * (1 + b.bb.suppression));
            return b.bb.reloading ? Math.max(h, NpcAccess.reloadLeft(b.npc) + 5) : h;
        }
        boolean tick(Brain b) {
            Blackboard bb = b.bb;
            if (bb.cover == null || bb.coverCompromised) return false;
            phaseT++;
            if (!peeking) {                                                    // ---- спрятался
                Persona pr = bb.persona;
                boolean blind = (pr == Persona.MANIAC || pr == Persona.ROOKIE || pr == Persona.FANATIC) && !bb.reloading
                        && bb.lastSeen != null && bb.lostTicks < 100 && (phaseT % 30) < 6;
                b.crouch(!blind);                                              // привстал и дал очередь не глядя
                if (blind) b.gun.fireBlind();
                Vec3 home = Vec3.atBottomCenterOf(bb.cover.pos);
                if (!b.nav.at(home, 0.35) && !b.nav.moving() && phaseT % 10 == 1) b.nav.goExact(home, 1.0);      // прижаться к укрытию
                boolean hard = AiConfig.hard(), weak = b.now() < bb.weakUntil;       // он перезаряжается/лечится — выходить сейчас
                if (hard && bb.lastSeen != null) b.npc.getLookControl().setLookAt(bb.lastSeen.x, bb.lastSeen.y + 1.45, bb.lastSeen.z, 30f, 30f); // ствол уже там, откуда он выйдет
                if (hard && !weak && phaseT >= phaseLen && !bb.reloading && bb.target != null && b.npc.getRandom().nextFloat() < bb.rank.smart
                        && Tells.holdsAngle(bb.target, (bb.cover.peekAt != null ? bb.cover.peekAt : b.npc.position()).add(0, 1.5, 0))) {
                    phaseLen = phaseT + 14; TestBench.note(b.npc, "угол под прицелом — ждёт");
                    if (++held >= 4 && b.mobile()) { held = 0; bb.cover = null; bb.coverSearchAt = 0; return false; }   // не выпускает — выйти с другой стороны
                }
                if ((phaseT >= phaseLen || (hard && weak && phaseT > 3)) && !bb.reloading) {
                    peeking = true; phaseT = 0; held = 0;
                    bait = hard && !weak && bb.peeks == 0 && bb.cover.peek != null && b.npc.getRandom().nextFloat() < bb.rank.smart * 0.35f; // ложный выход: выманить выстрел
                    bb.peeks++;
                    phaseLen = bait ? 8 : !hard ? 30 + b.gun.weapon.burst * 5 : 28 + b.npc.getRandom().nextInt(16) + (b.gun.weapon == WeaponProfile.LMG ? 40 : b.gun.weapon == WeaponProfile.SNIPER ? 40 : 0) + (weak ? 30 : 0);
                    if (bb.allyNeedsCover && AiConfig.coverAllies) { phaseLen *= 2; b.shout("covering"); } // прикрыть перебегающего
                    if (bb.cover.peekAt != null) b.nav.goExact(bb.cover.peekAt, 1.0);
                }
            } else {                                                           // ---- выглянул
                b.crouch(bb.cover.peek != null && bb.sees && bb.peeks % 2 == 1 && b.now() - b.gun.wallAt > 10);   // из-за угла: раз с колена, раз стоя с наклоном
                if (bait) { if (phaseT == 1) TestBench.note(b.npc, "ложный выход"); }
                else if (bb.sees) b.gun.fireAtTarget();
                else if (bb.role != Blackboard.Role.FLANKER && bb.targetInCover) b.gun.fireSuppressive(); // прижать огнём
                if (phaseT > 20 && b.now() - b.gun.blockedAt < 5 && b.mobile()) { bb.cover = null; return false; } // свой загородил — другое укрытие
                if (b.sniper() && b.gun.weapon == WeaponProfile.SNIPER && phaseT > 8 && b.now() - b.gun.lastShot == 5 && bb.dist > 9) { phaseT = phaseLen; TestBench.note(b.npc, "выстрел — и за укрытие"); }   // затвор — спрятавшись
                if (phaseT >= phaseLen || bb.reloading || (bb.suppression > 0.7f && b.now() >= bb.weakUntil)) {
                    if (AiConfig.hard() && bb.peeks >= maxPeeks && !bb.reloading && b.mobile() && !b.wounded()) { bb.cover = null; bb.coverSearchAt = 0; return false; } // с одного места три раза не выходят
                    peeking = false; bait = false; phaseT = 0; phaseLen = hideLen(b);
                    if (bb.cover.peekAt != null) b.nav.goExact(Vec3.atBottomCenterOf(bb.cover.pos), 1.1);
                }
            }
            // сидеть вечно нельзя: через reposition сек — новая позиция (не во время прикрытия союзника)
            if (b.now() >= relocateAt && !(bb.allyNeedsCover && AiConfig.coverAllies) && !bb.reloading && b.mobile()) {
                bb.cover = null; return false;
            }
            return bb.sees || bb.lostTicks < 60 || bb.reloading || bb.lowHp;
        }
        void stop(Brain b) { b.crouch(false); }
    }

    // =====================================================================================================
    /** Обход с фланга: пока сдерживающие прижимают цель огнём, фланговый заходит под углом ~80°. */
    static final class Flank extends Action {
        Flank() { super("обход"); needsMove = true; relocating = true; minTicks = 40; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (Wounds.leg(b.npc)) return 0;                                      // хромой не обходит
            if (bb.role != Blackboard.Role.FLANKER || bb.lowHp || bb.reloading || bb.dist < 7 || b.sniper() || b.wounded()) return 0;
            if (b.openShot() || !bb.targetInCover || bb.stillOpen) return 0;                       // врага видно — стрелять; обходить, когда спрятался
            Vec3 tp = bb.sees ? bb.target.position() : bb.lastSeen;
            if (b.now() - bb.flankDoneAt < 200 && bb.flankTargetAt != null && tp != null && tp.distanceToSqr(bb.flankTargetAt) < 25) return 0; // уже обошли эту позицию
            return 0.6f + Math.max(0, bb.aggression) * 0.2f;
        }
        void start(Brain b) {
            super.start(b);
            Blackboard bb = b.bb;
            Vec3 tp = bb.sees && bb.target != null ? bb.target.position() : bb.lastSeen;
            if (tp == null) { done = true; return; }
            Vec3 from = b.npc.position().subtract(tp).multiply(1, 0, 1).normalize();
            Vec3 dir = from.yRot((float) Math.toRadians(80 * bb.flankSide));
            double rad = Mth.clamp(bb.dist * 0.6, 6, 14);
            Vec3 p = tp.add(dir.scale(rad));
            BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(p.x), Mth.floor(tp.y), Mth.floor(p.z));
            if (g == null || bb.isBad(g) || !bb.allowed(g)) { bb.flankSide = -bb.flankSide; done = true; return; }
            b.crouch(false); b.nav.go(g, 1.25);
            b.shout("flank");
        }
        boolean tick(Brain b) {
            if (done) return false;
            t++;
            if (b.openShot() && t > 10) { b.nav.stop(); return false; }          // показался — остановиться и стрелять
            return t < 200 && b.nav.moving() && !b.nav.stuck;
        }
        void stop(Brain b) {
            b.bb.flankDoneAt = b.now();
            b.bb.flankTargetAt = b.bb.sees && b.bb.target != null ? b.bb.target.position() : b.bb.lastSeen;
        }
    }

    /**
     * Место вокруг цели для своего номера в отряде (обступить, а не лезть всем в одну точку):
     * сторона — откуда подходит сам, плюс сдвиг на ~50° на каждый номер.
     */
    static Vec3 ring(Brain b, Vec3 tp, double r) {
        Vec3 from = b.npc.position().subtract(tp).multiply(1, 0, 1);
        if (from.lengthSqr() < 1e-3) from = new Vec3(1, 0, 0);
        double off = (b.bb.squadIdx - (b.bb.squadSize - 1) / 2.0) * 50;
        Vec3 d = from.normalize().yRot((float) Math.toRadians(off));
        for (double rr : new double[] { r, r + 1.5, r - 1 }) {
            Vec3 p = tp.add(d.scale(rr));
            BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(p.x), Mth.floor(tp.y), Mth.floor(p.z));
            if (g != null) return Vec3.atBottomCenterOf(g);
        }
        return tp;
    }

    // =====================================================================================================
    /** Огонь на подавление по месту, где спряталась цель (сдерживающий в отряде). */
    static final class Suppress extends Action {
        Suppress() { super("подавление"); ownsLook = true; minTicks = 40; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (b.sniper()) return 0;                                           // снайпер по стенам не палит — ждёт, когда высунется
            boolean lmg = b.gun.weapon == WeaponProfile.LMG;                    // пулемётчик давит огнём и в одиночку
            if ((bb.role != Blackboard.Role.SUPPRESSOR && !lmg) || bb.sees || !bb.targetInCover || bb.reloading
                    || (bb.allies < 1 && !lmg) || bb.lostTicks > (lmg ? 200 : 120) || (AiConfig.hard() && Heal.wants(b))) return 0;   // истекает кровью — не до подавления
            return lmg ? 0.66f : 0.55f;
        }
        boolean tick(Brain b) {
            t++;
            Vec3 p = b.bb.lastSeen;
            if (p == null) return false;
            b.nav.stop();
            b.npc.getLookControl().setLookAt(p.x, p.y + 1.2, p.z, 30f, 30f);
            b.crouch(t < 25 || b.now() - b.gun.lastShot < 25);                 // с колена; оттуда не выстрелить — встать
            b.gun.fireSuppressive();
            return t < (b.gun.weapon == WeaponProfile.LMG ? 100 : 60) && !b.bb.sees;
        }
    }

    // =====================================================================================================
    /**
     * Наступление: численный перевес, злость, «отходим!» от игрока, дробовик или цель далеко.
     * Не по прямой: перебежками от укрытия к укрытию, а где укрытий нет — зигзагом;
     * члены отряда расходятся веером (каждый со своего угла), так цель берут в полукольцо.
     */
    static final class Advance extends Action {
        int repath, hold, hops;
        boolean toCover;
        Advance() { super("наступление"); needsMove = true; relocating = true; minTicks = 30; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (bb.lowHp || bb.reloading || (bb.lastSeen == null && !bb.sees) || b.wounded()) return 0;
            if (bb.stillOpen && !bb.fleeing) return 0;                          // он там же, на виду — это я отошёл: найти, откуда видно (Regain)
            if (b.holdGround()) return 0;                                       // враг на виду и не бежит — стрелять со своей позиции, не лезть
            if (b.sniper() && (bb.sees ? bb.dist < b.gun.weapon.maxRange : bb.lostTicks < 900 || bb.dist < AiConfig.sniperDist * 1.5)) return 0; // снайпер не наступает
            float s = 0;
            if (bb.dist > b.gun.weapon.bestRange * 1.2 && (bb.sees || bb.lostTicks > 25)) s = 0.58f;   // мелькнул за углом — не бросать огонь ради рывка
                                   // далеко — сближаться
            if (!bb.sees && bb.lostTicks > 30) s = 0.62f;                                   // спрятался — идти за ним (обходом/перебежками)
            if (AiConfig.assault && bb.allies + 1 >= AiConfig.pushMin && bb.allies + 1 > bb.enemies) s = Math.max(s, 0.55f);
            if (b.gun.weapon == WeaponProfile.SHOTGUN && bb.dist > 8) s = Math.max(s, 0.6f);
            if (bb.pushOrder) s = Math.max(s, 0.75f);
            s += Math.max(0, bb.aggression) * 0.3f;
            if (bb.fleeing && bb.dist > 9 && b.gun.weapon != WeaponProfile.LMG)               // убегает — половина отряда за ним, вторая прикрывает огнём с места
                s = Math.max(s, bb.dist > b.gun.weapon.bestRange * 0.45 && (b.current == this || b.myTurn()) ? 0.88f : 0.6f);
            else if (bb.sees && bb.dist < b.gun.weapon.bestRange * 0.8 && !bb.pushOrder) s *= 0.3f; // уже на своей дистанции
            if (!bb.sees && bb.lastSeen != null && b.npc.position().distanceToSqr(bb.lastSeen) < 9) s = 0;  // дошли до места — дальше поиск
            if (!bb.sees && bb.lastSeen != null && b.current instanceof Search
                    && b.npc.position().distanceToSqr(bb.lastSeen) < 144) s = 0;                     // уже ищем — не дёргаться «наступление ↔ поиск»
            if (Wounds.leg(b.npc)) s *= 0.5f;
            if (bb.zone != null && bb.lastSeen != null && !bb.zone.inside(bb.lastSeen, bb.zone.limit() + 4)
                    && !bb.zone.inside(b.npc.position(), bb.zone.limit() - 4)) s *= 0.2f;   // упёрлись в границу — дальше не лезем
            return s;
        }
        void start(Brain b) { super.start(b); repath = 0; hold = 0; hops = 0; toCover = false; b.crouch(false); }
        boolean tick(Brain b) {
            Blackboard bb = b.bb;
            t++;
            if ((b.holdGround() || bb.stillOpen && !bb.fleeing) && t > 10) { b.nav.stop(); return false; }        // показался — встать и стрелять
            Vec3 goal = bb.sees && bb.target != null ? bb.target.position() : bb.lastSeen;
            if (goal == null) return false;
            if (!bb.sees && b.npc.position().distanceToSqr(goal) < 9) return false;      // пришли туда, где видели, — пусть ищет
            if (bb.sees && bb.fleeing) s0(b); else if (hold == 0 && !toCover && !b.nav.moving() && !b.myTurn()) hold = 8;   // очередь напарника — держать сектор
            if (hold > 0) {                                                    // добежал до укрытия — пара очередей и дальше
                hold--;
                b.crouch(!bb.sees);
                if (bb.sees) b.gun.fireAtTarget();
                else if (bb.lastSeen != null) b.npc.getLookControl().setLookAt(bb.lastSeen.x, bb.lastSeen.y + 1.4, bb.lastSeen.z, 25f, 25f);
                if (hold == 0) { b.crouch(false); repath = 0; }
                return t < 260;
            }
            if (toCover && bb.cover != null && b.nav.reached(bb.cover.pos)) {
                toCover = false; b.nav.stop(); hold = (bb.sees && !b.openShot() ? 5 : 15) + b.npc.getRandom().nextInt(20);
                return true;
            }
            if (--repath <= 0 || !b.nav.moving()) {
                repath = 35;
                hops++;
                Vec3 me = b.npc.position();
                double want = Math.max(2, bb.dist - b.gun.weapon.bestRange * 0.6);
                // 1) укрытие впереди — перебежка
                CoverFinder.Spot s = AiConfig.cover && bb.dist > 10 ? CoverFinder.find(b.npc, goal.add(0, 1.5, 0), CoverFinder.Mode.FORWARD, 3, bb.sees && !b.openShot() ? 15 : 10, bb, b.gun.weapon.bestRange) : null;
                if (s != null && s.pos.distToCenterSqr(goal) < me.distanceToSqr(goal) - 9) {
                    bb.cover = s; toCover = true;
                    b.nav.goExact(Vec3.atBottomCenterOf(s.pos), 1.3);
                } else {
                    // 2) зигзаг: шаг 5–7 блоков под углом к цели, сторона меняется каждую перебежку
                    toCover = false;
                    Vec3 dir = goal.subtract(me).multiply(1, 0, 1).normalize();
                    float zig = (hops % 2 == 0 ? 1 : -1) * 28f;
                    dir = dir.yRot((float) Math.toRadians(fan(bb) + zig));
                    Vec3 to = me.add(dir.scale(Math.min(want, 5 + b.npc.getRandom().nextInt(3))));
                    BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(to.x), Mth.floor(me.y), Mth.floor(to.z));
                    if (g == null || bb.isBad(g)) g = CoverFinder.groundAny(b.npc.level(), Mth.floor(goal.x), Mth.floor(goal.y), Mth.floor(goal.z));
                    if (g == null) return false;
                    b.nav.go(g, bb.sees && !b.openShot() ? 1.35 : bb.dist > 12 ? 1.25 : 1.05);
                }
            }
            if (bb.sees && t % 2 == 0) b.gun.fireAtTarget();
            if (b.nav.stuck) return false;
            return t < 260 && !(bb.sees && bb.dist < b.gun.weapon.bestRange * (bb.fleeing ? 0.45 : 0.7));
        }
    }

    /** преследует бегущего — без пауз на «очередь» */
    private static void s0(Brain b) { TestBench.note(b.npc, "преследует"); }

    /**
     * Точка, откуда видно место (feet — где стоит, eye — куда смотреть): кольца 2 / 3,5 / 5 блоков вокруг, сначала дешёвая
     * проверка луча, потом (не больше 4 раз) — можно ли туда дойти. Штурм — по самому врагу, поиск — по месту, где видели.
     */
    static Vec3 vantage(Brain b, Vec3 feet, Vec3 te) {
        int tries = 0;
        for (double r : new double[] { 2, 3.5, 5 }) {
            for (int i = 0; i < 10; i++) {
                double a = i * Math.PI / 5 + r;
                BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(feet.x + Math.cos(a) * r), Mth.floor(feet.y), Mth.floor(feet.z + Math.sin(a) * r));
                if (g == null || b.bb.isBad(g)) continue;
                Vec3 eye = Vec3.atBottomCenterOf(g).add(0, 1.6, 0);
                if (b.npc.level().clip(new net.minecraft.world.level.ClipContext(eye, te, net.minecraft.world.level.ClipContext.Block.COLLIDER,
                        net.minecraft.world.level.ClipContext.Fluid.NONE, b.npc)).getType() != net.minecraft.world.phys.HitResult.Type.MISS) continue;
                if (++tries > 4) return null;
                var path = b.npc.getNavigation().createPath(g, 0);
                if (path != null && path.canReach()) return Vec3.atBottomCenterOf(g);
            }
        }
        return null;
    }

    /** точка на дуге вокруг цели, в сторону от мешающего своего: открыть линию огня вплотную, не стоя у него за спиной */
    static Vec3 aside(Brain b, Vec3 goal, Vec3 blocker) {
        Vec3 me = b.npc.position();
        Vec3 from = me.subtract(goal).multiply(1, 0, 1);
        if (from.lengthSqr() < 1e-3) return null;
        from = from.normalize();
        Vec3 side = new Vec3(-from.z, 0, from.x);
        double sg = Math.signum(side.dot(me.subtract(blocker)));
        if (sg == 0) sg = b.bb.squadIdx % 2 == 0 ? 1 : -1;
        for (float ang : new float[] { 0.9f, 1.5f }) {
            Vec3 p = goal.add(from.yRot((float) (sg * ang)).scale(Math.max(2.5, Math.min(5, b.bb.dist))));
            BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(p.x), Mth.floor(goal.y), Mth.floor(p.z));
            if (g != null && !b.bb.isBad(g)) return Vec3.atBottomCenterOf(g);
        }
        return null;
    }

    /** угол «веера» для своего места в отряде: крайние заходят сильнее сбоку, центр — прямо (+ своя сторона обхода) */
    static float fan(Blackboard bb) {
        if (bb.squadSize < 2) return 20f * bb.flankSide;
        float f = (float) ((bb.squadIdx - (bb.squadSize - 1) / 2.0) * 28.0);
        return Mth.clamp(f, -70f, 70f) + 10f * bb.flankSide;
    }

    // =====================================================================================================
    /** Перестрелка на месте: держать свою дистанцию (по классу оружия), стрейфиться, вблизи — пятиться. */
    static final class Engage extends Action {
        float strafeDir = 1;
        /** манера огня; чередуются, чтобы не стоять столбом в открытую: с колена → перебежка к укрытию с огнём → с колена → шаг вбок… */
        enum Manner { KNEEL, RUN, SIDE, CREEP }
        Manner man; int manT, manLen; long noKneel = -1000, runAt = -1000;
        boolean running() { return man == Manner.RUN && !done; }
        private boolean onMove(Brain b) { return man != null && man != Manner.KNEEL && b.nav.moving(); }

        void start(Brain b) { super.start(b); man = null; next(b); }

        private void next(Brain b) {
            Blackboard bb = b.bb;
            var r = b.npc.getRandom();
            boolean heavy = b.gun.weapon == WeaponProfile.LMG || b.sniper(), first = man == null, wasStill = man == Manner.KNEEL;
            manT = 0;
            if (b.mobile() && !Wounds.leg(b.npc) && !(b.sniper()) && (wasStill || (first && !heavy && (bb.peeks > 0 || r.nextFloat() < 0.5f)))) {
                if (run(b) || side(b, bb.dist > 12 && r.nextFloat() < 0.4f)) return;
            }
            man = Manner.KNEEL;
            manLen = b.sniper() ? 80 : heavy ? 50 + r.nextInt(40) : bb.dist < 14 ? 14 + r.nextInt(14) : 26 + r.nextInt(22);
            b.nav.stop();
            TestBench.note(b.npc, "огонь с колена");
        }
        /** перебежка к укрытию (до 14 блоков), отстреливаясь */
        private boolean run(Brain b) {
            Blackboard bb = b.bb;
            if (!AiConfig.cover || bb.dist < 6 || b.now() - runAt < 40) return false;
            runAt = b.now();
            boolean creep = b.mayCreep();                                           // понемногу ближе — на одно укрытие
            if (creep) { bb.creepAt = b.now(); TestBench.note(b.npc, "подбирается ближе"); }
            CoverFinder.Spot s = CoverFinder.find(b.npc, bb.target.getEyePosition(), creep ? CoverFinder.Mode.FORWARD : CoverFinder.Mode.NEAR, 2, creep ? 9 : 14, bb, b.gun.weapon.bestRange);
            if (s == null) return false;
            bb.cover = s; bb.coverCompromised = false;
            man = Manner.RUN; manLen = 100;
            b.crouch(false); b.nav.goExact(Vec3.atBottomCenterOf(s.pos), 1.3);
            TestBench.note(b.npc, "огонь в перебежке");
            return true;
        }
        /** шаг вбок на 3–5 блоков с огнём: быстрым шагом или гуськом */
        private boolean side(Brain b, boolean creep) {
            Blackboard bb = b.bb;
            var r = b.npc.getRandom();
            Vec3 me = b.npc.position(), to = bb.target.position().subtract(me).multiply(1, 0, 1);
            if (to.lengthSqr() < 1e-3) return false;
            to = to.normalize();
            if (r.nextInt(3) == 0) strafeDir = -strafeDir;
            for (int k = 0; k < 4; k++) {
                if (k == 2) strafeDir = -strafeDir;
                Vec3 p = me.add(new Vec3(-to.z, 0, to.x).scale(strafeDir * (3 + r.nextFloat() * 2.5))).add(to.scale(r.nextFloat() * 2.5 - 1.5));
                BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(p.x), b.npc.getBlockY(), Mth.floor(p.z));
                if (g == null || bb.isBad(g) || !bb.allowed(g) || Math.abs(g.getY() - b.npc.getBlockY()) > 1) continue;
                man = creep ? Manner.CREEP : Manner.SIDE; manLen = 50;
                b.crouch(creep); b.nav.go(g, creep ? 1.0 : 1.05);
                TestBench.note(b.npc, creep ? "огонь гуськом" : "огонь шагом вбок");
                return true;
            }
            return false;
        }

        Engage() { super("перестрелка"); minTicks = 20; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (!bb.sees) return 0;
            float s = 0.45f;
            WeaponProfile w = b.gun.weapon;
            if (bb.dist >= w.minRange && bb.dist <= w.maxRange) s += 0.1f;
            if (!b.openShot()) s = 0.3f;                                        // не достать — не сидеть под огнём, а сближаться от укрытия к укрытию
            if (bb.dist < 5) s += 0.3f;                                         // вплотную — только отстреливаться
            return s;
        }
        boolean tick(Brain b) {
            Blackboard bb = b.bb;
            t++;
            WeaponProfile w = b.gun.weapon;
            boolean noShot = b.now() - b.gun.wallAt < 4;                          // видит, а выстрелить мешает угол
            if (noShot && b.sniper()) bb.postShots = 99;                         // снайпер — сменит позицию (SniperPost)
            if (noShot && b.npc.isCrouching() && !onMove(b)) { noKneel = b.now() + 60; b.crouch(false); }   // с колена не достать — привстать
            else if (b.mobile() && noShot && !b.sniper() && b.now() >= bb.assaultUntil && !onMove(b)) {
                b.crouch(false);
                if (t % 15 == 1) { Vec3 v = Actions.vantage(b, bb.target.position(), bb.target.getEyePosition()); if (v != null) b.nav.go(v, 1.15); }
            } else if (b.mobile() && b.now() - b.gun.blockedAt < 8 && bb.dist > 3) {     // свой на линии огня — шаг в сторону, а не в спину ему
                if (t % 10 == 1) {
                    Vec3 to = bb.target.position().subtract(b.npc.position()).multiply(1, 0, 1).normalize();
                    Vec3 side = b.npc.position().add(new Vec3(-to.z, 0, to.x).scale(2.5 * strafeDir));
                    BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(side.x), b.npc.getBlockY(), Mth.floor(side.z));
                    if (g == null) { strafeDir = -strafeDir; } else b.nav.go(g, 1.1);
                }
            } else if (b.mobile()) {
                if (b.now() < bb.assaultUntil && (!b.inOpen() || bb.dist < 5)) {   // штурм: вплотную — дожимать, не пятиться
                    b.crouch(false);
                    boolean wall = b.now() - b.gun.wallAt < 4;
                    if (wall && t % 15 == 1) { Vec3 v = Actions.vantage(b, bb.target.position(), bb.target.getEyePosition()); b.nav.go(v != null ? v : ring(b, bb.target.position(), 2.5), 1.2); }
                    else if (bb.dist > 3 && t % 8 == 1) b.nav.go(ring(b, bb.target.position(), 2.5), 1.2);
                    else if (bb.dist <= 2.5) { b.nav.stop(); b.npc.getMoveControl().strafe(0f, 0.3f * strafeDir); }
                } else if (bb.dist < Math.max(4, w.minRange)) {                // слишком близко — пятиться и в бок
                    b.crouch(false);
                    Vec3 away = b.npc.position().subtract(bb.target.position()).multiply(1, 0, 1).normalize();
                    Vec3 to = b.npc.position().add(away.add(away.yRot(1.57f * strafeDir).scale(0.6)).normalize().scale(5));
                    if (t % 15 == 1) b.nav.go(to, 1.1);
                } else if (bb.dist > w.bestRange * 1.4 && !b.openShot()) {                      // далеко — подходить наискось, со своего угла
                    if (t % 25 == 1) {
                        Vec3 me = b.npc.position();
                        Vec3 dir = bb.target.position().subtract(me).multiply(1, 0, 1).normalize()
                                .yRot((float) Math.toRadians(fan(bb) + ((t / 25) % 2 == 0 ? 25 : -25)));
                        b.nav.go(me.add(dir.scale(5)), 0.95);
                    }
                } else {                                                       // на своей дистанции — чередовать манеры огня (Manner)
                    manT++;
                    if (man == Manner.KNEEL) {
                        b.nav.stop(); b.crouch(bb.dist > 5 && b.now() >= noKneel);
                        if (manT >= manLen && !b.sniper()) next(b);
                    } else if (man == Manner.RUN && bb.cover != null && b.nav.reached(bb.cover.pos)) {
                        b.nav.stop(); return false;                                // добежал — дальше бой из укрытия
                    } else if (!b.nav.moving() || b.nav.stuck || manT >= manLen) {
                        if (man == Manner.RUN) bb.cover = null;
                        next(b);
                    }
                    if (man == Manner.RUN) { runFire(b); return true; }
                }
            }
            b.gun.fireAtTarget();
            if (!bb.sees && bb.lastSeen != null) {                              // скрылся — держать ствол на месте, где он пропал (до 2 с), потом поиск/обход
                b.nav.stop();
                b.npc.getLookControl().setLookAt(bb.lastSeen.x, bb.lastSeen.y + 1.4, bb.lastSeen.z, 30f, 30f);
            }
            return bb.sees || bb.lostTicks < 40;
        }
        void stop(Brain b) { b.crouch(false); }
    }

    // =====================================================================================================
    /**
     * Поиск пропавшего врага (как в The Last of Us / Tarkov): не всей толпой в одну точку, а каждый свою —
     *  1) первая точка — куда он, вероятнее всего, ушёл: последнее место + куда двигался; у членов отряда — разные стороны;
     *  2) дошёл — присел и осмотрелся в три стороны;
     *  3) дальше — соседние места, которых не видно с текущей позиции (за углом, за укрытием), до 4 точек.
     * В отряде из 3+ последний «сдерживающий» сначала остаётся на месте и держит под прицелом, где враг пропал.
     */
    static final class Search extends Action {
        Vec3 point; int look; boolean hold;
        Search() { super("поиск"); needsMove = true; minTicks = 40; ownsLook = true; }
        float score(Brain b) { return !b.bb.sees && b.bb.lostTicks > 40 && b.bb.lastSeen != null ? 0.45f : 0f; }
        void start(Brain b) {
            super.start(b); b.crouch(false); look = 0;
            Blackboard bb = b.bb;
            hold = (bb.squadSize >= 3 && bb.searchN == 0 && bb.squadIdx == bb.squadSize - 1 && bb.role == Blackboard.Role.SUPPRESSOR) || (b.sniper() && bb.searchN == 0);
            point = hold ? null : next(b);
            if (point != null) b.nav.go(point, 0.9);
            else if (!hold) b.nav.go(bb.lastSeen, 0.9);
        }
        Vec3 next(Brain b) {
            Blackboard bb = b.bb;
            var lv = b.npc.level();
            Vec3 base = bb.lastSeen;
            if (base == null) return null;
            if (bb.searchN == 0 && bb.lostTicks < 200 && b.npc.position().distanceToSqr(base) < 144
                    && CoverFinder.blocked(lv, b.npc.getEyePosition(), base.add(0, 1.2, 0), b.npc)) {   // спрятался рядом за стенкой — встать, откуда видно место
                Vec3 v = Actions.vantage(b, base, base.add(0, 1.2, 0));
                if (v != null) return v;
            }
            if (bb.searchN == 0) {                                             // куда он шёл, когда пропал
                Vec3 drift = bb.targetVel.multiply(1, 0, 1).scale(Math.min(bb.lostTicks, 60));
                if (drift.length() > 6) drift = drift.normalize().scale(6);
                base = base.add(drift);
            }
            for (int i = 0; i < 12; i++) {
                double a = bb.squadIdx * 2.4 + bb.searchN * 1.3 + i * 0.75;
                double r = (bb.searchN == 0 && bb.squadSize < 2 && i == 0) ? 0 : 2 + bb.searchN * 1.5 + (i % 3);
                BlockPos g = CoverFinder.ground(lv, Mth.floor(base.x + Math.cos(a) * r), Mth.floor(base.y), Mth.floor(base.z + Math.sin(a) * r));
                if (g == null || bb.isBad(g) || !bb.allowed(g)) continue;
                Vec3 p = Vec3.atBottomCenterOf(g);
                if (bb.searchN > 0 && !CoverFinder.blocked(lv, b.npc.getEyePosition(), p.add(0, 1.2, 0), b.npc)) continue; // и так видно отсюда
                return p;
            }
            return null;
        }
        boolean tick(Brain b) {
            Blackboard bb = b.bb;
            t++;
            if (bb.sees) return false;
            if (hold) {                                                        // прикрывает ищущих
                b.nav.stop(); b.crouch(true);
                if (bb.lastSeen != null) b.npc.getLookControl().setLookAt(bb.lastSeen.x, bb.lastSeen.y + 1.3, bb.lastSeen.z, 25f, 25f);
                if (b.sniper() && t > 240) return false;                       // снайпер не идёт искать — держит сектор, потом сменит позицию
                if (t > 70) { hold = false; b.crouch(false); bb.searchN = Math.max(1, bb.searchN); point = next(b); if (point != null) b.nav.go(point, 0.9); }
                return true;
            }
            if (point == null) return t < 60;
            if (!b.nav.moving() || b.nav.arrived(1.3)) {
                b.nav.stop();
                look++;
                b.crouch(true);
                if (look % 15 == 1) {                                          // осмотреться: туда, где видели, и по сторонам
                    Vec3 me = b.npc.getEyePosition();
                    Vec3 dir = bb.lastSeen.subtract(me).multiply(1, 0, 1);
                    if (dir.lengthSqr() < 0.5) dir = Vec3.directionFromRotation(0, b.npc.getYRot());
                    dir = dir.normalize().yRot((float) Math.toRadians((look / 15 % 3 - 1) * 75));
                    Vec3 l = me.add(dir.scale(6));
                    b.npc.getLookControl().setLookAt(l.x, l.y, l.z, 25f, 25f);
                }
                if (look > 45) {
                    b.crouch(false);
                    bb.searchN++;
                    if (bb.searchN > 4) return false;
                    point = next(b); look = 0;
                    if (point == null) return false;
                    b.nav.go(point, 0.9);
                }
            } else if (t % 10 == 0) {                                          // на ходу — смотреть вперёд, по ходу поиска
                b.npc.getLookControl().setLookAt(point.x, point.y + 1.5, point.z, 20f, 20f);
            }
            return t < 420 && !b.nav.stuck;
        }
        void stop(Brain b) { b.crouch(false); }
    }

    // =====================================================================================================
    /**
     * Свой на линии огня (Gunner.friendInLine) — шаг в сторону, противоположную от него, чтобы открыть линию.
     * Без этого отряд, наступая «колонной», полминуты не стрелял: передний закрывал задних.
     */
    static final class ClearLine extends Action {
        ClearLine() { super("шаг с линии огня"); needsMove = true; minTicks = 10; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (!bb.sees || b.gun.blocker == null || b.now() - b.gun.blockedAt > 6 || bb.reloading || bb.dist < 3) return 0;
            return 0.74f;
        }
        void start(Brain b) {
            super.start(b);
            Blackboard bb = b.bb;
            Vec3 me = b.npc.position();
            Vec3 to = bb.target.position().subtract(me).multiply(1, 0, 1).normalize();
            Vec3 side = new Vec3(-to.z, 0, to.x);
            double s = Math.signum(side.dot(me.subtract(b.gun.blocker)));             // в ту сторону, где мешающего нет
            if (s == 0) s = b.npc.getRandom().nextBoolean() ? 1 : -1;
            // ближайшая точка сбоку, откуда линия и правда чистая: ни своих, ни стены (раньше шагал наугад и снова упирался в спину)
            Vec3 aim = bb.target.getEyePosition().add(0, -0.4, 0);
            for (double d = 1.4; d < 7; d += 1.1) for (int k = 0; k < 2; k++, s = -s) {
                Vec3 p = me.add(side.scale(s * d)).add(to.scale(-0.4));
                BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(p.x), b.npc.getBlockY(), Mth.floor(p.z));
                if (g == null || bb.isBad(g) || !bb.allowed(g)) continue;
                Vec3 eye = Vec3.atBottomCenterOf(g).add(0, 1.6, 0);
                if (b.gun.friendBetween(eye, aim) != null || CoverFinder.blocked(b.npc.level(), eye, aim, b.npc)) continue;
                b.crouch(false); b.nav.goExact(Vec3.atBottomCenterOf(g), 1.25); return;
            }
            done = true;
        }
        boolean tick(Brain b) {
            if (done) return false;
            t++;
            if (b.bb.sees) b.gun.fireAtTarget();
            return t < 30 && b.nav.moving() && !b.nav.stuck;
        }
    }

    // =====================================================================================================
    /** Враг стоит на прежнем месте, а отсюда его не видно — шаг-другой туда, откуда видно; не ближе к нему, чем сейчас. */
    static final class Regain extends Action {
        long failAt = -1000; int still;
        Regain() { super("ищет обзор"); needsMove = true; minTicks = 10; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (bb.sees || !bb.stillOpen || bb.lastSeen == null || bb.lostTicks < 25 || bb.reloading || b.wounded() || bb.panic || b.now() - failAt < 60) return 0;
            return 0.6f;
        }
        void start(Brain b) {
            super.start(b); still = 0; Blackboard bb = b.bb; b.crouch(false);
            Vec3 me = b.npc.position(), eye = bb.lastSeen.add(0, 1.4, 0), best = null; double bs = 1e9, d0 = me.distanceTo(bb.lastSeen);
            for (double r = 1.5; r < 8 && best == null; r += 1.5) for (int i = 0; i < 12; i++) {
                double a = i * Math.PI / 6 + r; Vec3 p = me.add(Math.cos(a) * r, 0, Math.sin(a) * r);
                BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(p.x), b.npc.getBlockY(), Mth.floor(p.z)); if (g == null || bb.isBad(g) || !bb.allowed(g)) continue;
                Vec3 c = Vec3.atBottomCenterOf(g); double s = c.distanceTo(me) + Math.max(0, d0 - 3 - c.distanceTo(bb.lastSeen)) * 2;
                if (s < bs && !CoverFinder.blocked(b.npc.level(), c.add(0, 1.6, 0), eye, b.npc) && b.gun.friendBetween(c.add(0, 1.6, 0), eye) == null) { bs = s; best = c; }
            }
            if (best == null) { failAt = b.now(); bb.checkedAt = b.now(); bb.stillOpen = false; done = true; return; }
            b.nav.goExact(best, 1.15);
        }
        boolean tick(Brain b) {
            if (done) return false; t++; Blackboard bb = b.bb;
            if (bb.lastSeen != null) b.npc.getLookControl().setLookAt(bb.lastSeen.x, bb.lastSeen.y + 1.4, bb.lastSeen.z, 30f, 30f);
            if (bb.sees) { b.nav.stop(); return false; }
            if (b.nav.stuck) { failAt = b.now(); return false; }
            if (!b.nav.moving()) still++;                                       // дошёл — осмотреться, а не искать новую точку сразу
            return t < 80 && still < 16;
        }
    }

    // =====================================================================================================
    /** Тактическая перезарядка: врага не видно, магазин наполовину пуст — сменить сейчас, а не посреди перестрелки. */
    static final class TacticalReload extends Action {
        TacticalReload() { super("перезарядка"); minTicks = 20; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (!AiConfig.tacticalReload || bb.sees || bb.reloading || bb.lostTicks < 30 || b.now() < bb.assaultUntil || bb.panic) return 0;
            float f = b.gun.magFrac();
            if (f < 0 || f > 0.5f) return 0;
            boolean inCover = bb.cover != null && b.npc.blockPosition().closerThan(bb.cover.pos, 1.5) && !bb.coverCompromised;
            return inCover || f < 0.25f ? 0.72f : 0.5f;
        }
        void start(Brain b) {
            super.start(b);
            NpcAccess.setReload(b.npc, 50); b.bb.reloading = true;
            tuck(b); b.shout("reload");
            TestBench.reload(b.npc);
        }
        boolean tick(Brain b) { t++; if (!b.nav.moving()) b.crouch(true); return NpcAccess.reloadLeft(b.npc) > 0 && t < 80; }
        void stop(Brain b) { b.crouch(false); }
    }

    // =====================================================================================================
    /** Слишком далеко ушёл от своей территории (за границу зоны + поводок) — назад, отстреливаясь. */
    static final class ReturnToZone extends Action {
        ReturnToZone() { super("назад к своим"); needsMove = true; relocating = true; minTicks = 20; }
        float score(Brain b) {
            Zone z = b.bb.zone;
            return z != null && !z.inside(b.npc.position(), z.limit() + 1) ? 1.0f : 0f;
        }
        void start(Brain b) {
            super.start(b);
            Zone z = b.bb.zone;
            if (z == null) { done = true; return; }
            b.crouch(false);
            Vec3 to = z.clamp(b.npc.level(), b.npc.position(), Math.max(4, z.limit() - 4));
            if (to == null) to = Vec3.atBottomCenterOf(z.center);
            b.nav.go(to, 1.25);
            b.bb.cover = null;
        }
        boolean tick(Brain b) {
            if (done) return false;
            t++;
            Zone z = b.bb.zone;
            if (b.bb.sees && b.bb.dist < 24 && t % 3 == 0) b.gun.fireAtTarget();
            return z != null && t < 160 && !b.nav.stuck && !z.inside(b.npc.position(), z.limit() - 2);
        }
    }

    // =====================================================================================================
    /**
     * Лечение: ранен (здоровья меньше AiConfig.healHp %), есть аптечка, враг не видит — присесть и перевязаться
     * AiConfig.healTicks тиков. Получил урон или враг вылез вплотную — лечение сбито. Напарники в это время прикрывают огнём
     * (Perception.allyNeedsCover). Аптечек AiConfig.medkits на бой, через 5 минут без боя пополняются.
     */
    static final class Heal extends Action {
        Heal() { super("лечится"); minTicks = 10; }

        static int kits(Brain b) {
            var pd = b.npc.getPersistentData();
            if (!pd.contains("stal_med") || b.now() - pd.getLong("stal_med_t") > 6000) {
                pd.putInt("stal_med", AiConfig.medkits); pd.putLong("stal_med_t", b.now());
            }
            return pd.getInt("stal_med");
        }

        static boolean wants(Brain b) { return Wounds.bleeding(b.npc) || needKit(b); }
        /** что делать: 0 — бинт, 1 — аптечка, 2 — шина, −1 — ничего */
        static int step(Brain b) {
            return Wounds.bleeding(b.npc) ? 0 : needKit(b) ? 1 : Wounds.leg(b.npc) || Wounds.arm(b.npc) ? 2 : -1;
        }
        static boolean needKit(Brain b) {
            return b.npc.getHealth() / b.npc.getMaxHealth() * 100f < AiConfig.healHp && b.npc.getHealth() < b.npc.getMaxHealth() - 1 && kits(b) > 0;
        }

        float score(Brain b) {
            Blackboard bb = b.bb;
            int st = step(b);
            if (st < 0 || bb.reloading || b.now() - bb.lastHurtAt < 10) return 0;
            boolean inCover = bb.cover != null && b.npc.blockPosition().closerThan(bb.cover.pos, 1.5) && !bb.coverCompromised;
            if (bb.sees && !inCover) return 0;                                  // на виду не лечатся — сначала в укрытие
            if (bb.sees && bb.dist < 10) return 0;
            if (st == 2) return b.now() < bb.assaultUntil || bb.lostTicks < 40 ? 0 : inCover ? 0.73f : 0.5f;   // шина — когда поспокойнее
            return inCover ? 0.95f : (bb.lostTicks > 10 ? 0.85f : 0f);
        }

        void start(Brain b) {
            super.start(b);
            tuck(b);
            b.shout("heal");
            hp0 = b.bb.lastHurtAt; step = step(b); need = step == 0 ? 35 : step == 2 ? 45 : AiConfig.healTicks;
            Wounds.sound(b.npc);                                               // слышно, что перевязывается, — можно прижать
        }
        long hp0; int step, need;

        boolean tick(Brain b) {
            t++;
            if (b.bb.lastHurtAt != hp0 || step < 0) return false;             // попали — сбили
            if (b.nav.moving()) { t--; return true; }                          // ещё прижимается к укрытию
            b.crouch(true);
            if (b.bb.sees && b.bb.dist < 8) return false;                      // вплотную — не до бинтов
            if (t % 10 == 0 && b.npc.level() instanceof net.minecraft.server.level.ServerLevel sl)
                sl.sendParticles(net.minecraft.core.particles.ParticleTypes.HAPPY_VILLAGER, b.npc.getX(), b.npc.getY() + 1.0, b.npc.getZ(), 2, 0.25, 0.3, 0.25, 0);
            if (t >= need && step != 1) {
                if (step == 0) Wounds.bandage(b.npc); else Wounds.splint(b.npc);
                TestBench.note(b.npc, step == 0 ? "перевязался" : "наложил шину");
                return false;
            }
            if (t >= need) {
                var pd = b.npc.getPersistentData();
                pd.putInt("stal_med", Math.max(0, kits(b) - 1)); pd.putLong("stal_med_t", b.now());
                b.npc.heal(AiConfig.healAmount);
                TestBench.heal(b.npc);
                b.npc.level().playSound(null, b.npc.blockPosition(), net.minecraft.sounds.SoundEvents.ARMOR_EQUIP_LEATHER,
                        net.minecraft.sounds.SoundSource.HOSTILE, 0.8f, 0.8f);
                return false;
            }
            return true;
        }

        void stop(Brain b) { b.crouch(false); }
    }

    // =====================================================================================================
    /**
     * Штурм помещения. Враг засел в комнате/бункере/сарае (Room.enclosed) и его не видно — не пасти выход, а заходить:
     *  1) STACK — по маршруту до входа и встать у проёма снаружи (второй номер — на пару шагов дальше);
     *  2) THROW — закинуть внутрь светошумовую (шанс AiConfig.breachFlash, или если Ф-1 заденет себя) или Ф-1:
     *     траектория считается так же, как для обычного броска — через дверь/окно; если кто-то из отряда уже бросил,
     *     ждать его взрыва;
     *  3) WAIT — присесть у проёма и отвернуться, пока не рванёт;
     *  4) PUSH — сразу после взрыва бегом внутрь к последнему месту врага. Увидели врага — перестрелка (Engage) вплотную.
     * Гранат нет или бросить некуда — заходят сразу.
     */
    static final class Breach extends Action {
        enum Ph { STACK, THROW, WAIT, PUSH }
        Ph ph;
        Vec3 goal, stack, entry, corner;
        GrenadeSolver.Throw plan;
        boolean flash, cornerDone;
        long waitUntil, lastAt = -1000;
        Vec3 lastGoal, hide, vant, lastTo;
        int k, bestAt, vantFail, nextVant;
        double bestD;

        Breach() { super("штурм помещения"); needsMove = true; relocating = true; minTicks = 40; ownsLook = true; }

        float score(Brain b) {
            Blackboard bb = b.bb;
            if (bb.target == null || !bb.target.isAlive()) return 0;
            // уже зашли — доводим до конца: ни укрытия, ни отход, ни «перестрелка на дистанции»
            boolean pinned = bb.suppression > 0.8f && b.npc.getHealth() < b.npc.getMaxHealth() * 0.5f && bb.dist > 8; // ранен и прижат огнём — не лезть грудью
            boolean hold = (b.wounded() || b.sniper()) && bb.dist > 4;              // ранен или снайпер — не лезть (в упор — отбиваться)
            if (b.inOpen()) return 0;                                              // враг на открытом месте и на виду — не бежать на него, стрелять
            if (b.now() < bb.assaultUntil && b.npc.distanceTo(bb.target) < 26 && !bb.lowHp && !pinned && !hold && b.mobile()) return 1.2f;
            if (b.sniper()) return 0;
            if (!AiConfig.breach || !bb.targetEnclosed || bb.sees || bb.lastSeen == null || bb.reloading) return 0;
            if (bb.lowHp || Heal.wants(b)) return 0;
            if (b.npc.position().distanceToSqr(bb.lastSeen) > 40 * 40) return 0;
            if (bb.zone != null && !bb.zone.inside(bb.lastSeen, bb.zone.limit() + 2)) return 0;   // помещение за своей территорией
            if (b.npc.position().distanceToSqr(bb.lastSeen) < 9) return 0;          // уже на месте — дальше поиск
            if (lastGoal != null && lastGoal.distanceToSqr(bb.lastSeen) < 9 && b.now() - lastAt < 300) return 0; // это место уже штурмовали
            return 0.8f;
        }

        void start(Brain b) {
            super.start(b);
            plan = null; k = 0; corner = null; cornerDone = false; hide = null; vant = null; lastTo = null; bestD = 1e9; bestAt = 0; vantFail = 0; nextVant = 0;
            if (b.now() < b.bb.assaultUntil) { goal = b.bb.target.position(); ph = Ph.PUSH; return; }  // продолжение штурма
            goal = b.bb.lastSeen; lastGoal = goal; lastAt = b.now();
            var path = b.npc.getNavigation().createPath(BlockPos.containing(goal), 1);
            if (path == null || path.getNodeCount() == 0) { done = true; return; }
            int n = Math.min(path.getNodeCount(), 64), entryIdx = n - 1;
            for (int i = 0; i < n; i++) {                                     // первая точка маршрута уже «внутри» — это вход
                if (Room.enclosed(b.npc.level(), Vec3.atBottomCenterOf(path.getNodePos(i)), b.npc)) { entryIdx = i; break; }
            }
            int si = Math.max(0, entryIdx - 2 - b.bb.squadIdx * 2);
            stack = Vec3.atBottomCenterOf(path.getNodePos(si));
            entry = Vec3.atBottomCenterOf(path.getNodePos(entryIdx));
            ph = entryIdx <= 1 ? Ph.THROW : Ph.STACK;                          // уже у входа
            b.crouch(false);
        }

        boolean tick(Brain b) {
            if (done) return false;
            Blackboard bb = b.bb;
            t++;
            if (bb.target == null || !bb.target.isAlive()) return false;
            long now = b.now();
            if (bb.sees && ph != Ph.PUSH) { plan = null; push(b); }            // контакт до броска — сразу в бой, без пауз
            switch (ph) {
                case STACK -> {
                    boolean near = b.npc.position().distanceToSqr(stack) < 2.5 || (entry != null && b.npc.position().distanceToSqr(entry) < 25);
                    if (near || t > 200) { ph = Ph.THROW; b.nav.stop(); k = 0; }
                    else if (t % 8 == 1) b.nav.go(stack, 1.3);
                    if (b.nav.stuck) { ph = Ph.THROW; k = 0; }
                }
                case THROW -> {
                    long sq = Intel.breachBlast(b.npc);
                    if (k == 0 && sq > 0) { ph = Ph.WAIT; waitUntil = sq; break; }      // напарник уже кинул — заходим по его взрыву
                    if (k == 0) {
                        plan = choose(b);
                        if (plan == null) { push(b); break; }
                        b.throwTill = now + 14;
                    }
                    k++;
                    Vec3 look = b.npc.getEyePosition().add(plan.velocity().normalize().scale(5));
                    b.npc.getLookControl().setLookAt(look.x, look.y, look.z, 40f, 40f);
                    if (k == 7) {
                        b.npc.swing(InteractionHand.OFF_HAND);
                        GrenadeEntity g = flash ? new FlashEntity(b.npc.level(), b.npc) : new GrenadeEntity(b.npc.level(), b.npc);
                        g.setPos(plan.from().x, plan.from().y, plan.from().z);
                        g.setDeltaMovement(plan.velocity());
                        g.cook(flash ? 12 : 20);                                  // выдержал в руке — рванёт почти сразу, не успеет выкинуть
                        b.npc.level().addFreshEntity(g);
                        if (flash) bb.flashbangs--; else bb.grenades--;
                        TestBench.grenade(b.npc);
                        // светошумовую — заходить в момент хлопка (пока ослеплён); после Ф-1 — через 2 тика
                        waitUntil = now + g.fuseLeft() + (flash ? 0 : 2);
                        Intel.breachThrown(b.npc, now + g.fuseLeft());
                        b.shout(flash ? "flash" : "frag_in");
                        ph = Ph.WAIT;
                    }
                }
                case WAIT -> {
                    b.nav.stop();
                    if (entry != null) {                                      // отвернуться от проёма (вспышка, осколки)
                        Vec3 away = b.npc.getEyePosition().add(b.npc.getEyePosition().subtract(entry).multiply(1, 0, 1).normalize().scale(4));
                        b.npc.getLookControl().setLookAt(away.x, away.y, away.z, 30f, 30f);
                    }
                    if (now >= waitUntil) push(b);
                }
                case PUSH -> {
                    bb.assaultUntil = Math.max(bb.assaultUntil, now + (bb.sees ? 100 : 60)); // пока видим/ищем — штурм идёт
                    if (bb.reloading && bb.sees && bb.dist < 12) {                // магазин пуст в упор — за ближайший угол, не стоять столбом
                        if (hide == null && t % 10 == 1) {
                            CoverFinder.Spot s = CoverFinder.find(b.npc, bb.target.getEyePosition(), CoverFinder.Mode.NEAR, 1, 4, bb, 4);
                            hide = s == null ? null : Vec3.atBottomCenterOf(s.pos);
                            if (hide != null) b.nav.go(hide, 1.3);
                        }
                        b.crouch(true);
                        break;
                    }
                    if (hide != null) { hide = null; b.crouch(false); }
                    if (bb.dist < bestD - 0.5) { bestD = bb.dist; bestAt = t; }  // ближе ли становимся
                    if (b.inOpen()) { bb.assaultUntil = 0; b.nav.stop(); return false; }   // выбежал на открытое — огонь с места
                    if (bb.sees) {
                        if (now - b.gun.wallAt >= 4) vant = null;
                        vantFail = 0;
                        // контакт: стрелять на ходу и дожимать вплотную, не останавливаясь в проёме
                        b.npc.getLookControl().setLookAt(bb.target, 40f, 40f);
                        b.gun.fireAtTarget();
                        goal = bb.target.position();
                        boolean inDoor = entry != null && b.npc.position().distanceToSqr(entry) < 2.5;
                        boolean wall = now - b.gun.wallAt < 4;                       // видит голову из-за угла, а выстрелить нельзя — сместиться
                        if (wall && t >= nextVant) { nextVant = t + 15; vant = vantage(b); }
                        boolean ff = now - b.gun.blockedAt < 4 && b.gun.blocker != null;  // свой между нами и им — обойти по дуге в другую сторону
                        if (wall && vant != null) { if (t % 6 == 1) b.nav.go(vant, 1.25); }
                        else if (ff) { if (t % 6 == 1) { Vec3 a2 = aside(b, goal, b.gun.blocker); if (a2 != null) b.nav.go(a2, 1.25); } }
                        else if (bb.dist > 3 || inDoor || wall) { if (t % 6 == 1) b.nav.go(cornerDone || corner == null ? ring(b, goal, 2.5) : corner, 1.25); }
                        else b.nav.stop();                                        // вплотную — встать и стрелять
                    } else {
                        // за углом в паре шагов — идти прямо на него (ствол уже наведён, Brain держит взгляд), иначе к месту, где видели
                        goal = bb.dist < 8 ? bb.target.position() : (bb.lastSeen != null ? bb.lastSeen : goal);
                        Vec3 to = goal;
                        // прошли проём — сначала в свой угол комнаты (первый — в одну сторону, второй — в другую), потом к цели
                        if (corner == null && entry != null && b.npc.position().distanceToSqr(entry) < 2.5) corner = cornerPoint(b);
                        if (corner != null && !cornerDone) {
                            if (b.npc.position().distanceToSqr(corner) < 2) cornerDone = true; else to = corner;
                        }
                        // спрятался за стенкой/углом: дошли до места, упёрлись или 1,5 с не приближаемся — встать туда, откуда его видно
                        boolean arrived = b.npc.position().distanceToSqr(to) < 4;
                        boolean noProgress = t - bestAt > 30;
                        if (vant != null && b.npc.position().distanceToSqr(vant) < 2.5) { vant = null; bestAt = t; bestD = bb.dist; } // дошли, а не видно — искать ещё
                        if (vant == null && (cornerDone || corner == null) && (arrived || noProgress || b.nav.stuck) && t >= nextVant) {
                            nextVant = t + 15;
                            vant = bb.dist < 12 ? vantage(b) : null;
                            if (vant == null) vantFail++; else { vantFail = 0; bestAt = t; }
                        }
                        if (vant != null) to = vant;
                        if (t % 6 == 1 && (lastTo == null || lastTo.distanceToSqr(to) > 1 || !b.nav.moving())) { b.nav.go(to, 1.3); lastTo = to; }
                        boolean gone = bb.dist > 10 || bb.lostTicks > 100;           // ушёл далеко или пропал надолго
                        // негде встать, чтобы его увидеть, или ушёл — штурм окончен, дальше поиск/гранаты, а не стоять у стенки
                        if ((cornerDone || corner == null) && vant == null && ((gone && arrived) || vantFail >= 3)) { bb.assaultUntil = 0; return false; }
                        if (b.nav.stuck) {
                            if (gone) { bb.assaultUntil = 0; return false; }
                            corner = null; cornerDone = true; vant = null;               // в угол не пройти — сразу на него
                        }
                    }
                }
            }
            return t < 500;
        }

        /**
         * Точка, откуда враг виден: кольца 2 / 3,5 / 5 блоков вокруг него, сначала дешёвая проверка луча до его глаз,
         * потом (не больше 4 раз) — можно ли туда дойти.
         */
        private Vec3 vantage(Brain b) { var t = b.bb.target; return t == null ? null : Actions.vantage(b, t.position(), t.getEyePosition()); }

        /** точка «доминирования» — угол комнаты сбоку от входа: шагов 2–3 вглубь и в сторону (номер в отряде решает куда) */
        private Vec3 cornerPoint(Brain b) {
            Vec3 in = goal.subtract(entry).multiply(1, 0, 1);
            if (in.lengthSqr() < 1e-3) return null;
            in = in.normalize();
            Vec3 side = new Vec3(-in.z, 0, in.x).scale(b.bb.squadIdx % 2 == 0 ? 1 : -1);
            for (double s : new double[] { 2.5, 1.5 }) {
                Vec3 p = entry.add(in.scale(2.5)).add(side.scale(s));
                BlockPos g = CoverFinder.ground(b.npc.level(), Mth.floor(p.x), Mth.floor(entry.y), Mth.floor(p.z));
                if (g != null) return Vec3.atBottomCenterOf(g);
            }
            return null;
        }

        private void push(Brain b) {
            ph = Ph.PUSH; b.crouch(false); b.shout("breach");
            b.bb.assaultUntil = b.now() + 200;
            b.nav.go(entry != null ? entry : goal, 1.3);
        }

        /** что и как бросить: светошумовую (шанс или если Ф-1 заденет нас самих) либо Ф-1; цель — где видели врага, иначе вглубь за вход */
        private GrenadeSolver.Throw choose(Brain b) {
            Blackboard bb = b.bb;
            if (!AiConfig.grenades) return null;
            double blast = AiConfig.grenadePower * 2 + 1;
            boolean fragOk = bb.grenades > 0, flashOk = bb.flashbangs > 0;
            boolean preferFlash = flashOk && (!fragOk || b.npc.getRandom().nextFloat() < AiConfig.breachFlash);
            Vec3 deeper = entry == null ? goal : entry.add(goal.subtract(entry).multiply(1, 0, 1).normalize().scale(2.5));
            for (int pass = 0; pass < 2; pass++) {
                boolean f = pass == 0 ? preferFlash : !preferFlash;
                if (f ? !flashOk : !fragOk) continue;
                for (Vec3 aim : new Vec3[] { goal, deeper }) {
                    GrenadeSolver.Throw p = f ? GrenadeSolver.solve(b.npc, aim, 3.5, 0) : GrenadeSolver.solve(b.npc, aim, blast + 2, blast + 1.5);
                    if (p != null) { flash = f; return p; }
                }
            }
            return null;
        }

        void stop(Brain b) { b.crouch(false); }
    }

    // =====================================================================================================
    /**
     * Снайпер: не подпускает близко и не сидит на одном месте. Ищет позицию в 4–14 блоках от себя, повыше,
     * с прямой видимостью на врага и на своей дистанции (0,6…0,9 от дальности оружия); после 3 выстрелов — меняет.
     */
    static final class SniperPost extends Action {
        Vec3 post;
        SniperPost() { super("снайперская позиция"); needsMove = true; relocating = true; minTicks = 30; }

        float score(Brain b) {
            Blackboard bb = b.bb;
            if (b.gun.weapon != WeaponProfile.SNIPER || bb.target == null || b.now() < bb.assaultUntil || bb.lowHp || bb.reloading || b.wounded()) return 0;
            if (b.now() - bb.postSearchAt < 80) return 0;
            // враг уже в упор или прижал огнём — не бегать по открытому, отстреливаться (Engage/укрытие)
            return bb.postShots >= 5 || (bb.post == null && !bb.sees) ? 0.68f : 0f;   // близко подошли — отходит KeepAway
        }

        void start(Brain b) {
            super.start(b);
            Blackboard bb = b.bb;
            bb.postSearchAt = b.now();
            post = find(b);
            if (post == null) { done = true; return; }
            bb.post = post; bb.postShots = 0;
            b.crouch(false);
            b.nav.go(post, 1.3);
        }

        boolean tick(Brain b) {
            if (done) return false;
            t++;
            if (b.npc.position().distanceToSqr(post) < 2.25) { b.nav.stop(); b.crouch(true);
                if (b.bb.target != null && CoverFinder.blocked(b.npc.level(), post.add(0, 0.9, 0), b.bb.target.getEyePosition(), b.npc)) { b.bb.cover = new CoverFinder.Spot(BlockPos.containing(post), null, b.bb.target.getEyePosition()); b.bb.coverCompromised = false; }
                return false; }
            return t < 220 && !b.nav.stuck;
        }

        private Vec3 find(Brain b) {
            Blackboard bb = b.bb;
            Vec3 te = bb.target.getEyePosition();
            WeaponProfile w = b.gun.weapon;
            var r = b.npc.getRandom();
            Vec3 best = null; double bestS = -1e9; int paths = 0;
            java.util.List<Object[]> cands = new java.util.ArrayList<>();
            for (int i = 0; i < 28; i++) {
                double a = r.nextDouble() * Math.PI * 2, d = 4 + r.nextDouble() * 10;
                int x = Mth.floor(b.npc.getX() + Math.cos(a) * d), z = Mth.floor(b.npc.getZ() + Math.sin(a) * d);
                for (int dy : new int[] { 7, 4, 1 }) {
                    BlockPos g = CoverFinder.ground(b.npc.level(), x, b.npc.getBlockY() + dy, z);
                    if (g == null || bb.isBad(g) || !bb.allowed(g)) continue;
                    Vec3 eye = Vec3.atBottomCenterOf(g).add(0, 1.6, 0);
                    double dt = eye.distanceTo(te);
                    if (dt < Math.max(AiConfig.sniperDist, w.bestRange * 0.6) || dt > w.maxRange * 0.9) continue;
                    if (b.npc.level().clip(new net.minecraft.world.level.ClipContext(eye, te, net.minecraft.world.level.ClipContext.Block.COLLIDER,
                            net.minecraft.world.level.ClipContext.Fluid.NONE, b.npc)).getType() != net.minecraft.world.phys.HitResult.Type.MISS) continue;
                    double s = (g.getY() - b.npc.getY()) * 1.0 - Math.abs(dt - w.bestRange) * 0.08 - d * 0.05;
                    if (CoverFinder.blocked(b.npc.level(), eye.add(0, -0.7, 0), te, b.npc)) s += 4;                // есть за чем спрятаться между выстрелами
                    if (bb.post != null && bb.post.distanceToSqr(Vec3.atBottomCenterOf(g)) < 9) s -= 5;   // не на ту же точку
                    cands.add(new Object[] { s, g });
                    break;
                }
            }
            cands.sort((p, q) -> Double.compare((double) q[0], (double) p[0]));
            for (Object[] c : cands) {
                if (++paths > 3) break;
                BlockPos g = (BlockPos) c[1];
                var path = b.npc.getNavigation().createPath(g, 0);
                if (path != null && path.canReach()) return Vec3.atBottomCenterOf(g);
            }
            return null;
        }
    }

    // =====================================================================================================
    /**
     * Снайпер держит дистанцию (AiConfig.sniperDist): враг подошёл ближе — сорваться и отойти на новую точку подальше,
     * лучше за укрытие, откуда его видно; добежал — снова стрелять. В упор (< 6 блоков, на виду) бежать поздно — отстреливается.
     */
    static final class KeepAway extends Action {
        Vec3 spot; long nextAt;
        KeepAway() { super("держит дистанцию"); needsMove = true; relocating = true; minTicks = 20; }
        static double near(Brain b) {
            Blackboard bb = b.bb;
            return bb.sees || bb.lastSeen == null ? bb.dist : Math.sqrt(b.npc.distanceToSqr(bb.lastSeen));
        }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (!b.sniper() || bb.target == null || b.now() < nextAt || Wounds.leg(b.npc)) return 0;
            double d = near(b);
            if (d > AiConfig.sniperDist - 3 || (bb.sees && d < 6) || (!bb.sees && bb.lostTicks > 400)) return 0;
            return 0.93f;
        }
        void start(Brain b) {
            super.start(b);
            Blackboard bb = b.bb;
            spot = find(b, near(b));
            if (spot == null) { nextAt = b.now() + 60; done = true; return; }          // прижат к краю — отстреливаться с места
            bb.cover = null; bb.post = spot; bb.postShots = 0;
            b.crouch(false); b.nav.go(spot, 1.4);
            TestBench.note(b.npc, "отошёл на дистанцию");
        }
        boolean tick(Brain b) {
            if (done) return false;
            t++;
            if (b.npc.position().distanceToSqr(spot) < 2.5 || b.nav.stuck || t > 160) {
                b.nav.stop(); nextAt = b.now() + 50;                                   // хотя бы 2,5 с стреляет, потом снова может отойти
                return false;
            }
            return true;
        }
        private static Vec3 find(Brain b, double cur) {
            Blackboard bb = b.bb;
            Vec3 foe = bb.sees || bb.lastSeen == null ? bb.target.position() : bb.lastSeen, me = b.npc.position(), eye = foe.add(0, 1.6, 0);
            Vec3 away = me.subtract(foe).multiply(1, 0, 1);
            if (away.lengthSqr() < 1e-3) return null;
            away = away.normalize();
            var r = b.npc.getRandom();
            var lv = b.npc.level();
            java.util.List<Object[]> c = new java.util.ArrayList<>();
            for (int i = 0; i < 30; i++) {
                Vec3 p = me.add(away.yRot((r.nextFloat() - 0.5f) * 3.2f).scale(7 + r.nextDouble() * 14));
                BlockPos g = CoverFinder.ground(lv, Mth.floor(p.x), b.npc.getBlockY(), Mth.floor(p.z));
                if (g == null || bb.isBad(g) || !bb.allowed(g)) continue;
                Vec3 q = Vec3.atBottomCenterOf(g);
                double dt = q.distanceTo(foe);
                if (dt < cur + 4) continue;
                boolean sees = !CoverFinder.blocked(lv, q.add(0, 1.6, 0), eye, b.npc), hides = CoverFinder.blocked(lv, q.add(0, 0.9, 0), eye, b.npc);
                c.add(new Object[] { Math.min(dt, AiConfig.sniperDist + 14) + (sees ? 6 : 0) + (sees && hides ? 5 : hides ? 2 : 0) - q.distanceTo(me) * 0.25, g });
            }
            c.sort((x, y) -> Double.compare((double) y[0], (double) x[0]));
            for (int i = 0; i < Math.min(4, c.size()); i++) {
                BlockPos g = (BlockPos) c.get(i)[1];
                var path = b.npc.getNavigation().createPath(g, 0);
                if (path != null && path.canReach()) return Vec3.atBottomCenterOf(g);
            }
            return null;
        }
    }

    // =====================================================================================================
    /** Паника (трус/новичок при развале отряда): бежать прочь от врага, не стреляя, пока не отпустит. */
    static final class Flee extends Action {
        Vec3 hide; long seekAt;
        void start(Brain b) { super.start(b); hide = null; seekAt = 0; }
        void stop(Brain b) { b.crouch(false); }
        Flee() { super("паника"); needsMove = true; relocating = true; minTicks = 40; }
        float score(Brain b) { return b.bb.panic && b.bb.target != null ? 1.3f : 0f; }
        boolean tick(Brain b) {
            t++;
            Blackboard bb = b.bb;
            if (!bb.panic || bb.target == null) return false;
            if (hide != null && !b.nav.moving()) {
                if (b.nav.at(hide, 1.7) && !(bb.sees && bb.dist < 12) && b.now() - bb.lastHurtAt > 15) { b.crouch(true); return true; }   // забился за укрытие, дрожит
                hide = null;
            }
            if (b.nav.stuck) hide = null;
            b.crouch(false);
            if (hide == null && b.now() >= seekAt) {
                seekAt = b.now() + 25;
                CoverFinder.Spot s = CoverFinder.find(b.npc, bb.target.getEyePosition(), CoverFinder.Mode.AWAY, 3, 18, bb, 40);
                if (s != null) { hide = Vec3.atBottomCenterOf(s.pos); b.nav.goExact(hide, 1.45); return true; }
            }
            if (hide == null && (!b.nav.moving() || t % 40 == 1)) {
                Vec3 away = b.npc.position().subtract(bb.target.position()).multiply(1, 0, 1);
                if (away.lengthSqr() < 1e-3) away = new Vec3(1, 0, 0);
                away = away.normalize().yRot((float) ((b.npc.getRandom().nextFloat() - 0.5f) * 1.2f));
                b.nav.go(b.npc.position().add(away.scale(10)), 1.45);
            }
            return true;
        }
    }

    // =====================================================================================================
    /**
     * Отход перекатами при низкой морали: отряд по очереди — одни перебегают назад к укрытию подальше от врага,
     * другие в это время прикрывают огнём, потом меняются (смена каждые 2,5 с, по номеру в отряде).
     */
    static final class Retreat extends Action {
        Vec3 spot; long phase = -1;
        Retreat() { super("отход перекатами"); needsMove = true; minTicks = 40; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (!AiConfig.morale || bb.morale >= 0.4f || bb.persona == Persona.FANATIC || bb.target == null) return 0;
            if (b.now() < bb.assaultUntil && bb.dist < 6) return 0;             // вплотную уже не отойти — отбиваться
            if (AiConfig.hard() && Heal.wants(b) && !bb.sees && bb.lostTicks > 20) return 0.6f;   // оторвался — сначала перевязаться, потом дальше
            return 0.9f;
        }
        void start(Brain b) { super.start(b); spot = null; phase = -1; b.shout("retreat"); }
        boolean tick(Brain b) {
            t++;
            Blackboard bb = b.bb;
            if (bb.target == null || bb.morale >= 0.5f) return false;
            boolean moving = ((bb.squadIdx + b.now() / 50) % 2 == 0) || bb.allies == 0 || !bb.sees;   // прикрывать вслепую — стоять без дела
            if (spot != null && moving && phase != b.now() / 50 && !b.nav.moving()) spot = null;                   // новая смена — следующий рубеж
            if (moving && phase == b.now() / 50 && (!b.nav.moving() || b.nav.stuck) && bb.sees) moving = false;   // добежал в свою смену — с колена прикрывает остальных
            if (moving) {
                b.relocatingNow = true;
                if (phase != b.now() / 50 && (spot == null || b.npc.position().distanceToSqr(spot) < 2.25)) {
                    phase = b.now() / 50;
                    CoverFinder.Spot s = CoverFinder.find(b.npc, bb.target.getEyePosition(), CoverFinder.Mode.AWAY, 4, 12, bb, b.gun.weapon.bestRange);
                    spot = s != null ? Vec3.atBottomCenterOf(s.pos) : null;
                    if (spot == null) {                                       // укрытия нет — просто назад
                        Vec3 away = b.npc.position().subtract(bb.target.position()).multiply(1, 0, 1);
                        if (away.lengthSqr() > 1e-3) spot = b.npc.position().add(away.normalize().scale(7));
                    }
                    if (spot != null) { b.crouch(false); b.nav.goExact(spot, 1.35); }
                }
            } else {                                                          // прикрывает отходящих
                b.relocatingNow = false;
                b.nav.stop(); b.crouch(true);
                if (bb.sees) b.gun.fireAtTarget(); else b.gun.fireSuppressive();
            }
            return t < 400;
        }
        void stop(Brain b) { b.crouch(false); b.relocatingNow = false; }
    }

    // =====================================================================================================
    /** Помощь раненому: у товарища по отряду меньше половины здоровья — подбежать, присесть и перевязать своей аптечкой. */
    static final class Medic extends Action {
        ru.tvink.stalnpc.NpcEntity patient;
        float hp0;
        int work;
        Medic() { super("помощь раненому"); needsMove = true; relocating = true; minTicks = 30; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (bb.lowHp || bb.panic || bb.reloading || Heal.kits(b) <= 0 || (bb.sees && bb.dist < 10)) return 0;
            if (bb.sees && bb.dist < 30) return 0;        // под прицелом через открытое — сначала дым или подавить
            if (b.now() < bb.assaultUntil) return 0;
            if (bb.persona == Persona.COWARD && bb.sees) return 0;
            return find(b) != null ? 0.78f : 0f;
        }
        private ru.tvink.stalnpc.NpcEntity find(Brain b) {
            String sq = NpcAccess.squad(b.npc);
            if (sq.isEmpty()) return null;
            for (ru.tvink.stalnpc.NpcEntity m : ZoneData.members(b.npc.level(), sq, b.npc.position(), 14)) {
                if (m == b.npc || !m.isAlive() || m.getHealth() / m.getMaxHealth() >= 0.5f) continue;
                Brain mb = Brain.of(m);
                if (mb != null && (mb.isHealing() || mb.current instanceof Medic)) continue;
                Long taken = CLAIM.get(m.getId());                               // к нему уже бежит другой — не толпиться вдвоём
                if (taken != null && taken != b.npc.getId() && b.npc.level().getEntity(taken.intValue()) instanceof ru.tvink.stalnpc.NpcEntity o
                        && Brain.of(o) != null && Brain.of(o).current instanceof Medic) continue;
                return m;
            }
            return null;
        }
        static final java.util.Map<Integer, Long> CLAIM = new java.util.HashMap<>();
        void start(Brain b) { super.start(b); patient = find(b); work = 0; hp0 = b.npc.getHealth(); if (patient != null) { CLAIM.put(patient.getId(), (long) b.npc.getId()); b.crouch(false); b.nav.go(patient.position(), 1.35); b.shout("medic"); } }
        boolean tick(Brain b) {
            if (patient == null || !patient.isAlive()) return false;
            t++;
            if (b.npc.getHealth() < hp0 - 0.01f) return false;                 // самого задело — не до того
            if (b.npc.distanceToSqr(patient) > 3.2) {
                if (t % 10 == 1) b.nav.go(patient.position(), 1.35);
                return t < 200 && !b.nav.stuck;
            }
            b.nav.stop(); b.crouch(true);
            b.npc.getLookControl().setLookAt(patient, 30f, 30f);
            if (++work % 10 == 0 && b.npc.level() instanceof net.minecraft.server.level.ServerLevel sl)
                sl.sendParticles(net.minecraft.core.particles.ParticleTypes.HAPPY_VILLAGER, patient.getX(), patient.getY() + 1, patient.getZ(), 2, 0.3, 0.3, 0.3, 0);
            if (work >= 50) {
                patient.heal(AiConfig.healAmount);
                TestBench.heal(b.npc);
                var pd = b.npc.getPersistentData();
                pd.putInt("stal_med", Math.max(0, Heal.kits(b) - 1)); pd.putLong("stal_med_t", b.now());
                return false;
            }
            return true;
        }
        void stop(Brain b) { b.crouch(false); }
    }

    // =====================================================================================================
    /**
     * Засада (ветераны и осторожные): враг пропал из виду — не идти искать, а сесть за ближайшее укрытие,
     * навести ствол туда, откуда он выйдет, и ждать до 8 с. Показался — огонь сразу (без задержки реакции).
     * Один раз на каждое исчезновение врага.
     */
    static final class Ambush extends Action {
        Ambush() { super("засада"); needsMove = true; minTicks = 40; ownsLook = true; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (!bb.persona.ambush || bb.sees || bb.lastSeen == null || bb.lostTicks < 30 || bb.lostTicks > 300) return 0;
            if (bb.ambushDone || bb.targetEnclosed || b.now() < bb.assaultUntil || bb.lowHp || bb.panic) return 0;
            if (b.npc.position().distanceToSqr(bb.lastSeen) > 30 * 30) return 0;
            return 0.66f;
        }
        void start(Brain b) {
            super.start(b);
            Blackboard bb = b.bb;
            bb.ambushDone = true; bb.ambushReady = true;
            CoverFinder.Spot s = CoverFinder.find(b.npc, bb.lastSeen.add(0, 1.5, 0), CoverFinder.Mode.NEAR, 1, 6, bb, Math.max(6, bb.dist));
            if (s != null) { bb.cover = s; b.nav.goExact(Vec3.atBottomCenterOf(s.pos), 1.15); } else b.nav.stop();
            b.shout("ambush");
        }
        boolean tick(Brain b) {
            t++;
            Blackboard bb = b.bb;
            if (bb.lastSeen != null) b.npc.getLookControl().setLookAt(bb.lastSeen.x, bb.lastSeen.y + 1.4, bb.lastSeen.z, 30f, 30f);
            if (!b.nav.moving()) b.crouch(true);
            if (bb.sees) { b.gun.fireAtTarget(); return false; }             // вышел — получай (дальше бой из укрытия)
            return t < 160;
        }
        void stop(Brain b) { b.crouch(false); b.bb.ambushReady = false; }
    }

}
