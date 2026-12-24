package ru.tvink.stalraid;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.*;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.world.level.levelgen.Heightmap;

/** Что приходит от игрока: карта рейдов (всем) и редактор (только операторам). */
final class Actions {
    static void run(ServerPlayer p, String a, CompoundTag t) {
        MinecraftServer s = p.server; UUID me = p.getUUID(); String err = null;
        switch (a) {
            case "poll": Net.to(p, "map", lobby(p)); return;
            case "invite": err = Party.invite(s, p, t.getUUID("u")); break;
            case "answer": err = Party.answer(s, p, t.getUUID("u"), t.getBoolean("yes")); break;
            case "leave": Party.leave(me); break;
            case "ready": { Party q = Party.of(me); if (q != null) { if (!q.ready.remove(me)) q.ready.add(me); } break; }
            case "pick": { Party q = Party.of(me); if (q != null && q.leader.equals(me)) { String l = t.getString("loc"); if (!l.equals(q.loc) || q.pvp != t.getBoolean("pvp")) q.ready.clear(); q.loc = l; q.pvp = t.getBoolean("pvp"); } break; }
            case "go": err = go(p, t.getString("loc"), t.getBoolean("pvp")); if (err == null) return; break;
            default: if (StalRaid.editor(p)) edit(p, a, t); return;
        }
        if (err != null) { CompoundTag n = new CompoundTag(); n.putString("m", err); Net.to(p, "err", n); } Net.to(p, "map", lobby(p));
    }
    static boolean atBase(ServerPlayer p) { RaidData d = RaidData.get(p.server); return !Worlds.isRaid(p.level()) && (d.bx1 <= d.bx0 || p.level() == p.server.overworld() && d.inBase(p.getX(), p.getZ()) || StalRaid.editor(p)); }
    static String go(ServerPlayer p, String loc, boolean pvp) {
        if (!atBase(p)) return "В рейд уходят только с базы"; Party q = Party.of(p.getUUID()); List<ServerPlayer> team = new ArrayList<>(); team.add(p);
        if (q != null) { if (!q.leader.equals(p.getUUID())) return "Начинает командир отряда"; for (UUID u : q.members) { if (u.equals(p.getUUID())) continue; ServerPlayer x = p.server.getPlayerList().getPlayer(u); if (x == null) return "Не весь отряд в сети"; if (!q.ready.contains(u)) return x.getGameProfile().getName() + " ещё не готов"; if (!atBase(x)) return x.getGameProfile().getName() + " не на базе"; team.add(x); } }
        return Raids.enter(p.server, team, loc, pvp);
    }
    static CompoundTag lobby(ServerPlayer p) {
        MinecraftServer s = p.server; RaidData d = RaidData.get(s); CompoundTag n = new CompoundTag(); ListTag ls = new ListTag();
        for (RaidData.Loc l : d.locs.values()) { boolean ok = l.open && l.problem() == null; if (!ok && !StalRaid.editor(p)) continue; CompoundTag q = l.save(false); q.putBoolean("ok", ok); if (!ok) q.putString("why", l.open ? l.problem() : "закрыта");
            for (boolean v : new boolean[]{false, true}) { Raids.Session x = Raids.session(l.id, v); String k = v ? "s1" : "s0"; CompoundTag c = new CompoundTag(); if (x != null) { c.putInt("n", x.run.size()); c.putInt("left", x.left(s)); c.putInt("join", Math.max(0, l.join * 1200 - (s.getTickCount() - x.start))); } q.put(k, c); } ls.add(q); }
        n.put("locs", ls); n.putBoolean("base", atBase(p)); n.putBoolean("hasBase", d.hasBase); n.putLong("bp", d.base.asLong()); n.putBoolean("raid", Raids.of(p.getUUID()) != null); n.putBoolean("op", StalRaid.editor(p));
        Party q = Party.of(p.getUUID()); ListTag m = new ListTag(); if (q != null) { for (UUID u : q.members) { ServerPlayer x = s.getPlayerList().getPlayer(u); CompoundTag c = new CompoundTag(); c.putUUID("u", u); c.putString("n", x == null ? "не в сети" : x.getGameProfile().getName()); c.putBoolean("r", q.ready.contains(u)); c.putBoolean("l", u.equals(q.leader)); m.add(c); } n.putString("ploc", q.loc); n.putBoolean("ppvp", q.pvp); n.putBoolean("lead", q.leader.equals(p.getUUID())); } n.put("party", m);
        ListTag o = new ListTag(); for (ServerPlayer x : s.getPlayerList().getPlayers()) if (x != p && (q == null || !q.members.contains(x.getUUID()))) { CompoundTag c = new CompoundTag(); c.putUUID("u", x.getUUID()); c.putString("n", x.getGameProfile().getName()); c.putBoolean("raid", Raids.of(x.getUUID()) != null); o.add(c); } n.put("online", o);
        ListTag iv = new ListTag(); for (UUID u : Party.INV.getOrDefault(p.getUUID(), new LinkedHashSet<>())) { ServerPlayer x = s.getPlayerList().getPlayer(u); if (x == null) continue; CompoundTag c = new CompoundTag(); c.putUUID("u", u); c.putString("n", x.getGameProfile().getName()); iv.add(c); } n.put("inv", iv); return n;
    }

    // ------------------------------------------------------------------ редактор
    static void edit(ServerPlayer p, String a, CompoundTag t) {
        MinecraftServer s = p.server; RaidData d = RaidData.get(s); RaidData.Loc l = d.locs.get(t.getString("loc")); boolean ex = t.getBoolean("exit"), fo = t.getBoolean("foe"); List<RaidData.Pt> L = l == null ? List.of() : fo ? l.foes : ex ? l.exits : l.spawns; int i = t.getInt("i"); RaidData.Pt q = i >= 0 && i < L.size() ? L.get(i) : null; ServerLevel w = p.serverLevel();
        switch (a) {
            case "e_get": break;
            case "e_new": { RaidData.Loc n = new RaidData.Loc(); n.id = d.newId(); if (!t.getString("name").isEmpty()) n.name = t.getString("name"); int[] r = t.getIntArray("a"); if (r.length == 4) area(n, r); d.locs.put(n.id, n); CompoundTag c = new CompoundTag(); c.putString("loc", n.id); Net.to(p, "e_sel", c); break; }
            case "e_del": if (l != null) d.locs.remove(l.id); break;
            case "e_loc": if (l != null) { if (t.contains("name")) l.name = cut(t.getString("name"), 32); if (t.contains("desc")) l.desc = cut(t.getString("desc"), 160); if (t.contains("diff")) l.diff = lim(t.getInt("diff"), 1, 5); if (t.contains("min")) l.minutes = lim(t.getInt("min"), 5, 180); if (t.contains("join")) l.join = lim(t.getInt("join"), 1, 180);
                if (t.contains("pve")) l.pve = t.getBoolean("pve"); if (t.contains("pvp")) l.pvp = t.getBoolean("pvp"); if (t.contains("open")) l.open = t.getBoolean("open"); if (t.contains("blow")) l.blow = lim(t.getInt("blow"), 0, 100); if (t.contains("heli")) l.heli = lim(t.getInt("heli"), 0, 100); if (t.contains("wander")) l.wander = t.getBoolean("wander"); if (t.contains("a")) area(l, t.getIntArray("a")); } break;
            case "e_corner": { boolean two = t.getBoolean("b"); BlockPos b = BlockPos.of(t.getLong("p")); if (l == null) { if (two) { d.bx1 = b.getX(); d.bz1 = b.getZ(); } else { d.bx0 = b.getX(); d.bz0 = b.getZ(); } if (d.bx1 < d.bx0) { int k = d.bx0; d.bx0 = d.bx1; d.bx1 = k; } if (d.bz1 < d.bz0) { int k = d.bz0; d.bz0 = d.bz1; d.bz1 = k; } } else area(l, two ? new int[]{l.x0, l.z0, b.getX(), b.getZ()} : new int[]{b.getX(), b.getZ(), l.x1, l.z1}); break; }
            case "e_add": if (l != null) { RaidData.Pt n = new RaidData.Pt(); BlockPos b = BlockPos.of(t.getLong("p")); if (t.getBoolean("top")) b = top(w, b); n.p = b; n.yaw = t.contains("yaw") ? t.getFloat("yaw") : (float) Math.toDegrees(Math.atan2(-((l.x0 + l.x1) / 2.0 - b.getX()), (l.z0 + l.z1) / 2.0 - b.getZ())); n.name = (fo ? "Враги " : ex ? "Выход " : "Высадка ") + (L.size() + 1); if (fo) { n.r = 8; if (Foes.title(t.getString("what")) != null) n.what = t.getString("what"); n.n = Foes.count(n.what); } L.add(n); CompoundTag c = new CompoundTag(); c.putString("loc", l.id); c.putBoolean("exit", ex); c.putBoolean("foe", fo); c.putInt("i", L.size() - 1); Net.to(p, "e_sel", c); } break;
            case "e_rm": if (q != null) L.remove(i); break;
            case "e_pt": if (q != null) { if (t.contains("name")) q.name = cut(t.getString("name"), 32); if (t.contains("type")) q.type = t.getString("type"); if (t.contains("param")) q.param = lim(t.getInt("param"), 0, 10_000_000); if (t.contains("r")) q.r = lim(t.getInt("r"), 1, fo ? 40 : 20); if (t.contains("what") && Foes.title(t.getString("what")) != null) { q.what = t.getString("what"); q.n = Foes.count(q.what); } if (t.contains("n")) q.n = lim(t.getInt("n"), 1, 16); if (t.contains("ch")) q.chance = lim(t.getInt("ch"), 5, 100); if (t.contains("yaw")) q.yaw = t.getFloat("yaw"); if (t.contains("p")) { BlockPos b = BlockPos.of(t.getLong("p")); q.p = t.getBoolean("top") ? top(w, b) : b; } if (t.contains("sw")) q.sw = BlockPos.of(t.getLong("sw")); } break;
            case "e_tp": if (q != null) p.teleportTo(p.serverLevel(), q.p.getX() + .5, q.p.getY(), q.p.getZ() + .5, q.yaw, 0); else if (t.contains("p")) { BlockPos b = top(w, BlockPos.of(t.getLong("p"))); p.teleportTo(w, b.getX() + .5, b.getY(), b.getZ() + .5, p.getYRot(), p.getXRot()); } else if (t.getBoolean("base") && d.hasBase) Raids.toBase(p); return;
            case "e_preset": preset(d); break;
            case "e_auto": if (l != null && l.hasArea()) auto(w, l); break;
            case "e_base": if (w != s.overworld()) { StalRaid.say(p, "§cБаза ставится только в основном мире"); break; } d.hasBase = true; d.base = p.blockPosition(); d.baseYaw = p.getYRot(); break;
            case "e_lock": d.locked = !d.locked; break;
            case "e_barea": { int[] r = t.getIntArray("a"); d.bx0 = Math.min(r[0], r[2]); d.bx1 = Math.max(r[0], r[2]); d.bz0 = Math.min(r[1], r[3]); d.bz1 = Math.max(r[1], r[3]); break; }
            case "e_foes": if (l != null && l.hasArea()) Foes.auto(s.overworld(), l); break;
            case "e_leave": if (Raids.of(p.getUUID()) != null) { Raids.of(p.getUUID()).run.remove(p.getUUID()); } if (Worlds.isRaid(p.level())) Raids.toBase(p); Net.to(p, "end", new CompoundTag()); return;
            default: return;
        }
        if (!a.equals("e_get")) { d.setDirty(); Worlds.remember(s); } sendAll(s);
    }
    static void preset(RaidData d) { if (d.locs.keySet().stream().allMatch(k -> k.equals("quarry"))) for (Object[] o : PRESET) { RaidData.Loc n = new RaidData.Loc(); n.id = d.newId(); n.name = (String) o[0]; n.diff = (int) o[1]; area(n, (int[]) o[2]); n.desc = (String) o[3]; d.locs.put(n.id, n); } }
    /** /raid setup: заготовки локаций и точки там, где их ещё нет */
    static int setup(MinecraftServer s) { RaidData d = RaidData.get(s); preset(d); int n = 0; for (RaidData.Loc l : d.locs.values()) if (l.hasArea() && l.spawns.isEmpty() && l.exits.isEmpty()) { auto(s.overworld(), l); n++; } for (RaidData.Loc l : d.locs.values()) if (l.hasArea() && l.foes.isEmpty()) Foes.auto(s.overworld(), l); d.setDirty(); Worlds.remember(s); sendAll(s); return n; }
    static final Object[][] PRESET = {
        {"Луговое", 1, new int[]{-900, 200, -300, 690}, "Брошенная деревня среди полей. Избы, сараи, огороды."}, {"Привал", 2, new int[]{-860, -660, -480, -280}, "Лагерь в глухом лесу. Мало света, много деревьев."}, {"В/ч 12-07", 3, new int[]{470, -460, 900, -60}, "Воинская часть за бетонным забором."},
        {"НИИ «Горизонт»", 4, new int[]{-440, -850, 100, -360}, "Научный институт на севере. Лучшая техника и хуже всего выходы."}, {"Красный молот", 4, new int[]{440, 180, 1000, 750}, "Завод: цеха, краны, железная дорога."}, {"Лагерь учёных", 2, new int[]{-60, 490, 330, 820}, "Полевой лагерь и болота вокруг."}};
    /** быстро для пробы: 6 высадок и 4 выхода по краям локации, на суше */
    static final String[] SIDES = {"Южный выход", "Юго-западный выход", "Западный выход", "Северо-западный выход", "Северный выход", "Северо-восточный выход", "Восточный выход", "Юго-восточный выход"};
    static void auto(ServerLevel w, RaidData.Loc l) {
        int cx = (l.x0 + l.x1) / 2, cz = (l.z0 + l.z1) / 2; double rx = (l.x1 - l.x0) / 2.0 - 14, rz = (l.z1 - l.z0) / 2.0 - 14; l.spawns.clear(); l.exits.clear();
        for (int k = 0; k < 10; k++) for (int tr = 0; tr < 14; tr++) {
            double a = Math.PI * 2 * (k + (tr % 5 - 2) * .14) / 10, f = 1 - .05 * tr, c = Math.cos(a), s = Math.sin(a), m = Math.max(Math.abs(c), Math.abs(s)); BlockPos b = top(w, new BlockPos((int) (cx + rx * f * c / m), 0, (int) (cz + rz * f * s / m)));
            var st = w.getBlockState(b.below()); if (!w.getFluidState(b.below()).isEmpty() || !w.getFluidState(b).isEmpty() || st.is(net.minecraft.tags.BlockTags.LEAVES) || st.is(net.minecraft.tags.BlockTags.LOGS)) continue;
            boolean ex = k % 5 == 1 || k % 5 == 3; List<RaidData.Pt> L = ex ? l.exits : l.spawns; RaidData.Pt q = new RaidData.Pt(); q.p = b; q.yaw = (float) Math.toDegrees(Math.atan2(-(cx - b.getX()), cz - b.getZ())); q.name = ex ? SIDES[(int) Math.floor(((q.yaw + 180 + 360 + 22.5) % 360) / 45)] : "Высадка " + (L.size() + 1); if (ex && L.size() == 3) { q.type = "chance"; q.param = 50; } L.add(q); break;
        }
    }
    static void sendAll(MinecraftServer s) { for (ServerPlayer x : s.getPlayerList().getPlayers()) if (StalRaid.editor(x)) sendEdit(x); }
    static void sendEdit(ServerPlayer p) { CompoundTag n = RaidData.get(p.server).toNbt(true); for (Tag q : n.getList("locs", 10)) { CompoundTag c = (CompoundTag) q; RaidData.Loc l = RaidData.get(p.server).locs.get(c.getString("id")); c.putBoolean("ready", Worlds.ready(l)); String e = l.problem(); if (e != null) c.putString("why", e); } Net.to(p, "edit", n); }
    static void area(RaidData.Loc l, int[] r) { if (r.length < 4) return; l.x0 = Math.min(r[0], r[2]); l.x1 = Math.max(r[0], r[2]); l.z0 = Math.min(r[1], r[3]); l.z1 = Math.max(r[1], r[3]); }
    static BlockPos top(ServerLevel w, BlockPos b) { w.getChunk(b); return w.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, b); }
    static int lim(int v, int a, int b) { return Math.max(a, Math.min(b, v)); }
    static String cut(String s, int n) { return s.length() > n ? s.substring(0, n) : s; }
}
