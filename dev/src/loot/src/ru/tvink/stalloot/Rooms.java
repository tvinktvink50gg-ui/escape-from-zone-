package ru.tvink.stalloot;

import java.util.*;
import net.minecraft.core.*;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.sounds.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.phys.*;
import net.minecraftforge.event.*;
import net.minecraftforge.event.entity.player.*;
import net.minecraftforge.eventbus.api.*;

/** Закрытые комнаты: любая дверь (и любой ящик) под ключ. Хранятся по координатам в основном мире и действуют в копиях карты для рейдов */
public class Rooms extends SavedData {
    static class Room { BlockPos p; String name = "Комната", key = "", cat = ""; boolean auto; final long[] open = {Long.MIN_VALUE, Long.MIN_VALUE, Long.MIN_VALUE}; final List<BlockPos> put = new ArrayList<>(); final List<UUID> spots = new ArrayList<>(); }
    final Map<BlockPos, Room> all = new LinkedHashMap<>();
    static Rooms get(MinecraftServer s) { return s.overworld().getDataStorage().computeIfAbsent(Rooms::read, Rooms::new, "stalloot_rooms"); }
    static Rooms read(CompoundTag t) {
        Rooms r = new Rooms(); for (Tag q : t.getList("l", 10)) { CompoundTag c = (CompoundTag) q; Room m = new Room(); m.p = BlockPos.of(c.getLong("p")); m.name = c.getString("n"); m.key = c.getString("k"); m.cat = c.getString("c"); m.auto = c.getBoolean("a"); long[] o = c.getLongArray("o"); for (int i = 0; i < 3 && i < o.length; i++) m.open[i] = o[i]; for (long v : c.getLongArray("b")) m.put.add(BlockPos.of(v)); for (Tag u : c.getList("u", 11)) m.spots.add(NbtUtils.loadUUID(u)); r.all.put(m.p, m); } return r;
    }
    @Override public CompoundTag save(CompoundTag t) {
        ListTag l = new ListTag(); for (Room m : all.values()) { CompoundTag c = new CompoundTag(); c.putLong("p", m.p.asLong()); c.putString("n", m.name); c.putString("k", m.key); c.putString("c", m.cat); c.putBoolean("a", m.auto); c.putLongArray("o", m.open); c.putLongArray("b", m.put.stream().mapToLong(BlockPos::asLong).toArray()); ListTag u = new ListTag(); m.spots.forEach(q -> u.add(NbtUtils.createUUID(q))); c.put("u", u); l.add(c); } t.put("l", l); return t;
    }

    static int dim(Level w) { String s = w.dimension().location().toString(); return s.equals("stalraid:pve") ? 1 : s.equals("stalraid:pvp") ? 2 : w.dimension() == Level.OVERWORLD ? 0 : -1; }
    static boolean big(BlockState s) { String n = net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(s.getBlock()).getPath(); return !(s.getBlock() instanceof LootBox) && n.matches(".*(door|gate|hatch|germo).*") && !(s.getBlock() instanceof TrapDoorBlock); }
    /** у двери много блоков, а замок один: нижняя половина, у двойной — одна из створок, у гермодвери — крайний блок */
    static BlockPos canon(BlockGetter w, BlockPos p) {
        BlockState s = w.getBlockState(p); if (s.getBlock() instanceof DoorBlock) { if (s.getValue(DoorBlock.HALF) == DoubleBlockHalf.UPPER) p = p.below(); BlockPos q = twin(w, p); return q != null && q.compareTo(p) < 0 ? q : p.immutable(); }
        if (!big(s)) return p.immutable(); BlockPos best = p; Set<BlockPos> seen = new HashSet<>(Set.of(p)); Deque<BlockPos> d = new ArrayDeque<>(seen); while (!d.isEmpty() && seen.size() < 32) { BlockPos a = d.poll(); if (a.compareTo(best) < 0) best = a; for (Direction f : Direction.values()) { BlockPos b = a.relative(f); if (w.getBlockState(b).is(s.getBlock()) && seen.add(b)) d.add(b); } } return best.immutable();
    }
    static BlockPos twin(BlockGetter w, BlockPos p) { BlockState s = w.getBlockState(p); if (!(s.getBlock() instanceof DoorBlock)) return null; Direction f = s.getValue(DoorBlock.FACING); boolean left = s.getValue(DoorBlock.HINGE) == DoorHingeSide.LEFT; BlockPos q = p.relative(left ? f.getClockWise() : f.getCounterClockWise()); BlockState t = w.getBlockState(q); return t.is(s.getBlock()) && t.getValue(DoorBlock.HALF) == DoubleBlockHalf.LOWER && t.getValue(DoorBlock.FACING) == f && t.getValue(DoorBlock.HINGE) != s.getValue(DoorBlock.HINGE) ? q : null; }
    public static BlockPos canonOf(BlockGetter w, BlockPos p) { return canon(w, p); }
    public static BlockPos twinOf(BlockGetter w, BlockPos p) { return twin(w, p); }
    static boolean locked(ServerLevel w, Room m) { int d = dim(w); return d >= 0 && m.open[d] != Epoch.of(w, m.p); }
    static boolean isOpen(BlockState s) { return s.hasProperty(BlockStateProperties.OPEN) && s.getValue(BlockStateProperties.OPEN); }

    // ------------------------------------------------------------------ помещение за дверью
    static boolean pass(BlockGetter w, BlockPos p) { BlockState s = w.getBlockState(p); return !(s.getBlock() instanceof DoorBlock) && !big(s) && (s.getBlock() instanceof LootBox || s.getCollisionShape(w, p).isEmpty()); }
    /** замкнутое помещение за дверью или null. Окно без стекла или вторая дверь наружу — уже не комната */
    static Set<BlockPos> inside(BlockGetter w, BlockPos door, int max) {
        BlockState s = w.getBlockState(door); if (!(s.getBlock() instanceof DoorBlock)) { if (!big(s)) return null; Set<BlockPos> best = null; for (Direction f : Direction.Plane.HORIZONTAL) for (int k = 1; k < 5; k++) { BlockPos q = door.relative(f, k); if (w.getBlockState(q).is(s.getBlock())) continue; Set<BlockPos> r = flood(w, q, max); if (r != null && r.size() > 3 && (best == null || r.size() < best.size())) best = r; break; } return best; }
        Direction f = s.getValue(DoorBlock.FACING); Set<BlockPos> a = flood(w, door.relative(f), max), b = flood(w, door.relative(f.getOpposite()), max); return a == null ? b : b == null ? a : a.size() <= b.size() ? a : b;
    }
    static Set<BlockPos> flood(BlockGetter w, BlockPos from, int max) { if (!pass(w, from)) return null; Set<BlockPos> r = new LinkedHashSet<>(Set.of(from.immutable())); Deque<BlockPos> d = new ArrayDeque<>(r); while (!d.isEmpty()) { BlockPos a = d.poll(); for (Direction f : Direction.values()) { BlockPos b = a.relative(f); if (r.contains(b) || !pass(w, b)) continue; r.add(b); if (r.size() > max) return null; d.add(b); } } return r; }
    /** что лежит в комнате — всем её ящикам и точкам */
    static int stock(ServerLevel w, Room m) {
        if (m.cat.isEmpty()) return 0; int n = 0; if (w.getBlockEntity(m.p) instanceof LootBoxBE e) { e.cat(m.cat); return 1; } Set<BlockPos> r = inside(w, m.p, 900); if (r == null) return 0; for (BlockPos p : r) if (w.getBlockEntity(p) instanceof LootBoxBE e) { e.cat(m.cat); n++; }
        AABB b = new AABB(m.p); for (BlockPos p : r) b = b.minmax(new AABB(p)); for (LootEntity e : w.getEntitiesOfClass(LootEntity.class, b)) if (e.spot() && (r.contains(e.blockPosition()) || r.contains(e.blockPosition().above()))) { if (!e.cat().equals(m.cat)) { e.getEntityData().set(LootEntity.CAT, m.cat); e.reroll(); } n++; } return n;
    }

    // ------------------------------------------------------------------ открывание
    static class Push { ServerLevel w; BlockPos p; UUID who; int t; boolean metal; } static final List<Push> PUSH = new ArrayList<>(); static final int PUSH_T = 46;
    static class Job { Room m; int t, max; String kind; Vec3 at; BlockHitResult hit; } static final Map<UUID, Job> JOBS = new HashMap<>(); static int sent = 0; static final Map<Integer, String> STATE = new HashMap<>();
    static void say(ServerPlayer p, String s) { p.displayClientMessage(Component.literal(s), true); }
    @SubscribeEvent(priority = EventPriority.HIGHEST) public static void click(PlayerInteractEvent.RightClickBlock e) {
        Level l = e.getLevel(); Player p = e.getEntity(); if (dim(l) < 0) return; boolean tool = p.getMainHandItem().is(LootMod.LOCKS.get()) && p.isCreative();
        if (l.isClientSide) { if (tool || !p.isCreative() && ru.tvink.stalloot.client.LockClient.blocked(canon(l, e.getPos()))) { e.setCanceled(true); e.setCancellationResult(InteractionResult.SUCCESS); } return; }
        ServerLevel w = (ServerLevel) l; ServerPlayer q = (ServerPlayer) p; if (tool) { e.setCanceled(true); e.setCancellationResult(InteractionResult.SUCCESS); if (e.getHand() == InteractionHand.MAIN_HAND) LockTool.block(q, canon(w, e.getPos())); return; }
        Rooms r = get(w.getServer()); if (r.all.isEmpty() || q.isCreative()) return; Room m = r.all.get(canon(w, e.getPos())); if (m == null || !locked(w, m)) return; e.setCanceled(true); e.setCancellationResult(InteractionResult.SUCCESS); if (e.getHand() != InteractionHand.MAIN_HAND || JOBS.containsKey(q.getUUID())) return;
        Keys.Key k = Keys.ALL.get(m.key); if (k == null) { say(q, "§cЗаперто, и ключа к этому замку нет"); return; } if (Keys.find(q, m.key) == null) { say(q, "§cЗаперто. Нужен «" + k.name + "»"); w.playSound(null, e.getPos(), SoundEvents.CHEST_LOCKED, SoundSource.BLOCKS, .8f, .8f); return; }
        Job j = new Job(); j.m = m; j.at = q.position(); j.hit = e.getHitVec(); j.kind = k.kind.equals("card") ? "card" : "key"; j.max = k.kind.equals("card") ? 38 : 50; JOBS.put(q.getUUID(), j); reach(q, j.kind, "key_" + k.kind, m.p, j.max);
    }
    /** запертое не сломать и не открыть с другой стороны */
    @SubscribeEvent public static void dig(net.minecraftforge.event.level.BlockEvent.BreakEvent e) { if (e.getLevel() instanceof ServerLevel w && dim(w) >= 0 && !e.getPlayer().isCreative()) { Rooms r = get(w.getServer()); if (!r.all.isEmpty() && r.all.containsKey(canon(w, e.getPos()))) e.setCanceled(true); } }
    @SubscribeEvent public static void tick(TickEvent.ServerTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return; MinecraftServer s = e.getServer(); RoomMaker.tick(s);
        for (var it = JOBS.entrySet().iterator(); it.hasNext(); ) { var x = it.next(); Job j = x.getValue(); ServerPlayer p = s.getPlayerList().getPlayer(x.getKey()); if (p == null || !p.isAlive() || p.position().distanceToSqr(j.at) > (j.t < 9 ? 5 : .5)) { if (p != null) reach(p, "", "", BlockPos.ZERO, 0); it.remove(); continue; } j.t++; if (j.t == 9) j.at = p.position(); sounds(p.level(), j.m.p, j.kind, j.t, j.max); if (j.t >= j.max) { it.remove(); unlock(p, j); } }
        for (var it = PUSH.iterator(); it.hasNext(); ) { Push h = it.next(); h.t++; if (h.t == 10) snd(h, "door_handle"); if (h.t == 13) { swing(h); snd(h, h.metal ? "door_metal" : "door_wood"); } if (h.t >= PUSH_T) it.remove(); }
        if (s.getTickCount() % 20 != 0) return; Rooms r = get(s);
        for (ServerLevel w : s.getAllLevels()) { int d = dim(w); if (d < 0) continue; if (!r.all.isEmpty() && s.getTickCount() % 40 == 0) for (Room m : r.all.values()) if (w.isLoaded(m.p) && locked(w, m)) shut(w, m.p); push(s, w, false); }
    }
    static void snd(Push h, String s) { h.w.playSound(null, h.p, ru.tvink.stalloot.gate.Gates.snd(s), SoundSource.BLOCKS, 1, .95f + h.w.random.nextFloat() * .1f); }
    /** полотно пошло: блоки двери (обе створки) открыты — дальше ход рисует клиент (Swing); звук свой, поэтому не setOpen */
    static void swing(Push h) { BlockPos t = twin(h.w, h.p); for (BlockPos p : t == null ? List.of(h.p) : List.of(h.p, t)) { BlockState s = h.w.getBlockState(p); if (s.getBlock() instanceof DoorBlock && !isOpen(s)) h.w.setBlock(p, s.setValue(DoorBlock.OPEN, true), 10); } h.w.gameEvent(h.w.getPlayerByUUID(h.who), net.minecraft.world.level.gameevent.GameEvent.BLOCK_OPEN, h.p); }
    /** рука тянется к замку или кнопке — видят все вокруг */
    public static void reach(ServerPlayer p, String kind, String item, BlockPos at, int max) { CompoundTag n = new CompoundTag(); n.putInt("e", p.getId()); n.putString("k", kind); n.putString("i", item); n.putLong("p", at.asLong()); n.putInt("t", max); Net.CH.send(net.minecraftforge.network.PacketDistributor.TRACKING_ENTITY_AND_SELF.with(() -> p), new Net.Msg("reach", n)); }
    public static void sounds(Level w, BlockPos p, String kind, int t, int max) { String s = kind.equals("card") ? t == (int) (max * .32) ? "card_swipe" : t == (int) (max * .62) ? "card_ok" : null : t == (int) (max * .26) ? "key_in" : t == (int) (max * .46) || t == (int) (max * .62) ? "key_turn" : t == (int) (max * .78) ? "lock_open" : null; if (s != null) w.playSound(null, p, ru.tvink.stalloot.gate.Gates.snd(s), SoundSource.BLOCKS, 1, .95f + w.random.nextFloat() * .1f); }
    // ---- для шлюзов: ключи те же
    /** название, вид, есть ли у игрока («» — нет); null — такого ключа нет */
    public static String[] keyOf(ServerPlayer p, String id) { Keys.Key k = Keys.ALL.get(id); return k == null ? null : new String[]{k.name, k.kind, Keys.find(p, id) == null ? "" : "1"}; }
    public static boolean spend(ServerPlayer p, String id) { Keys.Slot k = Keys.find(p, id); if (k == null) return false; String n = k.get().getHoverName().getString(); if (Keys.use(p, k)) say(p, "§e«" + n + "» больше не работает"); return true; }
    public static ListTag keyList() { ListTag l = new ListTag(); for (Keys.Key k : Keys.ALL.values()) { CompoundTag c = new CompoundTag(); c.putString("id", k.id); c.putString("n", k.name); c.putString("t", k.kind); l.add(c); } return l; }
    public static String newKey(String name, String kind) { Keys.Key k = Keys.create((kind.equals("card") ? "Пропуск · " : "Ключ · ") + name, kind); Keys.save(); return k.id; }
    public static void giveKey(ServerPlayer p, String id) { net.minecraft.world.item.ItemStack r = ru.stalker.stalinv.Extra.give(p, Keys.stack(id)); if (!r.isEmpty()) p.drop(r, false); }
    public static void send(ServerPlayer p, String a, CompoundTag t) { Net.to(p, a, t); }
    static void unlock(ServerPlayer p, Job j) {
        ServerLevel w = p.serverLevel(); Keys.Slot k = Keys.find(p, j.m.key); if (k == null) return; String name = k.get().getHoverName().getString(); boolean dead = Keys.use(p, k); j.m.open[dim(w)] = Epoch.of(w, j.m.p); get(w.getServer()).setDirty(); stock(w, j.m);
        if (dead) { w.playSound(null, p.blockPosition(), SoundEvents.ITEM_BREAK, SoundSource.PLAYERS, .8f, 1); say(p, "§e«" + name + "» сломался в замке"); } else say(p, "§aОткрыто");
        for (ServerLevel x : w.getServer().getAllLevels()) push(w.getServer(), x, false); BlockState s = w.getBlockState(j.m.p); if (s.getBlock() instanceof DoorBlock) { if (isOpen(s)) return; Push h = new Push(); h.w = w; h.p = j.m.p; h.who = p.getUUID(); var st = s.getSoundType(); h.metal = st == net.minecraft.world.level.block.SoundType.METAL || st == net.minecraft.world.level.block.SoundType.NETHERITE_BLOCK; PUSH.add(h); reach(p, "push", "", j.m.p, PUSH_T); } else s.use(w, p, InteractionHand.MAIN_HAND, j.hit);
        LootMod.LOG.info("[ключи] {} открыл «{}» {}", p.getGameProfile().getName(), j.m.name, j.m.p.toShortString());
    }
    static void shut(ServerLevel w, BlockPos p) { BlockState s = w.getBlockState(p); if (!isOpen(s)) return; if (s.getBlock() instanceof DoorBlock b) { b.setOpen(null, w, s, p, false); BlockPos t = twin(w, p); if (t != null && isOpen(w.getBlockState(t))) b.setOpen(null, w, w.getBlockState(t), t, false); } else if (!big(s)) w.setBlock(p, s.setValue(BlockStateProperties.OPEN, false), 3); }

    /** игрокам: где замки и какой нужен ключ */
    static CompoundTag state(ServerLevel w) { Rooms r = get(w.getServer()); ListTag l = new ListTag(); for (Room m : r.all.values()) { Keys.Key k = Keys.ALL.get(m.key); CompoundTag c = new CompoundTag(); c.putLong("p", m.p.asLong()); c.putString("n", m.name); c.putString("k", k == null ? "" : k.name); c.putString("i", m.key); c.putString("t", k == null ? "brass" : k.kind); c.putBoolean("o", !locked(w, m)); l.add(c); } CompoundTag t = new CompoundTag(); t.put("l", l); return t; }
    static void push(MinecraftServer s, ServerLevel w, boolean force) { int d = dim(w); if (d < 0) return; CompoundTag t = state(w); String k = t.toString(); if (!force && k.equals(STATE.get(d))) return; STATE.put(d, k); for (ServerPlayer p : w.players()) Net.to(p, "locks", t); }
    static void send(ServerPlayer p) { if (dim(p.level()) >= 0) Net.to(p, "locks", state(p.serverLevel())); else Net.to(p, "locks", new CompoundTag()); }
    @SubscribeEvent public static void in(PlayerEvent.PlayerLoggedInEvent e) { if (e.getEntity() instanceof ServerPlayer p) send(p); }
    @SubscribeEvent public static void moved(PlayerEvent.PlayerChangedDimensionEvent e) { if (e.getEntity() instanceof ServerPlayer p) send(p); }
    @SubscribeEvent public static void back(PlayerEvent.PlayerRespawnEvent e) { if (e.getEntity() instanceof ServerPlayer p) send(p); }
    @SubscribeEvent public static void stop(net.minecraftforge.event.server.ServerStoppedEvent e) { JOBS.clear(); PUSH.clear(); STATE.clear(); RoomMaker.stop(); }
}
