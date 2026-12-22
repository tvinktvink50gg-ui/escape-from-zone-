package ru.tvink.stalnpc.ai;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.PrimedTnt;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcAccess;
import ru.tvink.stalnpc.NpcEntity;
import ru.tvink.stalnpc.TaczBridge;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/**
 * Сенсоры. Каждый работает со своим интервалом и со сдвигом по id сущности,
 * чтобы проверки разных НПС не попадали в один и тот же тик:
 *  • линия видимости — раз в losInterval тиков (по умолчанию 3);
 *  • отряд и численность врагов — раз в 20 тиков;
 *  • опасность (граната/ТНТ рядом) — раз в 5 тиков;
 *  • здоровье, перезарядка, подавление — каждый тик (это просто чтение полей).
 */
public final class Perception {
    private final NpcEntity npc;
    private final Blackboard bb;
    private Vec3 prevTargetPos;

    Perception(NpcEntity npc, Blackboard bb) { this.npc = npc; this.bb = bb; }

    void tick(long now) {
        LivingEntity t = npc.getTarget();
        if (t != bb.target) { bb.target = t; bb.seeTicks = 0; bb.lostTicks = 0; bb.cover = null; prevTargetPos = null; }
        int phase = npc.getId();

        // --- своё состояние (дёшево) ---
        float hp = npc.getHealth();
        if (hp < bb.lastHp) onHurt(now, bb.lastHp - hp);
        bb.lastHp = hp;
        bb.lowHp = hp / npc.getMaxHealth() * 100f < AiConfig.retreatHp * bb.persona.retreat;
        bb.reloading = NpcAccess.reloadLeft(npc) > 0;
        bb.suppression = Math.max(0f, bb.suppression - 0.008f);
        float base = bb.persona.aggr + Math.max(0, bb.morale - 1f) * 1.2f;   // победы — наглеют
        bb.aggression = base + (bb.aggression - base) * 0.9985f;   // провокации «остывают» к своему характеру
        bb.grenadeUrge = Math.max(0, bb.grenadeUrge - 0.002f);
        if (bb.mood == Blackboard.Mood.SURRENDER && now > bb.moodUntil) bb.mood = Blackboard.Mood.CALM;

        if (t == null) return;
        bb.dist = npc.distanceTo(t);
        // ближний бой: враг в 6 блоках и виден/только что был виден — давить до конца (Breach продолжает штурм, без отхода)
        if (bb.dist < (bb.sees && !bb.targetEnclosed ? 3.5 : 6) && (bb.sees || bb.lostTicks < 100) && AiConfig.breach && WeaponProfile.of(npc.getMainHandItem()) != WeaponProfile.SNIPER
                && now >= bb.disengageUntil) bb.assaultUntil = Math.max(bb.assaultUntil, now + 60);
        if ((now + phase) % 20 == 0) {                                     // раз в секунду: враг засел в помещении?
            Vec3 at = bb.sees ? t.position() : bb.lastSeen;
            bb.targetEnclosed = AiConfig.breach && at != null && npc.position().distanceToSqr(at) < 48 * 48 && Room.enclosed(npc.level(), at, npc);
        }

        // --- линия видимости ---
        if ((now + phase) % (int) AiConfig.losInterval == 0) {
            boolean s = npc.getSensing().hasLineOfSight(t) && !Smoke.blocks(npc.level(), npc.getEyePosition(), t.getEyePosition());
            int step = (int) AiConfig.losInterval;
            if (s) {
                // снова увидел того, кого потерял недавно (выглянул из-за угла, вбежал в комнату) — ствол уже туда смотрит
                if (bb.seeTicks == 0 && bb.lastSeen != null && bb.lostTicks < 60 && !AiConfig.hard()) bb.seeTicks = Math.round(AiConfig.reaction * 20);
                else if (bb.seeTicks == 0 && bb.lastSeen != null && bb.lostTicks < 100 && t.position().distanceToSqr(bb.lastSeen) < 6) bb.seeTicks = Math.round(bb.rank.react * 16); // вышел там же, где спрятался
                if (bb.ambushReady) bb.seeTicks = Math.max(bb.seeTicks, 100);   // из засады — ствол уже наведён
                bb.ambushDone = false; bb.searchN = 0;
                bb.seeTicks += step; bb.lostTicks = 0; bb.lastSeen = t.position(); bb.lastSeenAt = now;
                Intel.report(npc, t, t.position(), true);
                if (prevTargetPos != null) bb.targetVel = bb.targetVel.scale(0.5).add(t.position().subtract(prevTargetPos).scale(0.5 / step));
                prevTargetPos = t.position();
            } else {
                bb.seeTicks = 0; bb.lostTicks += step; prevTargetPos = null;
                if (bb.dist < 5 && bb.lostTicks < 200) { bb.lastSeen = t.position(); bb.lastSeenAt = now; }   // в двух шагах — слышно, где он
                Intel.Info in = Intel.about(npc, t, (long) (AiConfig.memory * 20));      // напарник видит/слышал — знаем, где он
                if (in != null && in.at > bb.lastSeenAt) { bb.lastSeen = in.pos; bb.lastSeenAt = in.at; }
            }
            bb.sees = s;
            // цель «засела»: не видна, но недавно была тут же — кандидат на гранату и обход
            bb.targetInCover = !s && bb.lastSeen != null && bb.lostTicks > 20 && bb.lostTicks < 400;
            // нас обошли: из укрытия цель видна сидя
            if (bb.cover != null && s && npc.blockPosition().closerThan(bb.cover.pos, 1.5)
                    && !CoverFinder.stillCovers(npc, bb.cover, t.getEyePosition())) bb.coverCompromised = true;
        }

        // --- отряд ---
        if ((now + phase) % 20 == 0) scanSquad(t);

        // --- опасность рядом ---
        if ((now + phase) % 4 == 0) {
            // граната опасна там, куда она упадёт, а не там, где пролетает (своя над головой — не повод разбегаться)
            bb.dangerPos = null;
            double blast = AiConfig.grenadePower * 2 + 2.5;
            for (var e : npc.level().getEntities(npc, npc.getBoundingBox().inflate(18),
                    e -> (e instanceof GrenadeEntity g && !(e instanceof FlashEntity) && !(e instanceof SmokeEntity) && !ownBreachSafe(g)) || e instanceof PrimedTnt)) {
                Vec3 land = e instanceof PrimedTnt ? e.position() : GrenadeSolver.landing(npc.level(), e);
                double r = e instanceof PrimedTnt ? 8 : blast;
                if (land.distanceToSqr(npc.position()) < r * r) { bb.dangerPos = land; bb.dangerUntil = now + 40; break; }
            }
        }
    }

    /** граната своего при штурме: стоим у проёма за стеной — бежать не надо (если от неё до нас нет прямой линии) */
    private boolean ownBreachSafe(GrenadeEntity g) {
        if (!(g.getOwner() instanceof ru.tvink.stalnpc.NpcEntity o) || !(o == npc || npc.isFriend(o)) || Intel.breachBlast(npc) < 0) return false;
        return npc.level().clip(new net.minecraft.world.level.ClipContext(g.position().add(0, 0.3, 0), npc.getEyePosition(),
                net.minecraft.world.level.ClipContext.Block.COLLIDER, net.minecraft.world.level.ClipContext.Fluid.NONE, npc)).getType()
                != net.minecraft.world.phys.HitResult.Type.MISS;
    }

    void onHurt(long now, float dmg) {
        bb.lastHurtAt = now;
        Brain br = Brain.of(npc);
        if (br != null) br.gun.flinch(dmg);
        float max = Math.max(1f, npc.getMaxHealth());
        // ощутимое попадание (≥ 20% здоровья) или здоровье ниже порога лечения — выйти из боя сразу, а не после очередного решения
        if (dmg >= max * 0.2f || npc.getHealth() / max * 100f < AiConfig.healHp * Math.min(1.2f, bb.persona.retreat))
            bb.disengageUntil = Math.max(bb.disengageUntil, now + 120);
        bb.thinkNow = true;
        if (AiConfig.suppression) bb.suppression = Math.min(1f, bb.suppression + (0.25f + dmg / Math.max(1f, npc.getMaxHealth()) * 2f) * bb.calm());
        if (bb.cover != null) bb.coverCompromised |= npc.blockPosition().closerThan(bb.cover.pos, 1.5) && npc.isCrouching();
        if (bb.mood == Blackboard.Mood.SURRENDER) { bb.mood = Blackboard.Mood.COMBAT; bb.aggression = 1f; } // стрелять в сдавшегося — плохая идея
    }

    /** союзники в бою рядом, роли в отряде, сколько врагов у цели */
    private void scanSquad(LivingEntity t) {
        List<NpcEntity> squad = new ArrayList<>(npc.level().getEntitiesOfClass(NpcEntity.class, npc.getBoundingBox().inflate(AiConfig.squadRadius),
                e -> e.isAlive() && (e == npc || npc.isFriend(e)) && TaczBridge.holdsGun(e) && e.getTarget() != null));
        bb.allies = squad.size() - (squad.contains(npc) ? 1 : 0);
        bb.allyNeedsCover = false;
        for (NpcEntity o : squad) {
            if (o == npc) continue;
            Brain b = Brain.of(o);
            if (NpcAccess.reloadLeft(o) > 0 || (b != null && (b.isRelocating() || b.isHealing()))) { bb.allyNeedsCover = true; break; }
        }
        // роли: стабильный порядок по id, первые N% — фланговые (через одного справа/слева), остальные сдерживают огнём
        squad.sort(Comparator.comparingInt(NpcEntity::getId));
        int idx = squad.indexOf(npc);
        bb.squadIdx = Math.max(0, idx); bb.squadSize = Math.max(1, squad.size());
        if (squad.size() < 2 || idx < 0) bb.role = Blackboard.Role.RIFLEMAN;
        else {
            int flank = Math.round(squad.size() * AiConfig.flankers / 100f);
            bb.role = idx < flank ? Blackboard.Role.FLANKER : Blackboard.Role.SUPPRESSOR;
            WeaponProfile w = WeaponProfile.of(npc.getMainHandItem());           // роль по оружию сильнее очереди
            if (w == WeaponProfile.LMG || w == WeaponProfile.SNIPER) bb.role = Blackboard.Role.SUPPRESSOR;
            else if (w == WeaponProfile.SHOTGUN || w == WeaponProfile.SMG) bb.role = Blackboard.Role.FLANKER;
            bb.flankSide = (idx % 2 == 0) ? 1 : -1;
        }
        bb.enemies = npc.level().getEntitiesOfClass(LivingEntity.class, t.getBoundingBox().inflate(10),
                e -> e.isAlive() && (e == t || npc.isEnemy(e))).size();
    }
}
