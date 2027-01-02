package ru.tvink.stalraid;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.nbt.*;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.sounds.*;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import org.joml.Vector3f;

/** Ход рейда. Сессия = локация + режим: первый вошёл — пошло время, остальные могут войти, пока открыт вход. */
public final class Raids {
    public static final int HOLD = 8 * 20, OUT = 10 * 20;
    public static class Runner {
        public UUID id; public String name; public RaidData.Pt spawn; public final List<RaidData.Pt> exits = new ArrayList<>(); public Party party; public Set<UUID> squad = Set.of();
        public Stats stat; public int hold, out; RaidData.Pt at; public final Set<RaidData.Pt> paid = new HashSet<>();
    }
    public static class Session {
        public RaidData.Loc loc; public boolean pvp; public int start, end; public final long id = System.currentTimeMillis(); public final Map<UUID, Runner> run = new LinkedHashMap<>(); public final Set<RaidData.Pt> lit = new HashSet<>(); int warned = 99; public final Set<RaidData.Pt> done = new HashSet<>(); public int blowAt = -1, blowT = -1, heliAt = -1, wanderAt; public BlockPos crate; public int crateT;
        public int left(MinecraftServer s) { return Math.max(0, end - s.getTickCount()); }
        public boolean canJoin(MinecraftServer s) { return s.getTickCount() - start <= loc.join * 1200; }
    }
    static final Map<String, Session> ALL = new LinkedHashMap<>();
    static final Map<UUID, String> LOST = new HashMap<>();                  // вышел из игры и не успел: при входе — «пропал без вести»

    static String key(String loc, boolean pvp) { return loc + (pvp ? "/pvp" : "/pve"); }
    public static Session session(String loc, boolean pvp) { return ALL.get(key(loc, pvp)); }
    public static Session of(UUID u) { for (Session s : ALL.values()) if (s.run.containsKey(u)) return s; return null; }
    public static Runner runner(UUID u) { Session s = of(u); return s == null ? null : s.run.get(u); }

    /** номер рейда, идущего в этом месте: по нему ящики решают, что пора наполниться заново; 0 — рейда нет */
    public static long epoch(ServerLevel w, int x, int z) { boolean v = w.dimension() == Worlds.PVP; for (Session s : ALL.values()) if (s.pvp == v && s.loc.inside(x, z, 16)) return s.id; return 0; }
    /** войти в рейд; null — всё хорошо, иначе причина отказа */
    public static String enter(MinecraftServer srv, List<ServerPlayer> team, String id, boolean pvp) {
        RaidData d = RaidData.get(srv); RaidData.Loc l = d.locs.get(id); if (l == null) return "Локации больше нет"; if (!l.open) return "Локация закрыта"; if (l.problem() != null) return "Локация не готова: " + l.problem();
        if (pvp ? !l.pvp : !l.pve) return "Здесь нет такого режима"; if (!Worlds.prepare(srv, l)) return "Карта локации ещё не скопирована: перезапусти сервер (в одиночной — выйди в меню и зайди снова)";
        ServerLevel w = Worlds.level(srv, pvp); if (w == null) return "Мир рейда не загрузился"; for (ServerPlayer p : team) if (of(p.getUUID()) != null) return p.getGameProfile().getName() + " уже в рейде";
        Session s = session(id, pvp); RandomSource rnd = w.random;
        if (s != null && !s.canJoin(srv)) return "Вход закрыт, рейд закончится через " + (s.left(srv) / 1200 + 1) + " мин";
        if (s == null) {
            s = new Session(); s.loc = l; s.pvp = pvp; s.start = srv.getTickCount(); s.end = s.start + l.minutes * 1200; ALL.put(key(id, pvp), s); Events.plan(s, rnd);
            for (RaidData.Pt e : l.exits) if (e.type.equals("chance") && rnd.nextInt(100) < (e.param <= 0 ? 50 : e.param)) s.lit.add(e);
        }
        RaidData.Pt sp = pickSpawn(s, w, rnd); Party party = team.size() > 1 ? Party.of(team.get(0).getUUID()) : null; Set<UUID> squad = new HashSet<>(); for (ServerPlayer p : team) squad.add(p.getUUID());
        List<RaidData.Pt> ex = pickExits(l, sp, s); int i = 0;
        for (ServerPlayer p : team) {
            Runner r = new Runner(); r.stat = new Stats(p); r.id = p.getUUID(); r.name = p.getGameProfile().getName(); r.spawn = sp; r.exits.addAll(ex); r.party = party; r.squad = squad; s.run.put(r.id, r);
            BlockPos q = place(w, sp.p, i++); p.stopRiding(); p.closeContainer(); p.teleportTo(w, q.getX() + .5, q.getY(), q.getZ() + .5, sp.yaw, 0); p.fallDistance = 0; p.invulnerableTime = 100;
            Net.to(p, "raid", hud(srv, s, r, true)); w.playSound(null, p.blockPosition(), SoundEvents.ARMOR_EQUIP_LEATHER, SoundSource.PLAYERS, 1, .8f);
        }
        if (party != null) party.ready.clear(); StalRaid.LOG.info("[рейды] {} ({}) входят: {} высадка «{}» выходов {}", l.name, pvp ? "ПвП" : "ПвЕ", squad.size(), sp.name, ex.size()); return null;
    }

    /** подальше от чужих, иначе случайно */
    static RaidData.Pt pickSpawn(Session s, ServerLevel w, RandomSource r) {
        List<RaidData.Pt> c = new ArrayList<>(s.loc.spawns); if (c.size() == 1) return c.get(0); double[] v = new double[c.size()];
        for (int i = 0; i < c.size(); i++) { double m = 1e9; for (Runner q : s.run.values()) { ServerPlayer p = w.getServer().getPlayerList().getPlayer(q.id); if (p != null && p.level() == w) m = Math.min(m, Math.sqrt(p.blockPosition().distSqr(c.get(i).p))); } v[i] = m; }
        double best = Arrays.stream(v).max().orElse(0), lim = Math.min(best, 80); List<RaidData.Pt> ok = new ArrayList<>(); for (int i = 0; i < c.size(); i++) if (v[i] >= lim) ok.add(c.get(i)); return ok.get(r.nextInt(ok.size()));
    }
    /** выходы — на дальней стороне от высадки; хотя бы два, и хотя бы один обычный */
    static List<RaidData.Pt> pickExits(RaidData.Loc l, RaidData.Pt sp, Session s) {
        List<RaidData.Pt> a = new ArrayList<>(l.exits); a.sort(Comparator.comparingDouble(e -> -e.p.distSqr(sp.p))); double far = Math.sqrt(a.get(0).p.distSqr(sp.p)); List<RaidData.Pt> o = new ArrayList<>();
        for (RaidData.Pt e : a) if (o.size() < 2 || Math.sqrt(e.p.distSqr(sp.p)) >= far * .55) o.add(e);
        if (o.stream().noneMatch(e -> e.type.equals("open"))) for (RaidData.Pt e : a) if (e.type.equals("open")) { o.add(e); break; }
        for (RaidData.Pt e : a) if (o.stream().filter(x -> !x.type.equals("chance") || s.lit.contains(x)).count() < 2 && !o.contains(e) && !e.type.equals("chance")) o.add(e); return o;   // закрытый сегодня выход не считается
    }
    static final int[][] RING = {{0, 0}, {2, 0}, {-2, 0}, {0, 2}, {0, -2}, {2, 2}, {-2, -2}};
    static BlockPos place(ServerLevel w, BlockPos c, int i) {
        BlockPos b = c.offset(RING[i % RING.length][0], 0, RING[i % RING.length][1]);
        for (int dy : new int[]{0, 1, -1, 2, -2}) { BlockPos q = b.above(dy); if (free(w, q) && free(w, q.above()) && !w.getBlockState(q.below()).getCollisionShape(w, q.below()).isEmpty()) return q; } return c;
    }
    static boolean free(ServerLevel w, BlockPos p) { return w.getBlockState(p).getCollisionShape(w, p).isEmpty() && w.getFluidState(p).isEmpty(); }

    /** почему через выход сейчас нельзя; null — можно */
    static String closed(MinecraftServer srv, Session s, Runner r, RaidData.Pt e, ServerPlayer p) {
        switch (e.type) {
            case "chance": return s.lit.contains(e) ? null : "Сегодня закрыт";
            case "pay": return r.paid.contains(e) || Cash.total(p) >= e.param ? null : "Нужно " + Cash.fmt(e.param);
            case "switch": return power(srv, s, e) ? null : "Нет питания: найди рубильник";
            default: return null;
        }
    }
    static boolean power(MinecraftServer srv, Session s, RaidData.Pt e) {
        if (e.sw == null) return true; ServerLevel w = Worlds.level(srv, s.pvp); if (w == null || !w.isLoaded(e.sw)) return s.lit.contains(e); BlockState b = w.getBlockState(e.sw);
        boolean on = b.hasProperty(BlockStateProperties.POWERED) && b.getValue(BlockStateProperties.POWERED); if (on) s.lit.add(e); else s.lit.remove(e); return on;
    }
    static RaidData.Pt exitAt(Runner r, ServerPlayer p) {
        for (RaidData.Pt e : r.exits) { double dx = p.getX() - e.p.getX() - .5, dz = p.getZ() - e.p.getZ() - .5; if (dx * dx + dz * dz <= (e.r + .5) * (e.r + .5) && Math.abs(p.getY() - e.p.getY()) < 4) return e; } return null;
    }

    static void tick(MinecraftServer srv) {
        int t = srv.getTickCount();
        for (Iterator<Session> it = ALL.values().iterator(); it.hasNext(); ) {
            Session s = it.next(); ServerLevel w = Worlds.level(srv, s.pvp); int left = s.left(srv); List<Runner> gone = new ArrayList<>();
            for (Runner r : new ArrayList<>(s.run.values())) {
                ServerPlayer p = srv.getPlayerList().getPlayer(r.id);
                if (p == null) { if (left == 0) { LOST.put(r.id, s.loc.name); gone.add(r); } continue; }
                if (p.level() != w) { gone.add(r); if (p.isAlive()) Net.to(p, "end", new CompoundTag()); continue; } if (!p.isAlive()) continue;
                if (left == 0) { gone.add(r); mia(p, s.loc.name); continue; }
                if (t % 2 == 0) exits(srv, s, r, p, gone); if (t % 20 == 0) bounds(s, r, p); if (t % 100 == 0) Net.to(p, "raid", hud(srv, s, r, false));
            }
            for (Runner r : gone) s.run.remove(r.id); if (w != null) { Foes.tick(srv, s, w); Events.tick(srv, s, w); }
            int m = left / 1200, k = m < 1 ? 1 : m < 5 ? 5 : m < 10 ? 10 : 99;
            if (k < s.warned) { s.warned = k; if (s.loc.minutes > k && left > 0) for (Runner r : s.run.values()) { ServerPlayer p = srv.getPlayerList().getPlayer(r.id); if (p != null) { StalRaid.say(p, "§cДо конца рейда " + k + " мин. Ищи выход"); p.playNotifySound(SoundEvents.NOTE_BLOCK_BASS.value(), SoundSource.MASTER, 1, .7f); } } }
            if (t % 8 == 0 && w != null) for (RaidData.Pt e : s.lit) if (e.type.equals("chance") && w.isLoaded(e.p)) w.sendParticles(new DustParticleOptions(new Vector3f(.25f, .8f, .3f), 3.5f), e.p.getX() + .5, e.p.getY() + 3, e.p.getZ() + .5, 14, .35, 2.2, .35, .01);
            if (s.run.isEmpty()) { it.remove(); if (w != null) Foes.clear(w, s); Events.over(s); StalRaid.LOG.info("[рейды] {} ({}) закончен", s.loc.name, s.pvp ? "ПвП" : "ПвЕ"); }
        }
    }
    static void exits(MinecraftServer srv, Session s, Runner r, ServerPlayer p, List<Runner> gone) {
        RaidData.Pt e = exitAt(r, p); if (e == null) { if (r.at != null) { r.at = null; r.hold = 0; Net.to(p, "hold", new CompoundTag()); } return; }
        String why = closed(srv, s, r, e, p); if (e != r.at) { r.at = e; r.hold = 0; } if (why == null) r.hold += 2; else r.hold = 0;
        if (r.hold >= HOLD) { if (e.type.equals("pay") && e.param > 0 && !Cash.take(p, e.param)) { r.hold = 0; return; } gone.add(r); out(p, s, e); return; }
        if (srv.getTickCount() % 4 == 0) { CompoundTag n = new CompoundTag(); n.putString("name", e.name); n.putInt("t", r.hold); n.putInt("max", HOLD); if (why != null) n.putString("why", why); else if (e.type.equals("pay") && e.param > 0) n.putString("note", "Проводник возьмёт " + Cash.fmt(e.param)); Net.to(p, "hold", n); }
    }
    static void bounds(Session s, Runner r, ServerPlayer p) {
        if (s.loc.inside(p.getX(), p.getZ(), 0) || p.isCreative() || p.isSpectator()) { if (r.out > 0) { r.out = 0; Net.to(p, "out", new CompoundTag()); } return; }
        r.out += 20; CompoundTag n = new CompoundTag(); n.putInt("s", Math.max(0, (OUT - r.out) / 20)); Net.to(p, "out", n);
        if (r.out > OUT) { p.hurt(p.damageSources().fellOutOfWorld(), 5); p.playNotifySound(SoundEvents.ARROW_HIT_PLAYER, SoundSource.PLAYERS, 1, .6f); }
    }

    static void out(ServerPlayer p, Session s, RaidData.Pt e) {
        int sec = (p.server.getTickCount() - s.start) / 20; Runner me = s.run.get(p.getUUID()); toBase(p, "out"); CompoundTag n = new CompoundTag(); if (me != null && me.stat != null) n.put("stat", me.stat.finish(p, s, "out", null)); n.putString("title", "Ты вышел из рейда"); n.putString("text", s.loc.name + " · " + e.name + " · " + sec / 60 + " мин " + sec % 60 + " с"); n.putBoolean("ok", true);
        Net.to(p, "end", n); StalRaid.LOG.info("[рейды] {} вышел через «{}»", p.getGameProfile().getName(), e.name);
    }
    static void mia(ServerPlayer p, String loc) { Session s0 = of(p.getUUID()); CompoundTag st = s0 != null && s0.run.get(p.getUUID()).stat != null ? s0.run.get(p.getUUID()).stat.finish(p, s0, "mia", null) : null;
        if (!p.isCreative()) { p.getInventory().clearContent(); Cash.clearCurios(p); try { Class.forName("ru.stalker.stalinv.Extra").getMethod("loseAll", net.minecraft.world.entity.player.Player.class).invoke(null, p); } catch (Throwable ignored) { } } toBase(p, "dead"); CompoundTag n = new CompoundTag(); n.putString("title", "Пропал без вести"); n.putString("text", loc + " · не успел выйти, всё с собой потеряно"); if (st != null) n.put("stat", st); Net.to(p, "end", n);
    }
    static final Map<UUID, CompoundTag> LAST = new HashMap<>();
    static void died(ServerPlayer p, net.minecraft.world.damagesource.DamageSource src) {
        Session s = of(p.getUUID()); if (s == null) return; Runner me = s.run.get(p.getUUID()); if (me.stat != null) LAST.put(p.getUUID(), me.stat.finish(p, s, "dead", src)); s.run.remove(p.getUUID()); CompoundTag n = new CompoundTag(); n.putString("title", "Ты погиб"); n.putString("text", s.loc.name + " · вещи остались на теле"); Net.to(p, "end", n); Events.sky(p, 0, 0); p.getPersistentData().putBoolean("stalraid_dead", true);
    }
    /** на базу (нет базы — на точку появления мира) */
    public static void toBase(ServerPlayer p) { toBase(p, "back"); }
    /** где на базе появиться: мод базы (stalbase) даёт {x, y, z, поворот} по поводу — new, dead, out, back; null — обычная точка */
    public static java.util.function.BiFunction<ServerPlayer, String, double[]> HOME;
    public static void toBase(ServerPlayer p, String why) {
        double[] v = HOME == null ? null : HOME.apply(p, why); if (v != null) { p.stopRiding(); p.closeContainer(); Events.sky(p, 0, 0); p.teleportTo(p.server.overworld(), v[0], v[1], v[2], (float) v[3], 0); p.fallDistance = 0; return; }
        RaidData d = RaidData.get(p.server); ServerLevel w = p.server.overworld(); BlockPos b = d.hasBase ? place(w, d.base, Math.floorMod(p.getUUID().hashCode(), RING.length)) : w.getSharedSpawnPos(); p.stopRiding(); p.closeContainer(); Events.sky(p, 0, 0); p.teleportTo(w, b.getX() + .5, b.getY(), b.getZ() + .5, d.baseYaw, 0); p.fallDistance = 0;
    }
    /** при входе на сервер */
    static void login(ServerPlayer p) {
        String l = LOST.remove(p.getUUID()); Session s = of(p.getUUID()); if (l != null) { mia(p, l); return; }
        if (s != null && Worlds.isRaid(p.level())) { Net.to(p, "raid", hud(p.server, s, s.run.get(p.getUUID()), true)); return; }
        if (Worlds.isRaid(p.level()) && !p.isCreative() && !p.isSpectator()) { toBase(p, "out"); StalRaid.say(p, "§eСервер перезапускался во время рейда. Ты на базе, вещи при тебе"); }
    }
    static CompoundTag hud(MinecraftServer srv, Session s, Runner r, boolean fresh) {
        CompoundTag n = new CompoundTag(); n.putString("loc", s.loc.name); n.putBoolean("pvp", s.pvp); n.putInt("left", s.left(srv)); n.putBoolean("fresh", fresh); n.putIntArray("a", new int[]{s.loc.x0, s.loc.z0, s.loc.x1, s.loc.z1}); ListTag l = new ListTag();
        for (RaidData.Pt e : r.exits) { CompoundTag q = new CompoundTag(); q.putString("name", e.name); q.putLong("p", e.p.asLong()); q.putString("type", e.type); q.putInt("param", e.param); q.putInt("r", e.r);
            q.putInt("st", switch (e.type) { case "chance" -> s.lit.contains(e) ? 1 : 0; case "switch" -> power(srv, s, e) ? 1 : 2; case "pay" -> 3; default -> 1; }); l.add(q); }
        n.put("exits", l); return n;
    }
}
