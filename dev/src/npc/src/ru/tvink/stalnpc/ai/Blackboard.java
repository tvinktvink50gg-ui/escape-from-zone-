package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayDeque;
import java.util.UUID;

/**
 * «Доска» — память одного НПС. Сенсоры (Perception) пишут сюда факты, действия (Actions) их читают.
 * Ничего тяжёлого тут не считается — только данные.
 */
public final class Blackboard {
    /** роль в отряде: сдерживает огнём или заходит с фланга */
    public enum Role { RIFLEMAN, SUPPRESSOR, FLANKER }
    /** настроение — меняется от боя и от фраз игрока */
    public enum Mood { CALM, COMBAT, SURRENDER }

    // ---- цель ----
    public LivingEntity target;
    public boolean sees;              // цель видна прямо сейчас (обновляется раз в losInterval)
    public int seeTicks;              // сколько тиков подряд видна (прицеливание)
    public int lostTicks;             // сколько тиков не видна
    public Vec3 lastSeen;             // где видели в последний раз
    public long lastSeenAt;
    public double dist;               // дистанция до цели
    public boolean targetInCover;     // цель прячется: не видна, но была рядом с укрытием (её можно «выкурить» гранатой)
    public Vec3 targetVel = Vec3.ZERO;// сглаженная скорость цели (для упреждения и обхода)

    public int fleeT;                 // сколько тиков враг на виду уходит от нас
    public boolean fleeing;           // убегает — можно преследовать, хоть его и видно
    public boolean stillOpen;         // я его не вижу, но он, скорее всего, стоит на прежнем месте на виду (его видят свои или он не двигался, а отошёл я)
    public long checkedAt = -1000;    // посмотрел на то место — его там нет: значит, и правда спрятался
    public double lostVel;            // как быстро он шёл, когда пропал
    public long creepAt = -1000;      // когда последний раз подбирался ближе к врагу, которого видит

    // ---- состояние самого НПС ----
    public float suppression;         // 0..1 — под огнём: точность хуже, тянет в укрытие
    public long lastHurtAt = -1000;
    public long lastShotAtAt = -1000; // когда последний раз рядом просвистела пуля (Hearing.nearMiss)
    public long combatStart = -1000;  // когда начался бой — первые 3 с: стрелять и сразу уходить в укрытие
    public float lastHp;
    public boolean lowHp;
    public long disengageUntil;       // ранили ощутимо — выйти из боя (укрытие, лечение), не лезть
    public boolean thinkNow;          // пересмотреть план немедленно (попадание), не ждать очередного «размышления»
    public boolean reloading;
    public float aggression;          // -1..1: < 0 — осторожен, > 0 — лезет в атаку (растёт от провокаций)
    public Mood mood = Mood.CALM;
    public Rank rank = Rank.FIGHTER;   // выучка (Rank.of при начале боя)
    public long weakUntil;            // враг перезаряжается/лечится — сейчас не стреляет
    public int peeks;                 // сколько раз уже выглядывал с этого места
    public Persona persona = Persona.NEUTRAL; // характер (Persona.of при начале боя)
    public boolean panic;             // запаниковал — бежит, не стреляет
    public long panicUntil, panicRollAt;
    public float morale = 1f;         // мораль отряда (Morale.get), 1 — норма
    public Vec3 post;                 // снайперская позиция
    public int postShots;             // выстрелов с неё (после 3 — сменить)
    public long postSearchAt = -1000;
    public boolean ambushDone;        // засада на это исчезновение врага уже была
    public boolean ambushReady;       // сидит в засаде — ствол наведён, огонь без задержки
    public long moodUntil;
    public int searchN;
    public long flankDoneAt = -1000;  // когда закончили обход (не обходить по кругу ту же неподвижную цель)
    public Vec3 flankTargetAt;               // сколько точек уже осмотрено в поиске (у каждого члена отряда — свои)            // когда настроение (сдача) само пройдёт

    /** насколько сильно давит чужой огонь: опытного — слабее */
    float calm() { return ru.tvink.stalnpc.AiConfig.hard() ? 1f - rank.steady * 0.65f : 1f; }

    // ---- отряд ----
    public Role role = Role.RIFLEMAN;
    public int flankSide = 1;         // +1 — заходить справа, -1 — слева
    public int allies;                // союзники в бою рядом
    public int enemies;               // враги рядом с целью
    public boolean allyNeedsCover;    // союзник перебегает/перезаряжается — прикрыть огнём
    public int squadIdx, squadSize = 1; // место в отряде (по id) и сколько нас в бою — чтобы расходиться веером

    // ---- территория ----
    public Zone zone;                 // к чему привязан (зона отряда / дом), null — без поводка
    public long zoneAt = -1000;
    public int farTicks;              // сколько цель держится дальше, чем разрешено гоняться
    /** точка внутри разрешённой в бою области (или null, если там нет земли) */
    public boolean allowed(net.minecraft.world.phys.Vec3 p) { return zone == null || zone.inside(p, zone.limit()); }
    public boolean allowed(BlockPos p) { return zone == null || zone.inside(net.minecraft.world.phys.Vec3.atBottomCenterOf(p), zone.limit()); }

    // ---- укрытие ----
    public CoverFinder.Spot cover;    // текущее выбранное укрытие
    public boolean coverCompromised;  // нас обошли: укрытие больше не прикрывает от цели
    public long coverSearchAt;        // когда последний раз искали (не искать каждую секунду)

    // ---- гранаты и угрозы ----
    public int grenades;
    public int flashbangs;
    public boolean targetEnclosed;    // враг в помещении (Room.enclosed) — штурмовать, а не пасти выход
    public long stunUntil;            // ослеплён светошумовой
    public long assaultUntil;         // идёт штурм: не отходить и не прятаться, давить до конца
    public long grenadeReadyAt;
    public float grenadeUrge;         // 0..1 — от фраз («граната!», провокации)
    public Vec3 dangerPos;            // рядом граната/взрывчатка — убегать
    public long dangerUntil;

    // ---- реакции на чат ----
    public UUID ceasefireFor;         // игрок сдался — не стрелять в него до ceasefireUntil
    public long ceasefireUntil;
    public boolean pushOrder;         // игрок крикнул «отходим» — давить

    // ---- навигация ----
    public final ArrayDeque<BlockPos> badSpots = new ArrayDeque<>(); // где застревали — туда больше не ходим
    public void markBad(BlockPos p) { if (p == null) return; badSpots.addLast(p); if (badSpots.size() > 12) badSpots.removeFirst(); }
    public boolean isBad(BlockPos p) { for (BlockPos b : badSpots) if (b.distSqr(p) < 4) return true; return false; }

    public void resetCombat() {
        target = null; sees = false; seeTicks = 0; lostTicks = 0; lastSeen = null; cover = null; coverCompromised = false;
        fleeT = 0; fleeing = false; stillOpen = false; checkedAt = -1000; weakUntil = 0; peeks = 0; suppression = 0; dangerPos = null; pushOrder = false; role = Role.RIFLEMAN; assaultUntil = 0; searchN = 0;
    }
}
