package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;

/**
 * Восприятие в духе Tarkov:
 *  • замечают не сразу: «шкала обнаружения» растёт быстрее вблизи, в поле зрения (конус AiConfig.fov), если цель движется/бежит;
 *    медленнее — если присел, темно, сбоку. Пока шкала растёт — поворачивают голову («что там?») и отряд настораживается;
 *  • раз заметив, помнят: пока враг на их территории — AiConfig.memory с, вне её — AiConfig.memoryOut с после последнего
 *    «контакта» (увидели, услышали, напарник по отряду сообщил);
 *  • врагов за территорией (граница + leashChase + engage) не берут и бросают.
 */
public final class Sense {
    private Sense() {}

    private static final class Aw { float v; int id = -1; long at; }
    private static final Map<Mob, Aw> AWARE = new WeakHashMap<>();
    private static final Map<Mob, long[]> SEEN = new WeakHashMap<>();     // [когда сам видел цель последний раз, id цели]

    private static final class ZC { Zone z; long at = -1000; }
    private static final Map<Mob, ZC> ZONES = new WeakHashMap<>();
    /** территория НПС (кэш на 2 с — у отряда без зоны её поиск ищет командира среди сущностей) */
    static Zone zone(Mob m) {
        if (!(m instanceof NpcEntity n)) return null;
        ZC c = ZONES.computeIfAbsent(m, k -> new ZC());
        long t = m.level().getGameTime();
        if (t - c.at >= 40) { c.at = t; c.z = ZoneData.forNpc(n); }
        return c.z;
    }

    static boolean ignored(LivingEntity t) {
        return t == null || !t.isAlive() || (t instanceof Player p && (p.isCreative() || p.isSpectator()));
    }

    /** можно ли начать бой с кандидатом, которого ванильная цель нашла в прямой видимости (вызывается раз в ~0,5 с) */
    public static boolean notice(Mob m, LivingEntity c) {
        AiConfig.ensure();
        if (ignored(c)) return false;
        Zone z = zone(m);
        boolean hurtBy = m.getLastHurtByMob() == c && m.tickCount - m.getLastHurtByMobTimestamp() < 200;
        if (!hurtBy && z != null && z.distXZ(c.position()) > z.limit() + AiConfig.engage) return false;
        if (hurtBy) return true;
        if (Smoke.blocks(m.level(), m.getEyePosition(), c.getEyePosition())) return false;          // сквозь дым не видно
        if (m instanceof NpcEntity n && Intel.about(n, c, 200) != null) return true;     // отряд уже знает про него
        Aw a = AWARE.computeIfAbsent(m, k -> new Aw());
        long now = m.level().getGameTime();
        if (a.id != c.getId()) { a.v = 0; a.id = c.getId(); }
        else if (now - a.at > 30) a.v *= (float) Math.pow(0.5, (now - a.at) / 30.0);   // давно не видел — шкала спала
        a.at = now;
        double d = m.distanceTo(c);
        float g = d < 6 ? 1.2f : d < 12 ? 0.75f : d < 24 ? 0.4f : 0.22f;
        // конус зрения: угол между взглядом и направлением на цель
        Vec3 look = Vec3.directionFromRotation(0, m.getYHeadRot());
        Vec3 to = c.position().subtract(m.position()).multiply(1, 0, 1);
        double cos = to.lengthSqr() < 1e-4 ? 1 : look.dot(to.normalize());
        if (cos < Math.cos(Math.toRadians(AiConfig.fov / 2))) g *= d < 4 ? 0.6f : 0.15f;
        if (c.isCrouching()) g *= 0.5f;
        double v = c.getDeltaMovement().horizontalDistanceSqr();
        if (c.isSprinting()) g *= 1.8f; else if (v > 0.003) g *= 1.3f;
        int light = m.level().getMaxLocalRawBrightness(BlockPos.containing(c.getEyePosition()));
        if (light < 5) g *= 0.5f;
        if (m instanceof NpcEntity n && Intel.suspicion(n, 200) != null) g *= 1.6f;       // уже настороже
        if (AiConfig.hard()) g *= 1.35f;
        if (AiConfig.foliage && d > 5) g *= hidden(m, c);
        g *= AiConfig.detect / 100f;
        a.v += g;
        if (a.v >= 1f) { a.v = 0; return true; }
        if (a.v > 0.25f) {                                                                // «что там?» — повернуться и насторожиться
            m.getLookControl().setLookAt(c, 30f, 30f);
            if (m instanceof NpcEntity n) Intel.suspect(n, c.position());
        }
        return false;
    }


    /** трава и кусты (блоки без столкновений, но с моделью) у самой цели: присевшего за ними почти не видно, стоящего — чуть хуже */
    static float hidden(Mob m, LivingEntity c) {
        Vec3 a = c.position().add(0, c.getBbHeight() * 0.5, 0), dir = m.getEyePosition().subtract(a).normalize();
        int n = 0;
        BlockPos last = null;
        for (double s = 0; s <= 4; s += 0.5) {
            BlockPos p = BlockPos.containing(a.add(dir.scale(s)));
            if (p.equals(last)) continue;
            last = p;
            var st = m.level().getBlockState(p);
            if (!st.isAir() && st.getFluidState().isEmpty() && st.getCollisionShape(m.level(), p).isEmpty() && !st.getShape(m.level(), p).isEmpty()) n++;
        }
        return n == 0 ? 1f : c.isCrouching() ? (n == 1 ? 0.45f : 0.2f) : n >= 2 ? 0.6f : 0.85f;
    }

    /** продолжать ли бой с текущей целью (для целей выбора врага и для мозга) */
    public static boolean keep(Mob m, LivingEntity t) {
        AiConfig.ensure();
        if (ignored(t) || !m.canAttack(t)) return false;
        long now = m.level().getGameTime();
        Zone z = zone(m);
        boolean hurtBy = m.getLastHurtByMob() == t && m.tickCount - m.getLastHurtByMobTimestamp() < 100;
        if (z != null && !hurtBy && z.distXZ(t.position()) > z.limit() + AiConfig.engage + 8) return false; // ушёл с территории
        long[] s = SEEN.computeIfAbsent(m, k -> new long[] { now, -1 });
        if (s[1] != t.getId()) { s[0] = now; s[1] = t.getId(); }
        if (m.getSensing().hasLineOfSight(t) && !Smoke.blocks(m.level(), m.getEyePosition(), t.getEyePosition())) {
            s[0] = now;
            if (m instanceof NpcEntity n) Intel.report(n, t, t.position(), true);
            return true;
        }
        long last = s[0];
        if (m instanceof NpcEntity n) { Intel.Info i = Intel.about(n, t, 20 * 600); if (i != null) last = Math.max(last, i.at); }
        boolean home = z == null || z.inside(t.position(), z.limit());
        long mem = (long) ((home ? AiConfig.memory : AiConfig.memoryOut) * 20);
        if (now - last < mem) return true;
        if (m instanceof NpcEntity n) Intel.forget(n, t);
        return false;
    }

    /** сколько тиков назад сам НПС видел цель */
    public static long sinceSeen(Mob m) { long[] s = SEEN.get(m); return s == null ? 1 << 20 : m.level().getGameTime() - s[0]; }

    static float clamp01(float v) { return Mth.clamp(v, 0, 1); }
    static UUID id(LivingEntity e) { return e.getUUID(); }
}
