package ru.tvink.stalloot;

import java.lang.reflect.*;
import java.util.*;
import net.minecraft.core.*;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.chunk.*;

/** Сам находит на локациях рейдов небольшие замкнутые помещения с одной дверью, запирает их и обставляет */
final class RoomMaker {
    record Loc(String name, int x0, int z0, int x1, int z1) { boolean in(BlockPos p) { return p.getX() >= x0 && p.getX() <= x1 && p.getZ() >= z0 && p.getZ() <= z1; } }
    record Cand(BlockPos door, Set<BlockPos> room, int area) { }
    static List<Loc> locs(MinecraftServer s) {
        List<Loc> l = new ArrayList<>(); try { Class<?> c = Class.forName("ru.tvink.stalraid.RaidData"); Object d = c.getMethod("get", MinecraftServer.class).invoke(null, s); for (Object q : ((Map<?, ?>) c.getField("locs").get(d)).values()) { Class<?> k = q.getClass(); Loc m = new Loc((String) k.getField("name").get(q), k.getField("x0").getInt(q), k.getField("z0").getInt(q), k.getField("x1").getInt(q), k.getField("z1").getInt(q)); if (m.x1 > m.x0 && m.z1 > m.z0) l.add(m); } } catch (ReflectiveOperationException e) { LootMod.LOG.warn("[комнаты] нет локаций рейдов", e); } return l;
    }
    static final String[] EW = {"запад", "", "восток"}, NS = {"север", "", "юг"};
    /** «Луговое, северо-восток» — чтобы по ключу было понятно, где искать дверь */
    static String place(MinecraftServer s, BlockPos b) { for (Loc l : locs(s)) if (l.in(b)) { int x = Math.min(2, (b.getX() - l.x0) * 3 / Math.max(1, l.x1 - l.x0)), z = Math.min(2, (b.getZ() - l.z0) * 3 / Math.max(1, l.z1 - l.z0)); String a = NS[z], c = EW[x]; return l.name + ", " + (a.isEmpty() && c.isEmpty() ? "середина" : a.isEmpty() ? c : c.isEmpty() ? a : a + "о-" + c); } return ""; }

    static Deque<long[]> todo; static List<Loc> where; static final Map<Integer, List<Cand>> found = new HashMap<>(); static ServerPlayer who; static int per, total;
    static void stop() { todo = null; who = null; found.clear(); }
    static String start(ServerPlayer p, int n) {
        if (todo != null) return "Уже ищу"; where = locs(p.server); if (where.isEmpty()) return "Нет локаций рейдов: сначала /raid setup"; todo = new ArrayDeque<>(); found.clear(); who = p; per = n; for (int i = 0; i < where.size(); i++) { Loc l = where.get(i); for (int x = l.x0 >> 4; x <= l.x1 >> 4; x++) for (int z = l.z0 >> 4; z <= l.z1 >> 4; z++) todo.add(new long[]{i, x, z}); } total = todo.size(); return null;
    }
    static void tick(MinecraftServer s) {
        if (todo == null) return; ServerLevel w = s.overworld(); long t = System.nanoTime() + 35_000_000L; while (!todo.isEmpty() && System.nanoTime() < t) { long[] q = todo.poll(); scan(w, (int) q[0], w.getChunk((int) q[1], (int) q[2])); }
        if (s.getTickCount() % 20 == 0 && who != null) Rooms.say(who, "Ищу подходящие комнаты: " + (total - todo.size()) * 100 / total + " %"); if (!todo.isEmpty()) return; todo = null; int n = 0; for (int i = 0; i < where.size(); i++) n += pick(w, where.get(i), found.getOrDefault(i, List.of())); Rooms.get(s).setDirty(); Keys.save(); Rooms.push(s, w, true); found.clear();
        if (who != null) { String m = "Закрытых комнат сделано: " + n + ". В рейдах появятся после перезапуска мира"; who.displayClientMessage(Component.literal("§8[§6Комнаты§8]§f " + m), false); RoomEd.send(who); } LootMod.LOG.info("[комнаты] сделано {}", n); who = null;
    }
    static void scan(ServerLevel w, int i, LevelChunk c) {
        LevelChunkSection[] S = c.getSections(); for (int k = 0; k < S.length; k++) { if (S[k].hasOnlyAir() || !S[k].maybeHas(b -> b.getBlock() instanceof DoorBlock)) continue; int y0 = c.getSectionYFromSectionIndex(k) << 4;
            for (int y = 0; y < 16; y++) for (int z = 0; z < 16; z++) for (int x = 0; x < 16; x++) { BlockState b = S[k].getBlockState(x, y, z); if (!(b.getBlock() instanceof DoorBlock) || b.getValue(DoorBlock.HALF) != DoubleBlockHalf.LOWER) continue; BlockPos p = new BlockPos(c.getPos().getMinBlockX() + x, y0 + y, c.getPos().getMinBlockZ() + z); if (!where.get(i).in(p) || !Rooms.canon(w, p).equals(p)) continue; Set<BlockPos> r = Rooms.inside(w, p, 420); if (r == null) continue; int a = floor(w, r).size(); if (a < 6 || a > 90 || doors(w, r) > (Rooms.twin(w, p) == null ? 1 : 2)) continue; found.computeIfAbsent(i, q -> new ArrayList<>()).add(new Cand(p, r, a)); } }
    }
    static int doors(ServerLevel w, Set<BlockPos> r) { Set<BlockPos> d = new HashSet<>(); for (BlockPos p : r) for (Direction f : Direction.Plane.HORIZONTAL) { BlockPos q = p.relative(f); BlockState s = w.getBlockState(q); if (s.getBlock() instanceof DoorBlock) d.add(s.getValue(DoorBlock.HALF) == DoubleBlockHalf.UPPER ? q.below() : q); } return d.size(); }
    static List<BlockPos> floor(ServerLevel w, Set<BlockPos> r) { List<BlockPos> l = new ArrayList<>(); for (BlockPos p : r) if (r.contains(p.above()) && w.getBlockState(p).isAir() && w.getBlockState(p.below()).isFaceSturdy(w, p.below(), Direction.UP)) l.add(p); return l; }
    static final String[] NAMES = {"Комната", "Подсобка", "Кабинет", "Склад", "Мастерская"};
    static int pick(ServerLevel w, Loc l, List<Cand> c) {
        Rooms r = Rooms.get(w.getServer()); RandomSource rnd = w.random; List<Cand> a = new ArrayList<>(c); Collections.shuffle(a, new Random(rnd.nextLong())); a.sort(Comparator.comparingInt(q -> q.area >= 8 && q.area <= 45 ? 0 : 1)); int n = 0; List<BlockPos> got = new ArrayList<>();
        for (int gap : new int[]{70, 35, 12}) for (Cand q : a) { if (n >= per) return n; if (r.all.containsKey(q.door) || got.stream().anyMatch(g -> g.distSqr(q.door) < gap * gap)) continue; Rooms.Room m = new Rooms.Room(); m.p = q.door; m.auto = true; m.cat = "vault"; m.name = l.name + ": " + NAMES[rnd.nextInt(NAMES.length)].toLowerCase() + " " + (n + 1); Keys.Key k = Keys.create("Ключ · " + m.name, Keys.KINDS[n % 3 == 2 ? 2 : rnd.nextInt(10) < 3 ? 3 : n % 3]); k.hint = "Подходит к двери: " + place(w.getServer(), q.door); m.key = k.id; r.all.put(q.door, m); got.add(q.door); Rooms.shut(w, q.door); furnish(w, m); n++; } return n;
    }
    static final String[] STUFF = {"gun_crate", "safe", "cabinet", "locker", "duffel", "toolbox"};
    /** ящики вдоль стен лицом в комнату и пара вещей на полу */
    static int furnish(ServerLevel w, Rooms.Room m) {
        Set<BlockPos> r = Rooms.inside(w, m.p, 900); if (r == null) return 0; List<BlockPos> f = floor(w, r); Collections.shuffle(f, new Random(w.random.nextLong())); int want = Math.min(5, 2 + f.size() / 10), n = 0, k = w.random.nextInt(2); Set<BlockPos> used = new HashSet<>();
        for (BlockPos p : f) { if (n >= want) break; if (p.distSqr(m.p) < 4.5 || used.stream().anyMatch(u -> u.distSqr(p) < 1.5)) continue; for (Direction d : Direction.Plane.HORIZONTAL) { BlockPos back = p.relative(d); if (r.contains(back) || !w.getBlockState(back).isFaceSturdy(w, back, d.getOpposite()) || !r.contains(p.relative(d.getOpposite()))) continue; var b = LootMod.BOX.get(STUFF[(k + n) % STUFF.length]).get(); w.setBlock(p, b.defaultBlockState().setValue(HorizontalDirectionalBlock.FACING, d.getOpposite()), 3); used.add(p); m.put.add(p.immutable()); n++; break; } }
        int s = 0; for (BlockPos p : f) { if (s >= 2) break; if (used.contains(p) || p.distSqr(m.p) < 2.5) continue; LootEntity e = LootEntity.of(w, p.getX() + .3 + w.random.nextFloat() * .4, p.getY(), p.getZ() + .3 + w.random.nextFloat() * .4, ItemStack.EMPTY, w.random.nextFloat() * 360); e.getEntityData().set(LootEntity.CAT, m.cat.isEmpty() ? "vault" : m.cat); e.getEntityData().set(LootEntity.CHANCE, 70); w.addFreshEntity(e); m.spots.add(e.getUUID()); s++; } Rooms.stock(w, m); return n;
    }
    static void clear(ServerLevel w, Rooms.Room m) { w.getChunk(m.p); for (BlockPos p : m.put) if (w.getBlockState(p).getBlock() instanceof LootBox) { if (w.getBlockEntity(p) instanceof LootBoxBE e) e.clearContent(); w.removeBlock(p, false); } for (UUID u : m.spots) { var e = w.getEntity(u); if (e != null) e.discard(); } m.put.clear(); m.spots.clear(); }
}
