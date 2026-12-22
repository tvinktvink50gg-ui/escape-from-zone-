package ru.tvink.stalnpc.ai;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

import java.util.HashMap;
import java.util.Map;

/**
 * Мораль отряда (общая на отряд, у одиночки — своя), 1 — норма.
 *  • погиб свой: −0,3 (командир −0,45); убили врага: +0,25 (не выше 1,5);
 *  • сама возвращается к 1 примерно за минуту;
 *  • < 0,4 — отход перекатами (Actions.Retreat), < 0,25 у трусов/новичков — паника (Actions.Flee);
 *  • > 1,15 — наглеют: злость выше, чаще штурмуют.
 * Ещё здесь: где лежат тела (для осмотра после боя, Intel.corpse).
 */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class Morale {
    /** friendlyFire=false: пуля своего по своему не ранит (НПС и так не стреляет, если свой на линии; это — страховка от разброса).
     *  Взрывы гранат — ранят: от своей гранаты нужно уходить. */
    @net.minecraftforge.eventbus.api.SubscribeEvent
    public static void ff(net.minecraftforge.event.entity.living.LivingAttackEvent e) {
        if (AiConfig.friendlyFire || !(e.getEntity() instanceof NpcEntity v) || !(e.getSource().getEntity() instanceof NpcEntity a) || a == v) return;
        if (e.getSource().is(net.minecraft.tags.DamageTypeTags.IS_EXPLOSION)) return;
        boolean same = a.isFriend(v) || (!ru.tvink.stalnpc.NpcAccess.squad(a).isEmpty() && ru.tvink.stalnpc.NpcAccess.squad(a).equalsIgnoreCase(ru.tvink.stalnpc.NpcAccess.squad(v)));
        if (same) e.setCanceled(true);
    }

    private Morale() {}
    private static final class M { float v = 1; long at; }
    private static final Map<String, M> MAP = new HashMap<>();

    public static float get(NpcEntity n) {
        M m = MAP.get(Intel.key(n));
        if (m == null) return 1f;
        long dt = n.level().getGameTime() - m.at;
        return 1f + (m.v - 1f) * (float) Math.exp(-dt / 1200.0);
    }

    static void add(NpcEntity n, float d) {
        float cur = get(n);
        M m = MAP.computeIfAbsent(Intel.key(n), k -> new M());
        m.v = Math.max(0f, Math.min(1.5f, cur + d));
        m.at = n.level().getGameTime();
    }

    @SubscribeEvent
    public static void death(LivingDeathEvent e) {
        LivingEntity dead = e.getEntity();
        if (dead.level().isClientSide) return;
        AiConfig.ensure();
        Entity killer = e.getSource().getEntity();
        Vec3 at = dead.position();
        // враг убит — сразу перенести огонь на следующего, а не расходиться «в патруль» на полсекунды-две
        for (Brain b : Brain.all()) {
            if (b.bb.target != dead || b.npc == dead || !b.npc.isAlive() || b.npc.level() != dead.level()) continue;
            LivingEntity next = null; double best = 48 * 48;
            for (LivingEntity o : dead.level().getEntitiesOfClass(LivingEntity.class, b.npc.getBoundingBox().inflate(48, 16, 48),
                    x -> x != dead && x != b.npc && x.isAlive() && !Sense.ignored(x) && (x instanceof NpcEntity || x instanceof Player) && b.npc.isEnemy(x))) {
                double d = b.npc.distanceToSqr(o);
                if (d < best && b.npc.canAttack(o) && b.npc.getSensing().hasLineOfSight(o)) { best = d; next = o; }
            }
            if (next != null) b.npc.setTarget(next);
        }
        // свой погиб — отряд дрогнул
        if (dead instanceof NpcEntity d && AiConfig.morale) {
            String sq = d.getSquad();
            if (sq != null && !sq.isEmpty()) {
                boolean first = true;
                for (NpcEntity m : ZoneData.members(d.level(), sq, at, 40)) {
                    if (m == d) continue;
                    if (first) { add(m, d.isLeader() ? -0.45f : -0.3f); first = false; }
                    if (m.distanceToSqr(d) < 24 * 24) { Brain b = Brain.of(m); if (b != null) { b.shout(d.isLeader() ? "leader_down" : "ally_down"); break; } }
                }
            }
        }
        // убили врага — отряд убийцы воспрял; тело запомнить (осмотреть после боя)
        if (killer instanceof NpcEntity k && (dead instanceof Player || (dead instanceof NpcEntity dn && k.isEnemy(dn)) || k.isEnemy(dead))) {
            if (AiConfig.morale) add(k, 0.25f);
            Intel.corpse(k, at);
            Brain b = Brain.of(k); if (b != null) b.shout("kill");
        } else if (dead instanceof Player) {
            for (NpcEntity n : dead.level().getEntitiesOfClass(NpcEntity.class, dead.getBoundingBox().inflate(32), x -> x.getTarget() == dead))
                Intel.corpse(n, at);
        }
    }
}
