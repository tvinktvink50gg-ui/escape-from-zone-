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
        return List.of(new Surrender(), new Evade(), new ThrowGrenade(), new TakeCover(), new CoverFight(),
                new Flank(), new Suppress(), new Advance(), new Engage(), new Search());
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
            if (!AiConfig.grenades || bb.grenades <= 0 || b.now() < bb.grenadeReadyAt || bb.lastSeen == null) return 0;
            double d = Math.sqrt(b.npc.distanceToSqr(bb.lastSeen));
            if (d < AiConfig.grenadeMinDist || d > AiConfig.grenadeMaxDist) return 0;
            float s = 0;
            if (bb.targetInCover) s += 0.6f;                                  // выкурить из-за укрытия
            if (bb.enemies >= 2) s += 0.35f;                                  // врагов кучка
            s += bb.grenadeUrge * 0.6f;                                        // провокации/команды из чата
            if (bb.sees && bb.enemies < 2 && bb.grenadeUrge < 0.3f) s *= 0.3f; // видим одиночку — проще застрелить
            return Math.min(0.9f, s);
        }
        void start(Brain b) {
            super.start(b);
            plan = GrenadeSolver.solve(b.npc, b.bb.lastSeen);
            b.bb.grenadeReadyAt = b.now() + (plan == null ? 60 : (long) (AiConfig.grenadeCooldown * 20)); // нет безопасного броска — попробуем позже
            if (plan != null) { b.nav.stop(); b.crouch(false); }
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
                b.npc.level().addFreshEntity(g);
                b.bb.grenades--; b.bb.grenadeUrge = 0;
                b.shout("grenade");
            }
            return t < 16;
        }
    }

    // =====================================================================================================
    /** Перебежка в укрытие: под огнём, перезарядка, мало здоровья, нас обошли или просто пора сменить позицию. */
    static final class TakeCover extends Action {
        TakeCover() { super("в укрытие"); needsMove = true; relocating = true; minTicks = 20; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (!AiConfig.cover) return 0;
            if (bb.cover == null && b.now() - bb.coverSearchAt < 30) return 0;   // только что искали — не нашли
            boolean inCover = bb.cover != null && b.npc.blockPosition().closerThan(bb.cover.pos, 1.5) && !bb.coverCompromised;
            if (inCover) return 0;
            float s = bb.suppression * 0.6f;
            if (bb.reloading) s += 0.5f;
            if (bb.lowHp) s += 0.45f;
            if (b.now() - bb.lastHurtAt < 40) s += 0.25f;
            if (bb.coverCompromised) s += 0.5f;
            if (bb.sees && bb.dist > 8 && bb.cover == null) s += 0.3f;          // в открытую стоять не стоит
            if (bb.aggression > 0.5f) s *= 0.6f;                               // разозлили — меньше прячется
            if (bb.dist < 4) s *= 0.3f;                                        // вплотную бегать бесполезно — отстреливаться
            return Math.min(0.9f, s);
        }
        void start(Brain b) {
            super.start(b);
            Blackboard bb = b.bb;
            bb.coverSearchAt = b.now();
            Vec3 threat = bb.target != null ? bb.target.getEyePosition() : bb.lastSeen;
            CoverFinder.Mode mode = bb.lowHp || bb.reloading ? CoverFinder.Mode.AWAY
                    : bb.aggression > 0.3f || bb.role == Blackboard.Role.FLANKER ? CoverFinder.Mode.FORWARD : CoverFinder.Mode.NEAR;
            bb.cover = threat == null ? null : CoverFinder.find(b.npc, threat, mode, 2, bb.lowHp ? 18 : 12, bb, b.gun.weapon.bestRange);
            bb.coverCompromised = false;
            if (bb.cover != null) { b.crouch(false); b.nav.go(bb.cover.pos, bb.lowHp ? 1.4 : 1.3); if (bb.reloading) b.shout("reload"); }
        }
        boolean tick(Brain b) {
            Blackboard bb = b.bb;
            if (bb.cover == null || b.nav.stuck) { bb.cover = null; return false; }
            t++;
            if (bb.sees && bb.dist < 18 && !bb.reloading) b.gun.fireAtTarget(); // на бегу — редко и неточно (разброс ×1.7)
            if (b.npc.blockPosition().closerThan(bb.cover.pos, 1.3)) { b.nav.stop(); return false; }
            return t < 140;
        }
    }

    // =====================================================================================================
    /** Бой из укрытия: сидит (перезарядка, пережидает огонь) → выглядывает (встаёт или шаг вбок) → очередь → снова прячется. */
    static final class CoverFight extends Action {
        boolean peeking; int phaseT, phaseLen; long relocateAt;
        CoverFight() { super("бой из укрытия"); minTicks = 30; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (bb.cover == null || bb.coverCompromised) return 0;
            return b.npc.blockPosition().closerThan(bb.cover.pos, 1.5) ? 0.7f : 0f;
        }
        void start(Brain b) {
            super.start(b); peeking = false; phaseT = 0; phaseLen = hideLen(b);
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
                b.crouch(true);
                if (bb.cover.peek == null || !b.npc.blockPosition().closerThan(bb.cover.peek, 0.9)) b.nav.stop();
                if (bb.cover.peek != null && b.npc.blockPosition().closerThan(bb.cover.peek, 0.9)) b.nav.go(bb.cover.pos, 1.0);
                if (phaseT >= phaseLen && !bb.reloading) {
                    peeking = true; phaseT = 0;
                    phaseLen = 30 + b.gun.weapon.burst * 5;
                    if (bb.allyNeedsCover && AiConfig.coverAllies) { phaseLen *= 2; b.shout("covering"); } // прикрыть перебегающего
                    if (bb.cover.peek != null) b.nav.go(bb.cover.peek, 1.0);
                }
            } else {                                                           // ---- выглянул
                b.crouch(bb.cover.peek != null && bb.sees);                    // из-за угла можно и присев
                if (bb.sees) b.gun.fireAtTarget();
                else if (bb.role != Blackboard.Role.FLANKER && bb.targetInCover) b.gun.fireSuppressive(); // прижать огнём
                if (phaseT >= phaseLen || bb.reloading || bb.suppression > 0.7f) {
                    peeking = false; phaseT = 0; phaseLen = hideLen(b);
                    if (bb.cover.peek != null) b.nav.go(bb.cover.pos, 1.1);
                }
            }
            // сидеть вечно нельзя: через reposition сек — новая позиция (не во время прикрытия союзника)
            if (b.now() >= relocateAt && !(bb.allyNeedsCover && AiConfig.coverAllies) && !bb.reloading && b.mobile()) {
                bb.cover = null; return false;
            }
            return bb.lostTicks < 200 || bb.role == Blackboard.Role.SUPPRESSOR;
        }
        void stop(Brain b) { b.crouch(false); }
    }

    // =====================================================================================================
    /** Обход с фланга: пока сдерживающие прижимают цель огнём, фланговый заходит под углом ~80°. */
    static final class Flank extends Action {
        Flank() { super("обход"); needsMove = true; relocating = true; minTicks = 40; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (bb.role != Blackboard.Role.FLANKER || bb.lowHp || bb.reloading || bb.dist < 7) return 0;
            if (!(bb.targetInCover || (bb.sees && bb.targetVel.horizontalDistanceSqr() < 0.002))) return 0; // цель сидит на месте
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
            if (g == null || bb.isBad(g)) { bb.flankSide = -bb.flankSide; done = true; return; }
            b.crouch(false); b.nav.go(g, 1.25);
            b.shout("flank");
        }
        boolean tick(Brain b) {
            if (done) return false;
            t++;
            if (b.bb.sees && b.bb.dist < 20 && t % 3 == 0) b.gun.fireAtTarget();
            return t < 200 && b.nav.moving() && !b.nav.stuck;
        }
    }

    // =====================================================================================================
    /** Огонь на подавление по месту, где спряталась цель (сдерживающий в отряде). */
    static final class Suppress extends Action {
        Suppress() { super("подавление"); ownsLook = true; minTicks = 40; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (bb.role != Blackboard.Role.SUPPRESSOR || bb.sees || !bb.targetInCover || bb.reloading) return 0;
            return 0.55f;
        }
        boolean tick(Brain b) {
            t++;
            Vec3 p = b.bb.lastSeen;
            if (p == null) return false;
            b.nav.stop();
            b.npc.getLookControl().setLookAt(p.x, p.y + 1.2, p.z, 30f, 30f);
            b.crouch(b.gun.weapon == WeaponProfile.LMG || b.gun.weapon == WeaponProfile.SNIPER);
            b.gun.fireSuppressive();
            return t < 100 && !b.bb.sees;
        }
    }

    // =====================================================================================================
    /** Наступление: численный перевес, злость, «отходим!» от игрока, дробовик или цель далеко. */
    static final class Advance extends Action {
        int repath;
        Advance() { super("наступление"); needsMove = true; relocating = true; minTicks = 30; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (bb.lowHp || bb.reloading || (bb.lastSeen == null && !bb.sees)) return 0;
            float s = 0;
            if (bb.dist > b.gun.weapon.maxRange * 0.9 || (!bb.sees && bb.lostTicks > 40 && bb.lostTicks < 100)) s = 0.5f; // не достать — подойти
            if (AiConfig.assault && bb.allies + 1 >= AiConfig.pushMin && bb.allies + 1 > bb.enemies) s = Math.max(s, 0.55f);
            if (b.gun.weapon == WeaponProfile.SHOTGUN && bb.dist > 8) s = Math.max(s, 0.6f);
            if (bb.pushOrder) s = Math.max(s, 0.75f);
            s += Math.max(0, bb.aggression) * 0.3f;
            if (bb.sees && bb.dist < b.gun.weapon.bestRange * 0.8 && !bb.pushOrder) s *= 0.3f; // уже на своей дистанции
            return s;
        }
        void start(Brain b) { super.start(b); repath = 0; b.crouch(false); }
        boolean tick(Brain b) {
            Blackboard bb = b.bb;
            t++;
            if (--repath <= 0) {
                repath = 15;
                Vec3 goal = bb.sees && bb.target != null ? bb.target.position() : bb.lastSeen;
                if (goal == null) return false;
                // подходим не в лоб, а со смещением своей стороны
                Vec3 off = goal.subtract(b.npc.position()).multiply(1, 0, 1).normalize().yRot((float) Math.toRadians(35 * bb.flankSide));
                Vec3 to = goal.subtract(off.scale(Math.min(bb.dist * 0.5, b.gun.weapon.bestRange * 0.6)));
                b.nav.go(to, bb.dist > 12 ? 1.25 : 1.05);
            }
            if (bb.sees) b.gun.fireAtTarget();
            if (b.nav.stuck) return false;
            return t < 160 && !(bb.sees && bb.dist < b.gun.weapon.bestRange * 0.7);
        }
    }

    // =====================================================================================================
    /** Перестрелка на месте: держать свою дистанцию (по классу оружия), стрейфиться, вблизи — пятиться. */
    static final class Engage extends Action {
        int strafeT; float strafeDir = 1;
        Engage() { super("перестрелка"); minTicks = 20; }
        float score(Brain b) {
            Blackboard bb = b.bb;
            if (!bb.sees) return 0;
            float s = 0.45f;
            WeaponProfile w = b.gun.weapon;
            if (bb.dist >= w.minRange && bb.dist <= w.maxRange) s += 0.1f;
            if (bb.dist < 5) s += 0.3f;                                         // вплотную — только отстреливаться
            return s;
        }
        boolean tick(Brain b) {
            Blackboard bb = b.bb;
            t++;
            WeaponProfile w = b.gun.weapon;
            if (b.mobile()) {
                if (bb.dist < Math.max(4, w.minRange)) {                       // слишком близко — пятиться и в бок
                    b.crouch(false);
                    Vec3 away = b.npc.position().subtract(bb.target.position()).multiply(1, 0, 1).normalize();
                    Vec3 to = b.npc.position().add(away.add(away.yRot(1.57f * strafeDir).scale(0.6)).normalize().scale(5));
                    if (t % 15 == 1) b.nav.go(to, 1.1);
                } else if (bb.dist > w.bestRange * 1.4) {                      // далеко — потихоньку подходить
                    if (t % 20 == 1) b.nav.go(bb.target.position(), 0.9);
                } else {                                                       // на своей дистанции — стрейф или присесть
                    b.nav.stop();
                    boolean steady = w == WeaponProfile.SNIPER || w == WeaponProfile.LMG || (bb.dist > 14 && !bb.reloading);
                    b.crouch(steady);
                    if (!steady) {
                        if (--strafeT <= 0) { strafeT = 20 + b.npc.getRandom().nextInt(40); strafeDir = b.npc.getRandom().nextBoolean() ? 1 : -1; }
                        b.npc.getMoveControl().strafe(0f, 0.45f * strafeDir);
                    }
                }
            }
            b.gun.fireAtTarget();
            return bb.sees || bb.lostTicks < 20;
        }
        void stop(Brain b) { b.crouch(false); }
    }

    // =====================================================================================================
    /** Цель пропала надолго — осторожно идти туда, где её видели последний раз, и осмотреться. */
    static final class Search extends Action {
        Search() { super("поиск"); needsMove = true; minTicks = 40; }
        float score(Brain b) { return !b.bb.sees && b.bb.lostTicks > 100 && b.bb.lastSeen != null ? 0.4f : 0f; }
        void start(Brain b) { super.start(b); b.crouch(false); b.nav.go(b.bb.lastSeen, 0.85); }
        boolean tick(Brain b) {
            t++;
            if (!b.nav.moving() && t % 30 == 0) {                              // дошёл — повертеть головой
                float yaw = b.npc.getYRot() + (b.npc.getRandom().nextFloat() - 0.5f) * 180f;
                Vec3 l = b.npc.getEyePosition().add(Vec3.directionFromRotation(0, yaw).scale(5));
                b.npc.getLookControl().setLookAt(l.x, l.y, l.z, 20f, 20f);
            }
            return !b.bb.sees && t < 240 && !b.nav.stuck;
        }
    }
}
