package ru.tvink.staledit;

import java.util.*;
import java.util.function.*;
import net.minecraft.core.*;
import net.minecraft.nbt.*;
import net.minecraft.server.level.*;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.context.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.*;

/** Команды редактора */
final class Act {
    static void run(ServerPlayer p, String a, CompoundTag t) {
        if (a.equals("enter")) { StalEdit.enter(p); return; } Session s = StalEdit.ON.get(p.getUUID()); if (s == null || !p.hasPermissions(2)) return; ServerLevel w = p.serverLevel(); BlockPos at = BlockPos.of(t.getLong("p")); if (t.contains("p") && !w.isLoaded(at)) return;
        try { act(p, s, w, a, t, at); } catch (Exception e) { Rec.end(s); StalEdit.LOG.error("[редактор] " + a, e); StalEdit.say(p, "§cНе получилось: " + e); }
    }
    static void act(ServerPlayer p, Session s, ServerLevel w, String a, CompoundTag t, BlockPos at) throws Exception {
        switch (a) {
            case "exit" -> StalEdit.exit(p, t.getBoolean("back"));
            case "pick" -> {
                boolean[] cut = {false}; Session.Sel n = Ops.pick(w, at, cut); if (n == null) { StalEdit.say(p, "§eНаведись на стену дома или на вещь: это земля или дерево"); return; } if (t.getBoolean("add") && s.sel != null && s.sel.foot != null) n = Ops.join(s.sel, n); if (n.volume() > Ops.VOL) { StalEdit.say(p, "§cСлишком большой кусок"); return; }
                s.sel = n; sel(p, s); StalEdit.say(p, cut[0] ? "§eПостройка слита с соседними, взят кусок. Подправь края: Ctrl+колесо" : "§aВыбрано: §f" + n.w() + "×" + n.l() + "×" + n.h());
            }
            case "box" -> { Session.Sel n = new Session.Sel(BlockPos.of(t.getLong("a")), BlockPos.of(t.getLong("b"))); if (n.volume() > Ops.VOL) { StalEdit.say(p, "§cСлишком большой кусок"); return; } s.sel = n; sel(p, s); }
            case "none" -> { s.sel = null; s.hold = null; sel(p, s); }
            case "grab" -> { if (s.sel == null) return; s.sel.ground = t.getBoolean("ground"); Clip c = Ops.copy(w, s.sel, new Ops.Lay(w, s.sel)); if (c.count == 0) { StalEdit.say(p, "§eЗдесь нет постройки"); return; } s.hold = c; s.src = t.getBoolean("copy") ? null : s.sel; clip(p, c, s.src != null); }
            case "cat" -> { Clip c = Cat.load(p.server, t.getString("id")); if (c == null) { StalEdit.say(p, "§cПостройка не нашлась"); return; } s.hold = c; s.src = null; clip(p, c, false); }
            case "drop" -> { s.hold = null; s.src = null; }
            case "place" -> place(p, s, w, at, t.getInt("k") & 3, t.getBoolean("fill"));
            case "del" -> {
                if (s.sel == null) return; s.sel.ground = t.getBoolean("ground"); Ops.Lay lay = new Ops.Lay(w, s.sel); Clip c = Ops.copy(w, s.sel, lay); Rec.begin(w, "Удаление"); Ops.clear(w, c, s.sel, lay, t.getBoolean("ground")); Rec.Op o = Rec.cur; Locks.drop(w, c.rooms); if (!c.rooms.isEmpty()) { o.un.add(() -> Locks.put(w, c.rooms, q -> q, true)); o.re.add(() -> Locks.drop(w, c.rooms)); }
                Rec.end(s); note(p, "Удаление", s.sel); s.sel = null; sel(p, s); StalEdit.say(p, "§eУбрано. §7Ctrl+Z — вернуть"); state(p, s);
            }
            case "undo" -> { s.sel = null; s.hold = null; s.src = null; sel(p, s); if (s.stroke != null) { Rec.push(s, s.stroke); s.stroke = null; } StalEdit.say(p, Rec.step(s, !t.getBoolean("re"))); state(p, s); }
            case "land" -> { if (s.stroke == null) { s.stroke = new Rec.Op(w, "Земля"); s.acc.clear(); s.level = Ops.surface(w, at.getX(), at.getZ()); if (s.level == Integer.MIN_VALUE) s.level = at.getY(); note(p, "Земля", new Session.Sel(at.offset(-t.getInt("r"), 0, -t.getInt("r")), at.offset(t.getInt("r"), 0, t.getInt("r")))); } Rec.cur = s.stroke; try { Land.brush(w, at, t.getInt("m"), Math.max(0, Math.min(24, t.getInt("r"))), t.getInt("d"), s.level, t.contains("s") ? Block.stateById(t.getInt("s")) : null, s.acc); } finally { Rec.calm(s.stroke); Rec.cur = null; } }
            case "land_end" -> { if (s.stroke != null) { Rec.push(s, s.stroke); s.stroke = null; state(p, s); } }
            case "fill" -> {
                BlockPos b = BlockPos.of(t.getLong("q")); int m = t.getInt("m"); BlockState v = Blocks.AIR.defaultBlockState(); if (m != 3) { if (!(p.getMainHandItem().getItem() instanceof BlockItem i)) return; Direction f = Direction.byName(t.getString("f")); v = i.getBlock().getStateForPlacement(new BlockPlaceContext(p, net.minecraft.world.InteractionHand.MAIN_HAND, p.getMainHandItem(), new BlockHitResult(Vec3.atCenterOf(at), f == null ? Direction.UP : f, at, true))); if (v == null) v = i.getBlock().defaultBlockState(); }
                if (Math.abs(b.getX() - at.getX()) > 200 || Math.abs(b.getZ() - at.getZ()) > 200) return; Rec.begin(w, m == 2 ? "Замена" : m == 3 ? "Вырезано" : "Заливка"); int n; try { n = m == 2 ? Ops.swap(w, at, v) : Ops.box(w, at, b, v, m == 1); } finally { Rec.calm(Rec.cur); Rec.end(s); } note(p, "Стройка", new Session.Sel(at, b)); StalEdit.say(p, n < 0 ? "§cСлишком много блоков за раз" : (m == 2 ? "§aЗаменено: §f" : m == 3 ? "§eУбрано: §f" : "§aПоставлено: §f") + n); state(p, s);
            }
            case "lock" -> StalEdit.say(p, Locks.lock(p, at, t.getString("how")));
            case "rooms" -> Locks.lock(p, null, "open");
            case "cyc" -> Locks.cycle(p, t.getInt("d"));
            case "menu" -> { CompoundTag n = new CompoundTag(); n.put("l", Raid.places(p.server.overworld())); n.putInt("u", s.undo.size()); n.putInt("r", s.redo.size()); Net.to(p, "menu", n); }
            case "go" -> { ServerLevel o = p.server.overworld(); int x = t.getInt("x"), y = t.getInt("y"), z = t.getInt("z"); if (y == Integer.MIN_VALUE) { o.getChunk(x >> 4, z >> 4); y = o.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z) + 24; p.teleportTo(o, x + .5, y, z + .5, p.getYRot(), 35); } else p.teleportTo(o, x + .5, y + 2, z + .5, t.getFloat("a"), 0); }
            case "time" -> { ServerLevel o = p.server.overworld(); o.setDayTime(o.getDayTime() / 24000 * 24000 + t.getInt("t")); }
            case "sky" -> { ServerLevel o = p.server.overworld(); boolean r = t.getBoolean("rain"); o.setWeatherParameters(r ? 0 : 24000, r ? 24000 : 0, r, false); }
            default -> { }
        }
    }
    static void place(ServerPlayer p, Session s, ServerLevel w, BlockPos o, int k, boolean fill) {
        Clip c = s.hold; if (c == null) return; boolean move = s.src != null; String name = move ? "Перенос" : c.name.isEmpty() ? "Копия" : c.name; Rec.begin(w, name); Rec.Op op = Rec.cur; int pts = 0; ListTag now;
        UnaryOperator<BlockPos> f = c.from == null ? null : q -> { int x = q.getX() - c.from.getX(), z = q.getZ() - c.from.getZ(); return new BlockPos(o.getX() + Turn.x(k, x, z, c.sx, c.sz), o.getY() + q.getY() - c.from.getY(), o.getZ() + Turn.z(k, x, z, c.sx, c.sz)); };
        try { if (move) { Ops.clear(w, c, s.src, new Ops.Lay(w, s.src), s.src.ground); Locks.drop(w, c.rooms); } Ops.place(w, c, o, k, fill, move); if (move) pts = Raid.move(w, q -> { BlockPos r = q.subtract(c.from); return c.has(r) || c.has(r.above()) && c.has(r.above(2)); }, f, k, op); now = f == null ? new ListTag() : Locks.put(w, c.rooms, f, move); }
        finally { Rec.calm(op); Rec.end(s); }
        if (!c.rooms.isEmpty()) { op.un.add(() -> { Locks.drop(w, now); if (move) Locks.put(w, c.rooms, q -> q, true); }); op.re.add(() -> { if (move) Locks.drop(w, c.rooms); Locks.put(w, now, q -> q, true); }); }
        if (move) note(p, "Перенос: было", s.src); s.sel = new Session.Sel(o, o.offset(c.rx(k) - 1, c.sy - 1, c.rz(k) - 1)); note(p, name, s.sel); s.sel.foot = new BitSet(); for (int x = 0; x < c.sx; x++) for (int z = 0; z < c.sz; z++) for (int y = 0; y < c.sy; y++) if (c.id[c.i(x, y, z)] >= 0) { s.sel.foot.set(Turn.z(k, x, z, c.sx, c.sz) * s.sel.w() + Turn.x(k, x, z, c.sx, c.sz)); break; }
        if (move) { s.hold = null; s.src = null; CompoundTag n = new CompoundTag(); Net.to(p, "free", n); sel(p, s); } int l = now.size(); StalEdit.say(p, (move ? "§aПеренесено" : "§aПоставлено") + (l + pts == 0 ? "" : "§7, вместе с этим" + (l > 0 ? " замков: " + l : "") + (pts > 0 ? " точек рейда: " + pts : "")) + " §7· Ctrl+Z — отменить"); state(p, s);
    }
    static void note(ServerPlayer p, String n, Session.Sel s) { StalEdit.Book.get(p.server).note(n, s.a, s.b); }
    static void state(ServerPlayer p, Session s) { CompoundTag n = new CompoundTag(); n.putInt("u", s.undo.size()); n.putInt("r", s.redo.size()); Net.to(p, "hist", n); }
    static void sel(ServerPlayer p, Session s) { CompoundTag n = new CompoundTag(); if (s.sel != null) { n.putLong("a", s.sel.a.asLong()); n.putLong("b", s.sel.b.asLong()); if (s.sel.foot != null) n.putLongArray("f", s.sel.foot.toLongArray()); n.putInt("n", Ops.count(p.serverLevel(), s.sel)); } Net.to(p, "sel", n); }
    /** кусок для призрака — частями: пакет не больше мегабайта */
    static void clip(ServerPlayer p, Clip c, boolean move) throws Exception { byte[] b = c.pack(); int m = 800_000, n = (b.length + m - 1) / m; for (int i = 0; i < n; i++) { CompoundTag t = new CompoundTag(); t.putInt("i", i); t.putInt("n", n); t.putBoolean("move", move); t.putByteArray("b", Arrays.copyOfRange(b, i * m, Math.min(b.length, (i + 1) * m))); Net.to(p, "clip", t); } }
}
