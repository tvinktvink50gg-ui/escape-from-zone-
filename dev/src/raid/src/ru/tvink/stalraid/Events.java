package ru.tvink.stalraid;

import java.lang.reflect.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.sounds.*;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.levelgen.Heightmap;
import org.joml.Vector3f;

/** События рейда: выброс (сирена, укрытия, урон под небом) и вертолёт с грузом */
final class Events {
    static final int WARN = 75 * 20, HIT = 45 * 20;
    static void plan(Raids.Session s, RandomSource r) { int m = Math.max(4, s.loc.minutes - 9); if (r.nextInt(100) < s.loc.blow) s.blowAt = s.start + (5 + r.nextInt(m)) * 1200; if (r.nextInt(100) < s.loc.heli) s.heliAt = s.start + (3 + r.nextInt(m)) * 1200; s.wanderAt = s.start + 20 * (150 + r.nextInt(120)); if (s.blowAt > 0 && Math.abs(s.blowAt - s.heliAt) < 3600) s.heliAt = s.blowAt + 3600; }
    static void tick(MinecraftServer srv, Raids.Session s, ServerLevel w) {
        int t = srv.getTickCount(); if (t % 10 == 0) for (ServerPlayer p : Foes.players(srv, s, w)) { Stats q = Stats.of(p); if (q != null) q.move(p); }
        if (s.heliAt > 0 && t >= s.heliAt) { s.heliAt = -1; heli(srv, s, w); } if (s.crate != null) crate(srv, s, w); if (s.blowAt > 0 && t >= s.blowAt && s.blowT < 0) { s.blowT = 0; s.blowAt = -1; for (ServerPlayer p : Foes.players(srv, s, w)) StalRaid.say(p, "§cПриближается выброс. Найди крышу над головой: через 1 мин 15 с под открытым небом не выжить"); StalRaid.LOG.info("[рейды] {}: выброс", s.loc.name); } if (s.blowT >= 0) blow(srv, s, w);
    }

    // ------------------------------------------------------------------ выброс
    static Constructor<?> pkt; static Object ch; static Method psy; static Object PSY; static boolean looked;
    @SuppressWarnings({"unchecked", "rawtypes"}) static void look() { if (looked) return; looked = true; try { pkt = Class.forName("ru.tvink.stalarts.anomaly.Emission$Pkt").getConstructor(int.class, int.class); ch = Class.forName("ru.tvink.stalarts.Net").getField("CH").get(null); Class<?> k = Class.forName("ru.tvink.stalarts.Rad$Kind"); psy = Class.forName("ru.tvink.stalarts.Rad").getMethod("add", ServerPlayer.class, k, float.class); PSY = Enum.valueOf((Class) k, "PSY"); } catch (Throwable e) { StalRaid.LOG.info("[рейды] без stalarts: небо при выбросе обычное"); } }
    static void sky(ServerPlayer p, int phase, int left) { look(); if (pkt != null && ch != null) try { ((net.minecraftforge.network.simple.SimpleChannel) ch).send(net.minecraftforge.network.PacketDistributor.PLAYER.with(() -> p), pkt.newInstance(phase, left)); } catch (ReflectiveOperationException ignored) { } }
    static void blow(MinecraftServer srv, Raids.Session s, ServerLevel w) {
        int t = s.blowT++; int phase = t < WARN ? 1 : t < WARN + HIT ? 2 : 0, left = t < WARN ? WARN - t : WARN + HIT - t; List<ServerPlayer> ps = Foes.players(srv, s, w); if (t % 20 == 0 || phase == 0) for (ServerPlayer p : ps) sky(p, phase, Math.max(0, left)); if (t % 200 == 0 && t < WARN + HIT - 160) for (ServerPlayer p : ps) p.playNotifySound(Sfx.SIREN.get(), SoundSource.AMBIENT, t < WARN ? .8f : .45f, 1); if (t == WARN || phase == 2 && t % 170 == 60) for (ServerPlayer p : ps) p.playNotifySound(Sfx.RUMBLE.get(), SoundSource.AMBIENT, 1, .9f + w.random.nextFloat() * .2f);
        if (t % 20 == 0 && phase > 0) for (ServerPlayer p : ps) { int e = exposure(w, p); CompoundTag n = new CompoundTag(); n.putInt("phase", phase); n.putInt("left", left); n.putInt("e", e); if (e > 0) { if (t % 60 == 0 || !SHELTER.containsKey(p.getUUID())) SHELTER.put(p.getUUID(), Optional.ofNullable(shelter(w, p))); BlockPos b = SHELTER.get(p.getUUID()).orElse(null); if (b != null) n.putLong("p", b.asLong()); } Net.to(p, "blow", n); if (phase == 2 && e > 0 && !p.isCreative() && !p.isSpectator()) { p.invulnerableTime = 0; p.hurt(p.damageSources().magic(), e == 2 ? 3.5f : 1); if (psy != null) try { psy.invoke(null, p, PSY, e == 2 ? 7f : 2f); } catch (ReflectiveOperationException ignored) { } } }
        if (phase == 2 && t % 4 == 0) for (ServerPlayer p : ps) for (int i = 0; i < 3; i++) { double x = p.getX() + (w.random.nextDouble() - .5) * 40, z = p.getZ() + (w.random.nextDouble() - .5) * 40; w.sendParticles(p, ParticleTypes.ASH, true, x, p.getY() + 6, z, 20, 4, 4, 4, .02); if (w.random.nextInt(14) == 0) { BlockPos b = w.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING, BlockPos.containing(x, 0, z)); w.sendParticles(p, new DustParticleOptions(new Vector3f(1, .35f, .25f), 3), true, b.getX() + .5, b.getY() + 1, b.getZ() + .5, 30, .2, 2.5, .2, 0); } }
        if (phase == 0) { s.blowT = -1; SHELTER.clear(); for (ServerPlayer p : ps) { StalRaid.say(p, "§aВыброс закончился. В аномалиях могли появиться артефакты, а мутанты взбудоражены"); CompoundTag n = new CompoundTag(); Net.to(p, "blow", n); } arts(w); if (!ps.isEmpty()) for (int i = 0; i < 2; i++) Foes.near(w, s, ps, Foes.random(s.loc.diff, w.random), 45, 75); }
    }
    /** 0 — укрылся, 1 — рядом проём, 2 — под открытым небом */
    static int exposure(ServerLevel w, ServerPlayer p) { BlockPos e = BlockPos.containing(p.getEyePosition()); if (w.canSeeSky(e)) return 2; for (var d : net.minecraft.core.Direction.Plane.HORIZONTAL) for (int k = 1; k <= 2; k++) { BlockPos q = e.relative(d, k); if (!w.getBlockState(q).getCollisionShape(w, q).isEmpty()) break; if (w.canSeeSky(q)) return 1; } return 0; }
    static final Map<UUID, Optional<BlockPos>> SHELTER = new HashMap<>();
    /** ближайшее место под крышей, до 130 блоков */
    static BlockPos shelter(ServerLevel w, ServerPlayer p) { BlockPos c = p.blockPosition(); for (int r = 3; r <= 130; r += r < 40 ? 3 : 6) { BlockPos best = null; double bd = 1e9; int n = Math.max(8, r * (r < 40 ? 2 : 1)); for (int i = 0; i < n; i++) { double a = i * Math.PI * 2 / n; int x = c.getX() + (int) Math.round(Math.cos(a) * r), z = c.getZ() + (int) Math.round(Math.sin(a) * r); if (!w.isLoaded(new BlockPos(x, 64, z))) continue; int top = w.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z); for (int y = Math.min(top - 3, c.getY() + 6); y >= c.getY() - 7; y--) { BlockPos b = new BlockPos(x, y, z); if (w.getBlockState(b.below()).isFaceSturdy(w, b.below(), net.minecraft.core.Direction.UP) && Raids.free(w, b) && Raids.free(w, b.above()) && w.getBrightness(net.minecraft.world.level.LightLayer.SKY, b.above()) < 14) { double d = b.distSqr(c); if (d < bd) { bd = d; best = b; } break; } } } if (best != null) return best; } return null; }
    static void arts(ServerLevel w) { try { Class<?> c = Class.forName("ru.tvink.stalarts.anomaly.AnomalyBE"); Method m = c.getMethod("spawnArtifacts", ServerLevel.class, int.class); for (Object o : new ArrayList<>((Collection<?>) c.getField("SERVER_LOADED").get(null))) if (o instanceof net.minecraft.world.level.block.entity.BlockEntity b && !b.isRemoved() && b.getLevel() == w) m.invoke(o, w, 1 + w.random.nextInt(2)); } catch (Throwable ignored) { } }

    // ------------------------------------------------------------------ вертолёт
    static final double SPEED = 1.15; static final int WAIT = 70;
    static void heli(MinecraftServer srv, Raids.Session s, ServerLevel w) {
        List<ServerPlayer> ps = Foes.players(srv, s, w); if (ps.isEmpty()) return; BlockPos at = null; for (int i = 0; i < 40 && at == null; i++) { ServerPlayer p = ps.get(w.random.nextInt(ps.size())); double a = w.random.nextDouble() * 6.28, d = 45 + w.random.nextInt(70); int x = (int) (p.getX() + Math.cos(a) * d), z = (int) (p.getZ() + Math.sin(a) * d); if (!s.loc.inside(x, z, -20) || !w.isLoaded(new BlockPos(x, 64, z))) continue; BlockPos b = w.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING, new BlockPos(x, 0, z)); if (!w.getFluidState(b.below()).isEmpty()) continue; boolean flat = true; for (int k = 0; k < 4; k++) flat &= Math.abs(w.getHeight(Heightmap.Types.MOTION_BLOCKING, x + (k % 2 * 4 - 2), z + (k / 2 * 4 - 2)) - b.getY()) <= 1; if (flat || i > 30) at = b; } if (at == null) { s.heliAt = srv.getTickCount() + 600; return; }
        float dir = w.random.nextFloat() * 360; int in = (int) (260 / SPEED) + 30; s.crate = at; s.crateT = -(in + 25); CompoundTag n = new CompoundTag(); n.putLong("p", at.asLong()); n.putFloat("dir", dir); n.putInt("in", in); n.putInt("wait", WAIT); for (ServerPlayer p : ps) { Net.to(p, "heli", n); StalRaid.say(p, "§eСлышен вертолёт. Где-то рядом сбросят груз"); } StalRaid.LOG.info("[рейды] {}: вертолёт к {}", s.loc.name, at.toShortString());
    }
    static void crate(MinecraftServer srv, Raids.Session s, ServerLevel w) {
        int t = s.crateT++; List<ServerPlayer> ps = Foes.players(srv, s, w); BlockPos b = s.crate; if (t >= 0 && t <= FALL) fall(s, w, b, t); if (s.crate == null) return;
        if (t == FALL + 5) { CompoundTag n = new CompoundTag(); n.putLong("p", b.asLong()); n.putString("name", "Груз"); for (ServerPlayer p : ps) { Net.to(p, "mark", n); StalRaid.say(p, "§eГруз на земле. Ищи оранжевый дым, другие его тоже видят"); } if (!ps.isEmpty()) Foes.spawn(w, s, w.random.nextInt(3) == 0 && s.loc.diff >= 2 ? "npc:raider" : "npc:scav", b.offset(w.random.nextInt(50) - 25, 0, w.random.nextInt(50) - 25), 3, 6, ps); } if (t > FALL && t % 6 == 0) for (ServerPlayer p : ps) if (p.blockPosition().distSqr(b) < 220 * 220) w.sendParticles(p, new DustParticleOptions(new Vector3f(.95f, .45f, .1f), 4), true, b.getX() + 1.6, b.getY() + 3, b.getZ() + 1.6, 10, .3, 2.6, .3, .01); if (t > 20 * 60 * 7) s.crate = null;
    }
    static final double DROP = 38, FS = .22; static final int FALL = (int) Math.ceil(DROP / FS); static Object cch; static Constructor<?> fpkt; static Method place;
    /** парашют и ящик — из stalcases, но без объявления координат всему серверу */
    static void fall(Raids.Session s, ServerLevel w, BlockPos b, int t) {
        try {
            if (place == null) { cch = Class.forName("ru.tvink.stalcases.CaseNet").getField("CH").get(null); fpkt = Class.forName("ru.tvink.stalcases.Falls$FallPkt").getDeclaredConstructor(int.class, int.class, int.class, float.class, int.class, int.class); fpkt.setAccessible(true); place = Class.forName("ru.tvink.stalcases.Airdrops").getDeclaredMethod("place", ServerLevel.class, int.class, int.class, int.class, boolean.class); place.setAccessible(true); }
            if (t % 40 == 0) ((net.minecraftforge.network.simple.SimpleChannel) cch).send(net.minecraftforge.network.PacketDistributor.DIMENSION.with(() -> w.dimension()), fpkt.newInstance(b.getX(), b.getY(), b.getZ(), (float) (b.getY() + DROP), FALL, t)); if (t % 4 == 0 && t > 0) w.sendParticles(ParticleTypes.SMOKE, b.getX() + .5, b.getY() + DROP - t * FS + .2, b.getZ() + .5, 2, .2, .1, .2, .01);
            if (t == FALL) { int y = (int) place.invoke(null, w, b.getX(), b.getY(), b.getZ(), false); if (y == Integer.MIN_VALUE) { s.crate = null; return; } w.sendParticles(ParticleTypes.EXPLOSION, b.getX() + .5, y + .3, b.getZ() + .5, 6, 1.2, .2, 1.2, .05); w.sendParticles(ParticleTypes.LARGE_SMOKE, b.getX() + .5, y + .5, b.getZ() + .5, 12, .6, .3, .6, .02); w.playSound(null, b, SoundEvents.ANVIL_LAND, SoundSource.BLOCKS, .8f, .6f); }
        } catch (Throwable e) { StalRaid.LOG.warn("[рейды] груз: нет stalcases?", e); s.crate = null; }
    }
    static void over(Raids.Session s) { s.blowT = -1; }
}
