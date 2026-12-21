package ru.tvink.stalnpc.ai;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.NpcEntity;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Общая память отряда (как рация у групп в Tarkov): кого видели/слышали и где, и что показалось подозрительным.
 * Ключ — отряд; у одиночки — он сам. Видел один — знают все; потеряли из виду — помнят последнее место.
 */
public final class Intel {
    private Intel() {}

    public static final class Info {
        public UUID enemy;
        public Vec3 pos;          // последнее известное место врага
        public long at;           // когда узнали (видели или слышали)
        public long seenAt = -100000;
        public boolean seen;      // последнее — видели (а не слышали)
    }

    public static final class Suspect {
        public Vec3 pos; public long at;
    }

    private static final Map<String, Info> ENEMY = new HashMap<>();
    private static final Map<String, Suspect> SUSPECT = new HashMap<>();
    private static final Map<String, Long> BLAST = new HashMap<>();

    /** НПС закинул гранату в помещение: взорвётся в тик at — остальные штурмующие ждут её и заходят следом */
    public static void breachThrown(NpcEntity n, long at) { BLAST.put(key(n), at); }
    /** тик взрыва гранаты отряда, если она ещё не взорвалась или взорвалась только что (−1 — нет) */
    public static long breachBlast(NpcEntity n) { Long t = BLAST.get(key(n)); return t == null || now(n) > t + 40 ? -1 : t; }

    // ---- координатор отряда: одна граната на отряд раз в 6 с (не закидывать всем сразу) ----
    private static final Map<String, Long> NADE = new HashMap<>();
    public static boolean grenadeFree(NpcEntity n) { Long t = NADE.get(key(n)); return t == null || now(n) - t > 120; }
    public static void grenadeUsed(NpcEntity n) { NADE.put(key(n), now(n)); }
    private static final Map<String, Long> SMOKE = new HashMap<>();
    public static boolean smokeFree(NpcEntity n) { Long t = SMOKE.get(key(n)); return t == null || now(n) - t > 240; }
    public static void smokeUsed(NpcEntity n) { SMOKE.put(key(n), now(n)); }

    public static String key(NpcEntity n) {
        String s = n.getSquad();
        return s == null || s.isEmpty() ? "n:" + n.getUUID() : "s:" + n.level().dimension().location() + ":" + s;
    }

    static long now(NpcEntity n) { return n.level().getGameTime(); }

    /** НПС видит/слышит врага — запомнить на весь отряд */
    public static void report(NpcEntity n, LivingEntity e, Vec3 pos, boolean seen) {
        Info i = ENEMY.computeIfAbsent(key(n), k -> new Info());
        long t = now(n);
        if (i.enemy != null && !i.enemy.equals(e.getUUID()) && t - i.at < 100 && !seen) return; // не сбивать свежего врага шорохом другого
        i.enemy = e.getUUID(); i.pos = pos; i.at = t; i.seen = seen;
        if (seen) i.seenAt = t;
    }

    /** что отряд знает про этого врага (null — ничего свежего за maxAge тиков) */
    public static Info about(NpcEntity n, LivingEntity e, long maxAge) {
        Info i = ENEMY.get(key(n));
        if (i == null || i.enemy == null || !i.enemy.equals(e.getUUID()) || now(n) - i.at > maxAge) return null;
        return i;
    }

    /** самое свежее, что отряд знает про любого врага */
    public static Info latest(NpcEntity n, long maxAge) {
        Info i = ENEMY.get(key(n));
        return i == null || i.enemy == null || now(n) - i.at > maxAge ? null : i;
    }

    public static void forget(NpcEntity n, LivingEntity e) {
        Info i = ENEMY.get(key(n));
        if (i != null && i.enemy != null && i.enemy.equals(e.getUUID())) i.enemy = null;
    }

    /** показалось: шорох, силуэт вдали — сходить проверить */
    public static void suspect(NpcEntity n, Vec3 pos) {
        Suspect s = SUSPECT.computeIfAbsent(key(n), k -> new Suspect());
        s.pos = pos; s.at = now(n);
    }

    public static Suspect suspicion(NpcEntity n, long maxAge) {
        Suspect s = SUSPECT.get(key(n));
        return s == null || s.pos == null || now(n) - s.at > maxAge ? null : s;
    }

    public static void clearSuspicion(NpcEntity n) { Suspect s = SUSPECT.get(key(n)); if (s != null) s.pos = null; }

    // ---- тела после боя (осмотреть) ----
    private static final Map<String, Suspect> CORPSE = new HashMap<>();
    public static void corpse(NpcEntity n, Vec3 pos) { Suspect s = CORPSE.computeIfAbsent(key(n), k -> new Suspect()); s.pos = pos; s.at = now(n); }
    public static Suspect corpseFor(NpcEntity n, long maxAge) {
        Suspect s = CORPSE.get(key(n));
        return s == null || s.pos == null || now(n) - s.at > maxAge ? null : s;
    }
    public static void corpseDone(NpcEntity n) { Suspect s = CORPSE.get(key(n)); if (s != null) s.pos = null; }
}
