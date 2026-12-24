package ru.tvink.stalnpc.ai;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import ru.tvink.stalnpc.NpcAccess;
import ru.tvink.stalnpc.NpcEntity;
import ru.tvink.stalnpc.ai.client.NpcPose;

import java.util.Map;
import java.util.WeakHashMap;

/** Что НПС делает телом — для анимации у игроков. Сервер каждый тик выводит это из ИИ и шлёт, только когда изменилось. */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class Anim {
    private Anim() {}
    private static final class S { ZoneNet.AnimPkt sent; int mark = -1, markFlags; long markTill, foughtAt = -10000; }
    private static final Map<NpcEntity, S> MAP = new WeakHashMap<>();
    private static S of(NpcEntity n) { return MAP.computeIfAbsent(n, k -> new S()); }

    /** патруль и прочее вне боя: держать состояние ещё ticks тиков (state −1 — только флаги) */
    static void mark(NpcEntity n, int state, int flags, int ticks) {
        S s = of(n); s.mark = state; s.markFlags = flags; s.markTill = n.level().getGameTime() + ticks;
    }

    @SubscribeEvent
    public static void tick(LivingEvent.LivingTickEvent e) {
        if (!(e.getEntity() instanceof NpcEntity n) || n.level().isClientSide || !n.isAlive()) return;
        if (n.isLeftHanded()) n.setLeftHanded(false);                    // левшам (5 % мобов) TACZ оружие не рисует
        S s = of(n);
        ZoneNet.AnimPkt k = compute(n, s);
        ZoneNet.AnimPkt o = s.sent;
        // len — сколько осталось перезаряжаться: важно только в начале
        if (o != null && o.state() == k.state() && o.flags() == k.flags() && o.target() == k.target()) return;
        s.sent = k;
        ZoneNet.anim(n, k);
    }

    @SubscribeEvent
    public static void track(PlayerEvent.StartTracking e) {
        if (e.getTarget() instanceof NpcEntity n && e.getEntity() instanceof ServerPlayer p) { S s = MAP.get(n); if (s != null && s.sent != null) ZoneNet.anim(p, s.sent); }
    }

    /** стенд /stalnpc test poses: держать заданную позу {состояние, флаги, присел} */
    static final Map<NpcEntity, int[]> FORCE = new WeakHashMap<>();

    private static ZoneNet.AnimPkt compute(NpcEntity n, S s) {
        long now = n.level().getGameTime();
        int[] fo = FORCE.get(n);
        if (fo != null) {
            var want = fo[2] != 0 ? net.minecraft.world.entity.Pose.CROUCHING : net.minecraft.world.entity.Pose.STANDING;
            if (n.getPose() != want) n.setPose(want);
            boolean loop = (fo[0] == NpcPose.RELOAD || fo[0] == NpcPose.THROW) && now % 60 < 4;              // повторять движение раз в 3 с
            return new ZoneNet.AnimPkt(n.getId(), loop ? NpcPose.RELAX : fo[0], fo[1], -1, 50);
        }
        Brain b = Brain.of(n);
        Blackboard bb = b == null ? null : b.bb;
        boolean fight = bb != null && n.getTarget() != null && bb.target != null;
        int st = NpcPose.RELAX, f = Wounds.leg(n) ? NpcPose.F_LIMP : 0, tg = -1, len = 0;
        if (fight) s.foughtAt = now;
        Actions.Action a = fight ? b.current : null;
        if (bb != null && bb.mood == Blackboard.Mood.SURRENDER) st = NpcPose.SURRENDER;
        else if (NpcAccess.reloadLeft(n) > 0) { st = NpcPose.RELOAD; len = NpcAccess.reloadLeft(n); if (fight && b.nav.moving()) f |= NpcPose.F_HUNCH; }
        else if (fight && now < bb.stunUntil || fight && bb.panic) st = NpcPose.PANIC;
        else if ((a instanceof Actions.Heal || a instanceof Actions.Medic) && !b.nav.moving()) st = NpcPose.HEAL;
        else if (fight && now < b.throwTill) st = NpcPose.THROW;
        else if (fight) {
            boolean shoots = now - b.gun.lastShot < 14, moves = b.nav.moving();
            if (a instanceof Actions.CoverFight cf && !cf.peeking) {                          // спрятался: оружие у груди / палит не глядя
                boolean blind = now - b.gun.blindAt < 14;                                       // именно не глядя; обычный выстрел перед тем, как спрятаться, — не в счёт
                st = blind ? NpcPose.AIM : NpcPose.READY; if (blind) f |= NpcPose.F_BLIND;
            } else if (moves && !shoots && b.nav.dash()) { st = NpcPose.READY; f |= NpcPose.F_HUNCH; }   // перебежка: пригнулся, оружие у груди
            else {
                st = NpcPose.AIM;
                if (bb.sees && !(a != null && a.ownsLook && !(a instanceof Actions.Ambush))) tg = bb.target.getId();
                if (moves && (bb.suppression > 0.4f || bb.dist > 6)) f |= NpcPose.F_HUNCH;        // боевой шаг — пригнувшись
                if (a instanceof Actions.CoverFight && bb.cover != null && bb.cover.peekAt != null && b.nav.at(bb.cover.peekAt, 0.8)) {
                    Vec3 c = Vec3.atBottomCenterOf(bb.cover.pos), to = bb.cover.threat.subtract(c), step = bb.cover.peekAt.subtract(c);
                    f |= step.x * -to.z + step.z * to.x > 0 ? NpcPose.F_LEAN_R : NpcPose.F_LEAN_L;       // правый бок = (−z, x)
                }
            }
        } else {
            if (now - s.foughtAt < 200) st = NpcPose.READY;                                  // бой только что кончился — ещё настороже
            if (now <= s.markTill) { if (s.mark >= 0) st = s.mark; f |= s.markFlags; }
        }
        return new ZoneNet.AnimPkt(n.getId(), st, f, tg, len);
    }
}
