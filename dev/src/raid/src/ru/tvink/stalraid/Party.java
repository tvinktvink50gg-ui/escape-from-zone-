package ru.tvink.stalraid;

import java.util.*;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

/** Отряды: командир зовёт, остальные принимают и жмут «Готов». */
public final class Party {
    public UUID leader; public final LinkedHashSet<UUID> members = new LinkedHashSet<>(); public final Set<UUID> ready = new HashSet<>();
    public String loc = ""; public boolean pvp;
    static final Map<UUID, Party> OF = new HashMap<>(); static final Map<UUID, LinkedHashSet<UUID>> INV = new HashMap<>();   // кого → кто зовёт
    public static final int MAX = 5;

    static Party of(UUID u) { return OF.get(u); }
    static Party make(UUID u) { return OF.computeIfAbsent(u, k -> { Party p = new Party(); p.leader = u; p.members.add(u); return p; }); }
    static void leave(UUID u) {
        Party p = OF.remove(u); if (p == null) return; p.members.remove(u); p.ready.remove(u);
        if (p.members.size() <= 1) { for (UUID m : p.members) OF.remove(m); return; } if (p.leader.equals(u)) { p.leader = p.members.iterator().next(); p.ready.remove(p.leader); }
    }
    static String invite(MinecraftServer s, ServerPlayer from, UUID who) {
        ServerPlayer t = s.getPlayerList().getPlayer(who); if (t == null || who.equals(from.getUUID())) return "Игрока нет в сети"; if (Raids.runner(who) != null) return t.getGameProfile().getName() + " сейчас в рейде";
        Party p = make(from.getUUID()); if (!p.leader.equals(from.getUUID())) return "Звать может только командир"; if (p.members.size() >= MAX) return "В отряде уже " + MAX + " человек";
        INV.computeIfAbsent(who, k -> new LinkedHashSet<>()).add(from.getUUID()); StalRaid.say(t, "§e" + from.getGameProfile().getName() + "§f зовёт тебя в отряд. Открой карту рейдов, чтобы ответить"); return null;
    }
    static String answer(MinecraftServer s, ServerPlayer me, UUID from, boolean yes) {
        Set<UUID> q = INV.get(me.getUUID()); if (q == null || !q.remove(from)) return "Приглашение устарело"; if (!yes) return null;
        Party p = OF.get(from); if (p == null || !p.leader.equals(from)) return "Отряд уже распался"; if (p.members.size() >= MAX) return "Отряд уже полон";
        leave(me.getUUID()); INV.remove(me.getUUID()); p.members.add(me.getUUID()); OF.put(me.getUUID(), p);
        for (UUID m : p.members) { ServerPlayer x = s.getPlayerList().getPlayer(m); if (x != null && x != me) StalRaid.say(x, "§a" + me.getGameProfile().getName() + "§f в отряде"); } return null;
    }
    static void quit(UUID u) { leave(u); INV.remove(u); INV.values().forEach(v -> v.remove(u)); }
}
