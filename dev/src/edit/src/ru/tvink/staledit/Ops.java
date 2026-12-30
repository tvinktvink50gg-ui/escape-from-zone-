package ru.tvink.staledit;

import it.unimi.dsi.fastutil.longs.*;
import java.util.*;
import net.minecraft.core.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.*;

/** Найти здание, взять, убрать, поставить */
final class Ops {
    static final int REACH = 72, MAX = 400_000; static final long VOL = 12_000_000;
    static final BlockState AIR = Blocks.AIR.defaultBlockState();
    static boolean sky(ServerLevel w, BlockPos p) { return w.getHeight(Heightmap.Types.MOTION_BLOCKING, p.getX(), p.getZ()) <= p.getY() + 1; }

    /** весь дом по одному его блоку: расходимся по соседям, земля, трава, деревья и заборы под небом — граница */
    static Session.Sel pick(ServerLevel w, BlockPos at, boolean[] cut) {
        BlockState s0 = w.getBlockState(at); if (!Kind.built(w, at, s0)) return null; Set<BlockPos> one = Deco.cells(w, at); LongOpenHashSet in = new LongOpenHashSet(); BlockPos.MutableBlockPos q = new BlockPos.MutableBlockPos();
        if (one != null) one.forEach(p -> in.add(p.asLong()));
        else {
            LongOpenHashSet seen = new LongOpenHashSet(); LongArrayFIFOQueue d = new LongArrayFIFOQueue(); d.enqueue(at.asLong()); seen.add(at.asLong()); in.add(at.asLong()); boolean link = Kind.of(s0) == Kind.LINK && sky(w, at);
            while (!d.isEmpty() && in.size() < MAX) {
                long c = d.dequeueLong(); int x = BlockPos.getX(c), y = BlockPos.getY(c), z = BlockPos.getZ(c);
                for (int dx = -1; dx < 2; dx++) for (int dy = -1; dy < 2; dy++) for (int dz = -1; dz < 2; dz++) {
                    q.set(x + dx, y + dy, z + dz); long k = q.asLong(); if (!seen.add(k)) continue; if (Math.abs(q.getX() - at.getX()) > REACH || Math.abs(q.getZ() - at.getZ()) > REACH || w.isOutsideBuildHeight(q)) { cut[0] = true; continue; }
                    BlockState s = w.getBlockState(q); if (s.isAir() || !Kind.built(w, q, s)) continue; if (!link && Kind.of(s) == Kind.LINK && sky(w, q)) continue; Set<BlockPos> t = Deco.cells(w, q);
                    if (t != null) { boolean open = sky(w, q), fence = open && Deco.fence(w, q); for (BlockPos p : t) { seen.add(p.asLong()); if (!fence) in.add(p.asLong()); } continue; }      // вещь берём целиком, но дальше по ней не идём
                    in.add(k); d.enqueue(k);
                }
            }
            if (in.size() >= MAX) cut[0] = true;
        }
        Set<BlockPos> more = one != null ? Set.of() : green(w, in); LongOpenHashSet all = new LongOpenHashSet(in); more.forEach(p -> all.add(p.asLong()));
        int[] m = {Integer.MAX_VALUE, Integer.MAX_VALUE, Integer.MAX_VALUE, Integer.MIN_VALUE, Integer.MIN_VALUE, Integer.MIN_VALUE}; for (long c : all) { int x = BlockPos.getX(c), y = BlockPos.getY(c), z = BlockPos.getZ(c); m[0] = Math.min(m[0], x); m[1] = Math.min(m[1], y); m[2] = Math.min(m[2], z); m[3] = Math.max(m[3], x); m[4] = Math.max(m[4], y); m[5] = Math.max(m[5], z); }
        Session.Sel r = new Session.Sel(new BlockPos(m[0], m[1], m[2]), new BlockPos(m[3], m[4], m[5])); r.more = more; r.foot = new BitSet(r.w() * r.l()); for (long c : in) r.foot.set((BlockPos.getZ(c) - m[2]) * r.w() + BlockPos.getX(c) - m[0]); return r;
    }
    /** зелень, антенны и перила на самом доме: куски, которые нигде не касаются земли */
    static Set<BlockPos> green(ServerLevel w, LongOpenHashSet in) {
        Set<BlockPos> out = new LinkedHashSet<>(); LongOpenHashSet seen = new LongOpenHashSet(), bad = new LongOpenHashSet(); BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        for (long c : in) for (int d = 0; d < 27; d++) {
            m.set(BlockPos.getX(c) + d % 3 - 1, BlockPos.getY(c) + d / 9 - 1, BlockPos.getZ(c) + d / 3 % 3 - 1); long k = m.asLong(); if (in.contains(k) || seen.contains(k) || !loose(w, m)) continue; List<BlockPos> l = new ArrayList<>(List.of(m.immutable())); seen.add(k); boolean earth = false;
            for (int i = 0; i < l.size() && !earth; i++) { BlockPos p = l.get(i); if (i > 6000) { earth = true; break; } BlockPos u = p.below(); if (!in.contains(u.asLong()) && Kind.ground(w.getBlockState(u))) { boolean roof = false; for (int n = 1; n < 5 && !roof; n++) roof = in.contains(u.below(n).asLong()); if (!roof) { earth = true; break; } if (seen.add(u.asLong())) l.add(u); }
                for (int e = 0; e < 27; e++) { m.set(p.getX() + e % 3 - 1, p.getY() + e / 9 - 1, p.getZ() + e / 3 % 3 - 1); long q = m.asLong(); if (in.contains(q)) continue; if (bad.contains(q)) { earth = true; break; } if (!seen.contains(q) && loose(w, m)) { seen.add(q); l.add(m.immutable()); } } }
            if (earth) l.forEach(p -> bad.add(p.asLong())); else out.addAll(l);
        } return out;
    }
    private static boolean loose(ServerLevel w, BlockPos p) { BlockState s = w.getBlockState(p); if (s.isAir() || !s.getFluidState().isEmpty()) return false; byte k = Kind.of(s); return k == Kind.SOFT || k == Kind.LINK || k == Kind.LOG && Kind.tree(w, p, s); }
    static Session.Sel join(Session.Sel a, Session.Sel b) {
        BlockPos p = new BlockPos(Math.min(a.a.getX(), b.a.getX()), Math.min(a.a.getY(), b.a.getY()), Math.min(a.a.getZ(), b.a.getZ())), q = new BlockPos(Math.max(a.b.getX(), b.b.getX()), Math.max(a.b.getY(), b.b.getY()), Math.max(a.b.getZ(), b.b.getZ())); Session.Sel r = new Session.Sel(p, q);
        r.foot = new BitSet(); for (int z = p.getZ(); z <= q.getZ(); z++) for (int x = p.getX(); x <= q.getX(); x++) if (a.in(x, z) || b.in(x, z)) r.foot.set((z - p.getZ()) * r.w() + x - p.getX()); r.more = new LinkedHashSet<>(a.more); r.more.addAll(b.more); return r;
    }

    /** столбик постройки: от пола до крыши вместе с воздухом внутри; null — здесь постройки нет */
    static int[] column(ServerLevel w, Session.Sel s, int x, int z) {
        if (!s.in(x, z)) return null; if (s.ground) return new int[]{s.a.getY(), s.b.getY()}; int lo = Integer.MAX_VALUE, hi = Integer.MIN_VALUE; BlockPos.MutableBlockPos q = new BlockPos.MutableBlockPos();
        for (int y = s.a.getY(); y <= s.b.getY(); y++) { BlockState b = w.getBlockState(q.set(x, y, z)); if (!b.isAir() && Kind.built(w, q, b)) { lo = Math.min(lo, y); hi = y; } } if (hi == Integer.MIN_VALUE) return null;
        int l = lo; while (l > s.a.getY() && Kind.soft(w.getBlockState(q.set(x, l - 1, z)))) l--; boolean land = l > s.a.getY() || Kind.ground(w.getBlockState(q.set(x, l - 1, z))); return new int[]{land || lo - l < 4 ? l : lo, hi};
    }
    static int count(ServerLevel w, Session.Sel s) { int n = 0; BlockPos.MutableBlockPos q = new BlockPos.MutableBlockPos(); for (int x = s.a.getX(); x <= s.b.getX(); x++) for (int z = s.a.getZ(); z <= s.b.getZ(); z++) { int[] c = column(w, s, x, z); if (c != null) for (int y = c[0]; y <= c[1]; y++) if (!w.getBlockState(q.set(x, y, z)).isAir()) n++; } return n; }

    // ------------------------------------------------------------------ земля вокруг
    /** верх земли в столбике; чужая постройка сверху — MIN_VALUE */
    static int surface(ServerLevel w, int x, int z) { BlockPos.MutableBlockPos q = new BlockPos.MutableBlockPos(); int y = w.getHeight(Heightmap.Types.WORLD_SURFACE, x, z) - 1; for (int lo = w.getMinBuildHeight(); y > lo; y--) { BlockState s = w.getBlockState(q.set(x, y, z)); if (Kind.ground(s)) return y; if (!Kind.soft(s)) return Integer.MIN_VALUE; } return Integer.MIN_VALUE; }
    /** рельеф под домом, как если бы дома не было: по земле вокруг него */
    static final class Lay {
        final List<int[]> ring = new ArrayList<>(); final List<BlockState> grass = new ArrayList<>(); final Random rnd = new Random(7); BlockState top = Blocks.GRASS_BLOCK.defaultBlockState(), sub = Blocks.DIRT.defaultBlockState(); int mid;
        Lay(ServerLevel w, Session.Sel s) {
            Map<BlockState, Integer> t = new HashMap<>(); for (int r = 1; r < 9 && ring.size() < 12; r++) for (int x = s.a.getX() - r; x <= s.b.getX() + r; x++) for (int z = s.a.getZ() - r; z <= s.b.getZ() + r; z++) {
                if (s.in(x, z) || !near(s, x, z, r)) continue; int y = surface(w, x, z); if (y == Integer.MIN_VALUE || y > s.b.getY() + 6 || y < s.a.getY() - 24) continue; ring.add(new int[]{x, z, y}); BlockState g = w.getBlockState(new BlockPos(x, y + 1, z)); grass.add(Kind.soft(g) && g.getFluidState().isEmpty() && w.getBlockState(new BlockPos(x, y + 2, z)).isAir() && !BuiltInRegistries.BLOCK.getKey(g.getBlock()).getPath().contains("tree_") ? g : AIR); t.merge(w.getBlockState(new BlockPos(x, y, z)), 1, Integer::sum);
            }
            if (ring.isEmpty()) { mid = s.a.getY() - 1; return; } top = t.entrySet().stream().max(Map.Entry.comparingByValue()).get().getKey(); if (!top.is(net.minecraft.tags.BlockTags.DIRT)) sub = top; if (top.is(Blocks.COARSE_DIRT) || top.is(Blocks.MUD)) sub = top; int[] h = ring.stream().mapToInt(a -> a[2]).sorted().toArray(); mid = h[h.length / 2]; if (ring.size() > 500) { Collections.shuffle(ring, new Random(1)); ring.subList(500, ring.size()).clear(); }
        }
        /** трава, как у соседей */
        void plant(ServerLevel w, int x, int z, int h) { if (grass.isEmpty()) return; BlockState g = grass.get(rnd.nextInt(grass.size())); BlockPos p = new BlockPos(x, h + 1, z); if (!g.isAir() && w.getBlockState(p).isAir() && w.getBlockState(p.below()) == top && g.canSurvive(w, p)) Rec.put(w, p, g, null); }
        static boolean near(Session.Sel s, int x, int z, int r) { return s.in(x + r, z) || s.in(x - r, z) || s.in(x, z + r) || s.in(x, z - r); }
        int at(int x, int z) { if (ring.isEmpty()) return mid; double a = 0, b = 0; for (int[] p : ring) { double d = 1.0 / Math.pow((p[0] - x) * (p[0] - x) + (p[1] - z) * (p[1] - z), 1.5); a += p[2] * d; b += d; } return (int) Math.round(a / b); }
    }

    // ------------------------------------------------------------------ взять, убрать, поставить
    static boolean carry(Entity e) { return e.getType().getCategory() == MobCategory.MISC && !(e instanceof Player) && !(e instanceof ItemEntity) && !(e instanceof Projectile) && !e.isPassenger(); }
    static Clip copy(ServerLevel w, Session.Sel s, Lay lay) {
        Clip c = new Clip(s.w(), s.h(), s.l()); c.from = s.a; c.by = lay.mid + 1 - s.a.getY(); BlockPos.MutableBlockPos q = new BlockPos.MutableBlockPos(); for (int x = 0; x < c.sx; x++) for (int z = 0; z < c.sz; z++) { int[] r = column(w, s, s.a.getX() + x, s.a.getZ() + z); if (r != null) for (int y = r[0]; y <= r[1]; y++) { Rec.Cell k = Rec.cell(w, q.set(s.a.getX() + x, y, s.a.getZ() + z)); c.set(x, y - s.a.getY(), z, k.s(), k.t()); } }
        c.foot = new BitSet(); for (int z = 0; z < c.sz; z++) for (int x = 0; x < c.sx; x++) for (int y = 0; y < c.sy; y++) if (c.id[c.i(x, y, z)] >= 0) { c.foot.set(z * c.sx + x); break; } for (BlockPos p : s.more) { BlockPos r = p.subtract(s.a); if (c.has(r)) continue; Rec.Cell k = Rec.cell(w, p); if (!k.s().isAir()) c.set(r.getX(), r.getY(), r.getZ(), k.s(), k.t()); }
        for (Entity e : ents(w, s, c)) { CompoundTag t = Rec.take(e); if (t != null) c.ents.add(new Clip.Ent(e.position().subtract(Vec3.atLowerCornerOf(s.a)), t)); } c.rooms = Locks.in(w, p -> c.has(p.subtract(s.a))); return c;
    }
    static List<Entity> ents(ServerLevel w, Session.Sel s, Clip c) { return w.getEntities((Entity) null, new AABB(s.a, s.b.offset(1, 1, 1)).inflate(.3), e -> { if (!carry(e)) return false; BlockPos p = e.blockPosition().subtract(s.a); return c.has(p) || c.has(p.above()) || c.has(p.below()); }); }
    /** убрать постройку, землю под ней вернуть как вокруг */
    static void clear(ServerLevel w, Clip c, Session.Sel s, Lay lay, boolean air) {
        for (Entity e : ents(w, s, c)) { CompoundTag t = Rec.take(e); if (t != null) Rec.cur.gone.add(t); e.discard(); } BlockPos.MutableBlockPos q = new BlockPos.MutableBlockPos();
        for (int x = 0; x < c.sx; x++) for (int z = 0; z < c.sz; z++) {
            int lo = -1, hi = -1; for (int y = 0; y < c.sy; y++) if (c.id[c.i(x, y, z)] >= 0) { if (lo < 0) lo = y; hi = y; } if (lo < 0) continue; int X = c.from.getX() + x, Z = c.from.getZ() + z, h = air ? Integer.MIN_VALUE : lay.at(X, Z);
            for (int y = hi; y >= lo; y--) { int Y = c.from.getY() + y; Rec.put(w, q.set(X, Y, Z).immutable(), Y > h ? AIR : Y == h ? lay.top : lay.sub, null); }
            if (!air && c.base(x, z)) for (int Y = c.from.getY() + lo - 1, n = 0; Y > w.getMinBuildHeight() && n < 40; Y--, n++) { BlockState b = w.getBlockState(q.set(X, Y, Z)); if (!Kind.soft(b)) { if (Y == h && b != lay.top && Kind.ground(b)) Rec.put(w, q.immutable(), lay.top, null); if (Y < h && Y == c.from.getY() + lo - 1 && b.is(Blocks.GRASS_BLOCK)) Rec.put(w, q.immutable(), lay.sub, null); break; } if (Y <= h) Rec.put(w, q.immutable(), Y == h ? lay.top : lay.sub, null); }
            if (!air && c.base(x, z)) lay.plant(w, X, Z, h);
        }
    }
    /** o — угол повёрнутого куска в мире */
    static void place(ServerLevel w, Clip c, BlockPos o, int k, boolean fill, boolean move) {
        int sx = c.sx, sz = c.sz; List<int[]> col = new ArrayList<>(); BlockPos.MutableBlockPos q = new BlockPos.MutableBlockPos();
        for (int x = 0; x < sx; x++) for (int z = 0; z < sz; z++) {
            int X = o.getX() + Turn.x(k, x, z, sx, sz), Z = o.getZ() + Turn.z(k, x, z, sx, sz), lo = -1, hi = -1;
            for (int y = 0; y < c.sy; y++) { int i = c.i(x, y, z), v = c.id[i]; if (v < 0) continue; if (lo < 0) lo = y; hi = y; BlockPos p = new BlockPos(X, o.getY() + y, Z); if (w.isOutsideBuildHeight(p)) continue; CompoundTag t = c.be.get(i); Rec.put(w, p, Turn.state(c.pal.get(v), k), t == null ? null : Turn.nbt(t, k)); } if (lo < 0 || !c.base(x, z)) continue; col.add(new int[]{X, Z, o.getY() + lo, o.getY() + hi, c.pal.get(c.id[c.i(x, lo, z)]).isAir() ? 1 : 0});
        }
        for (int[] a : col) {
            for (int y = a[3] + 1, n = 0; n < 40; y++, n++) { BlockState b = w.getBlockState(q.set(a[0], y, a[1])); if (b.isAir()) continue; if (Kind.soft(b) && b.getFluidState().isEmpty() || Kind.tree(w, q, b) || Kind.of(b) == Kind.LOG) Rec.put(w, q.immutable(), AIR, null); else break; }   // дерево над крышей
            if (!fill) continue; int y = a[2] - 1; while (y > a[2] - 25 && y > w.getMinBuildHeight() && Kind.soft(w.getBlockState(q.set(a[0], y, a[1])))) y--; BlockState g = w.getBlockState(q.set(a[0], y, a[1])); if (y <= a[2] - 25 || y == a[2] - 1) continue; BlockState top = Kind.ground(g) ? g : Blocks.GRASS_BLOCK.defaultBlockState(), sub = top.is(Blocks.GRASS_BLOCK) || top.is(Blocks.PODZOL) || top.is(Blocks.MYCELIUM) ? Blocks.DIRT.defaultBlockState() : top;
            if (Kind.ground(g)) Rec.put(w, q.immutable(), sub, null); for (int Y = y + 1; Y < a[2]; Y++) Rec.put(w, new BlockPos(a[0], Y, a[1]), Y == a[2] - 1 && a[4] == 1 ? top : sub, null);
        }
        Rotation r = Rotation.values()[k]; for (Clip.Ent e : c.ents) {
            Vec3 v = Turn.at(k, e.at(), sx, sz).add(Vec3.atLowerCornerOf(o)); CompoundTag t = e.t().copy(); ListTag l = new ListTag(); l.add(DoubleTag.valueOf(v.x)); l.add(DoubleTag.valueOf(v.y)); l.add(DoubleTag.valueOf(v.z)); t.put("Pos", l); if (!move) t.remove("UUID"); if (t.contains("TileX")) { BlockPos b = BlockPos.containing(v); t.putInt("TileX", b.getX()); t.putInt("TileY", b.getY()); t.putInt("TileZ", b.getZ()); }
            try { Entity n = EntityType.loadEntityRecursive(t, w, z -> z); if (n == null) continue; float f = n.rotate(r); n.moveTo(v.x, v.y, v.z, f, n.getXRot()); n.setYHeadRot(f); if (w.addFreshEntity(n)) Rec.cur.came.add(n.getUUID()); } catch (Exception x) { StalEdit.LOG.warn("[редактор] вещь не встала: {}", x.toString()); }
        }
    }
    /** земля, трава и проезжая часть под водой не считаются */
    static boolean wet(BlockState s) { return s.getFluidState().is(FluidTags.WATER); }

    // ------------------------------------------------------------------ быстрая стройка
    static int box(ServerLevel w, BlockPos a, BlockPos b, BlockState s, boolean walls) {
        Session.Sel r = new Session.Sel(a, b); if (r.volume() > 300_000) return -1; int n = 0; for (BlockPos p : BlockPos.betweenClosed(r.a, r.b)) { if (walls && p.getX() != r.a.getX() && p.getX() != r.b.getX() && p.getZ() != r.a.getZ() && p.getZ() != r.b.getZ()) continue; if (w.getBlockState(p) == s) continue; Rec.put(w, p.immutable(), s, null); n++; } fix(w, r); return n;
    }
    /** заборы, стёкла и ступени по краям — соединить как при обычной установке */
    static void fix(ServerLevel w, Session.Sel r) { if (r.volume() > 60_000) return; for (BlockPos p : BlockPos.betweenClosed(r.a.offset(-1, -1, -1), r.b.offset(1, 1, 1))) { BlockState s = w.getBlockState(p); if (s.isAir() || !(s.getBlock() instanceof CrossCollisionBlock || s.getBlock() instanceof WallBlock || s.getBlock() instanceof StairBlock)) continue; BlockState t = Block.updateFromNeighbourShapes(s, w, p); if (t != s && !t.isAir()) Rec.put(w, p.immutable(), t, null); } }
    /** такие же соседние блоки → другой блок, форма и поворот остаются, если могут */
    static int swap(ServerLevel w, BlockPos at, BlockState to) {
        Block from = w.getBlockState(at).getBlock(); if (from == Blocks.AIR || from == to.getBlock() || w.getBlockState(at).hasBlockEntity()) return 0; Set<BlockPos> seen = new HashSet<>(Set.of(at)); Deque<BlockPos> d = new ArrayDeque<>(seen); int n = 0;
        while (!d.isEmpty() && n < 20_000) { BlockPos p = d.poll(); BlockState s = w.getBlockState(p), t = to; for (var e : s.getValues().entrySet()) t = keep(t, e.getKey(), e.getValue()); Rec.put(w, p, t, null); n++; for (Direction f : Direction.values()) { BlockPos q = p.relative(f); if (q.closerThan(at, 48) && !seen.contains(q) && w.getBlockState(q).is(from)) { seen.add(q); d.add(q); } } } return n;
    }
    @SuppressWarnings({"unchecked", "rawtypes"}) private static BlockState keep(BlockState t, net.minecraft.world.level.block.state.properties.Property p, Comparable v) { return t.hasProperty(p) ? t.setValue(p, v) : t; }
}
