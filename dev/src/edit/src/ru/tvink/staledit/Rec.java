package ru.tvink.staledit;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/** Запись правок для «Отменить» и «Вернуть». Пока идёт правка (cur), каждый блок перед заменой запоминается сам — LevelMixin */
public final class Rec {
    record Cell(BlockState s, CompoundTag t) { }
    static final class Op {
        final ServerLevel w; final String name; final LinkedHashMap<BlockPos, Cell> cells = new LinkedHashMap<>(); final List<CompoundTag> gone = new ArrayList<>(); final List<UUID> came = new ArrayList<>(); final List<Runnable> un = new ArrayList<>(), re = new ArrayList<>();
        Op(ServerLevel w, String n) { this.w = w; name = n; } boolean empty() { return cells.isEmpty() && gone.isEmpty() && came.isEmpty() && un.isEmpty(); }
    }
    static final int SET = 2 | 16 | 32; static Op cur;

    public static void note(Level w, BlockPos p) { Op o = cur; if (o == null || o.w != w || o.cells.containsKey(p) || w.isOutsideBuildHeight(p)) return; o.cells.put(p.immutable(), cell(o.w, p)); }
    static Cell cell(ServerLevel w, BlockPos p) { BlockState s = w.getBlockState(p); BlockEntity e = s.hasBlockEntity() ? w.getBlockEntity(p) : null; return new Cell(s, e == null ? null : e.saveWithFullMetadata()); }
    static void near(ServerLevel w, BlockPos p, int r) { for (BlockPos q : BlockPos.betweenClosed(p.offset(-r, -r, -r), p.offset(r, r, r))) if (w.getBlockState(q).hasBlockEntity()) note(w, q); }
    static void begin(ServerLevel w, String name) { cur = new Op(w, name); }
    /** закончить и положить в историю */
    static Op end(Session s) { Op o = cur; cur = null; if (o != null) push(s, o); return o; }
    static void push(Session s, Op o) {
        o.cells.entrySet().removeIf(e -> { Cell c = e.getValue(); if (o.w.getBlockState(e.getKey()) != c.s) return false; return c.t == null || c.t.equals(cell(o.w, e.getKey()).t); }); if (o.empty()) return; s.undo.push(o); s.redo.clear(); long n = 0; int k = 0; for (var it = s.undo.iterator(); it.hasNext(); ) { n += it.next().cells.size() + 1; if (++k > 300 || n > 3_000_000 && k > 1) it.remove(); }
    }

    /** поставить блок без падения содержимого и без перестройки соседей */
    static void put(ServerLevel w, BlockPos p, BlockState s, CompoundTag t) {
        BlockState o = w.getBlockState(p); if (o == s && t == null && !s.hasBlockEntity()) return; note(w, p); if (o.hasBlockEntity()) w.removeBlockEntity(p); w.setBlock(p, s, SET);
        if (t != null && s.hasBlockEntity()) { BlockEntity e = w.getBlockEntity(p); if (e != null) { t = t.copy(); t.putInt("x", p.getX()); t.putInt("y", p.getY()); t.putInt("z", p.getZ()); e.load(t); e.setChanged(); w.sendBlockUpdated(p, s, s, 2); } }
    }
    /** песок и гравий, поставленные правкой, не осыпаются: иначе «Отменить» оставило бы упавшее */
    static void calm(Op o) { if (o.cells.isEmpty()) return; int[] m = {Integer.MAX_VALUE, Integer.MAX_VALUE, Integer.MAX_VALUE, Integer.MIN_VALUE, Integer.MIN_VALUE, Integer.MIN_VALUE}; for (BlockPos p : o.cells.keySet()) { m[0] = Math.min(m[0], p.getX()); m[1] = Math.min(m[1], p.getY()); m[2] = Math.min(m[2], p.getZ()); m[3] = Math.max(m[3], p.getX()); m[4] = Math.max(m[4], p.getY()); m[5] = Math.max(m[5], p.getZ()); } o.w.getBlockTicks().clearArea(new net.minecraft.world.level.levelgen.structure.BoundingBox(m[0], m[1], m[2], m[3], m[4], m[5])); }
    static Entity spawn(ServerLevel w, CompoundTag t) { Entity e = EntityType.loadEntityRecursive(t, w, q -> q); return e != null && w.addFreshEntity(e) ? e : null; }
    static CompoundTag take(Entity e) { CompoundTag t = new CompoundTag(); return e.save(t) ? t : null; }

    /** отменить или вернуть: положение «до» меняется местами с нынешним */
    static Op swap(Op o, boolean undo) {
        Op r = new Op(o.w, o.name); for (BlockPos p : o.cells.keySet()) o.w.getChunk(p); for (UUID u : o.came) { Entity e = o.w.getEntity(u); if (e != null) { CompoundTag t = take(e); if (t != null) r.gone.add(t); e.discard(); } }
        cur = r; try { for (var c : o.cells.entrySet()) note(o.w, c.getKey()); for (BlockPos p : o.cells.keySet()) if (o.w.getBlockState(p).hasBlockEntity()) o.w.removeBlockEntity(p); for (var c : o.cells.entrySet()) put(o.w, c.getKey(), c.getValue().s, c.getValue().t); } finally { cur = null; } calm(r);
        for (CompoundTag t : o.gone) { Entity e = spawn(o.w, t); if (e != null) r.came.add(e.getUUID()); } r.un.addAll(o.un); r.re.addAll(o.re); (undo ? o.un : o.re).forEach(Runnable::run); return r;
    }
    static String step(Session s, boolean undo) { Deque<Op> a = undo ? s.undo : s.redo, b = undo ? s.redo : s.undo; if (a.isEmpty()) return undo ? "§7Отменять нечего" : "§7Возвращать нечего"; Op o = a.pop(); b.push(swap(o, undo)); return (undo ? "§eОтменено: §f" : "§aВозвращено: §f") + o.name; }
}
