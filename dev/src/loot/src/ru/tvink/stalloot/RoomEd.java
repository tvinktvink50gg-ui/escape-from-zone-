package ru.tvink.stalloot;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.*;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.world.item.ItemStack;
import ru.stalker.stalinv.Extra;

/** Редактор «Комнаты, ключи, добыча»: всё правится в окне, файлы config переписываются сами. Только операторам */
final class RoomEd {
    static final Set<UUID> OPEN = new HashSet<>();
    static void open(ServerPlayer p, BlockPos b) { if (!p.hasPermissions(2)) return; OPEN.add(p.getUUID()); CompoundTag t = data(p.server); t.putBoolean("open", true); if (b != null) t.putLong("sel", b.asLong()); Net.to(p, "rooms", t); }
    static void send(ServerPlayer p) { if (OPEN.contains(p.getUUID())) Net.to(p, "rooms", data(p.server)); }
    static void all(MinecraftServer s) { for (ServerPlayer p : s.getPlayerList().getPlayers()) send(p); }
    static CompoundTag data(MinecraftServer s) {
        CompoundTag t = new CompoundTag(); ListTag r = new ListTag(); for (Rooms.Room m : Rooms.get(s).all.values()) { CompoundTag c = new CompoundTag(); c.putLong("p", m.p.asLong()); c.putString("n", m.name); c.putString("k", m.key); c.putString("c", m.cat); c.putString("w", RoomMaker.place(s, m.p)); c.putInt("b", m.put.size()); r.add(c); } t.put("rooms", r);
        ListTag k = new ListTag(); for (Keys.Key q : Keys.ALL.values()) { CompoundTag c = new CompoundTag(); c.putString("id", q.id); c.putString("n", q.name); c.putString("t", q.kind); c.putString("h", q.hint); c.putInt("u", q.uses); CompoundTag w = new CompoundTag(); q.where.forEach(w::putInt); c.put("w", w); k.add(c); } t.put("keys", k);
        ListTag l = new ListTag(); Tables.CATS.forEach((id, rows) -> { CompoundTag c = new CompoundTag(); c.putString("id", id); c.putString("n", Tables.NAMES.getOrDefault(id, id)); ListTag a = new ListTag(); for (Tables.Row q : rows) { CompoundTag e = new CompoundTag(); if (q.ref() != null) e.putString("r", q.ref()); else e.put("i", q.item().save(new CompoundTag())); e.putInt("a", q.min()); e.putInt("b", q.max()); e.putInt("w", q.weight()); a.add(e); } c.put("l", a); l.add(c); }); t.put("cats", l); return t;
    }
    static String cut(String s, int n) { s = s.replaceAll("[\\n\\r§]", " "); return s.length() > n ? s.substring(0, n) : s; }
    static int lim(int v, int a, int b) { return Math.max(a, Math.min(b, v)); }
    static void remove(MinecraftServer s, BlockPos p, boolean things) { Rooms r = Rooms.get(s); Rooms.Room m = r.all.remove(p); if (m == null) return; if (things) RoomMaker.clear(s.overworld(), m); r.setDirty(); Rooms.push(s, s.overworld(), true); all(s); }

    static void run(ServerPlayer p, String a, CompoundTag t) {
        if (!p.hasPermissions(2)) return; if (a.equals("r_close")) { OPEN.remove(p.getUUID()); return; } MinecraftServer s = p.server; Rooms R = Rooms.get(s); Rooms.Room m = t.contains("p") ? R.all.get(BlockPos.of(t.getLong("p"))) : null; Keys.Key k = Keys.ALL.get(t.getString("id")); String cat = t.getString("cat"); List<Tables.Row> L = Tables.CATS.get(cat); int i = t.getInt("i"); ServerLevel w = s.overworld(); CompoundTag back = new CompoundTag();
        switch (a) {
            case "r_set" -> { if (m == null) return; if (t.contains("n")) m.name = cut(t.getString("n"), 40); if (t.contains("k") && Keys.ALL.containsKey(t.getString("k"))) m.key = t.getString("k"); if (t.contains("c")) { m.cat = Tables.CATS.containsKey(t.getString("c")) ? t.getString("c") : ""; w.getChunk(m.p); Rooms.stock(w, m); } R.setDirty(); }
            case "r_del" -> { if (m == null) return; remove(s, m.p, t.getBoolean("all")); return; }
            case "r_tp" -> { if (m == null) return; w.getChunk(m.p); BlockPos q = m.p; for (var f : net.minecraft.core.Direction.Plane.HORIZONTAL) { BlockPos b = m.p.relative(f); if (Rooms.pass(w, b) && Rooms.pass(w, b.above())) { q = b; Set<BlockPos> in = Rooms.inside(w, m.p, 900); if (in == null || !in.contains(b)) { BlockPos far = b.relative(f); if (Rooms.pass(w, far) && Rooms.pass(w, far.above()) && !Rooms.pass(w, far.below())) q = far; break; } } } p.teleportTo(w, q.getX() + .5, q.getY(), q.getZ() + .5, (float) Math.toDegrees(Math.atan2(-(m.p.getX() - q.getX()), m.p.getZ() - q.getZ())), 0); return; }
            case "r_box" -> { if (m == null) return; w.getChunk(m.p); int n = RoomMaker.furnish(w, m); R.setDirty(); back.putString("msg", n > 0 ? "Поставлено ящиков: " + n : "Комната не найдена или нет места: нужна замкнутая, с целыми окнами"); }
            case "r_empty" -> { if (m == null) return; RoomMaker.clear(w, m); R.setDirty(); back.putString("msg", "Поставленное редактором убрано"); }
            case "r_auto" -> { String e = RoomMaker.start(p, lim(t.getInt("n"), 1, 8)); back.putString("msg", e == null ? "Ищу комнаты на локациях…" : e); }
            case "k_new" -> { Keys.Key q = Keys.create("Новый ключ", "brass"); back.putString("key", q.id); Keys.save(); }
            case "k_set" -> { if (k == null) return; if (t.contains("n")) k.name = cut(t.getString("n"), 40); if (t.contains("t")) k.kind = t.getString("t"); if (t.contains("h")) k.hint = cut(t.getString("h"), 90); if (t.contains("u")) k.uses = lim(t.getInt("u"), 0, 99); if (t.contains("c")) { int v = lim(t.getInt("v"), 0, 100); if (v == 0) k.where.remove(t.getString("c")); else k.where.put(t.getString("c"), v); } Keys.save(); }
            case "k_del" -> { if (k == null) return; Keys.ALL.remove(k.id); Keys.save(); }
            case "k_give" -> { if (k == null) return; ItemStack r = Extra.give(p, Keys.stack(k)); if (!r.isEmpty()) p.getInventory().add(r); back.putString("msg", "«" + k.name + "» у тебя в рюкзаке"); }
            case "c_new" -> { String id = "cat" + (System.currentTimeMillis() / 1000 % 10000000); Tables.CATS.put(id, new ArrayList<>(L == null ? List.of() : L)); Tables.NAMES.put(id, L == null ? "Новый набор" : Tables.NAMES.get(cat) + " (копия)"); back.putString("cat", id); Tables.save(); }
            case "c_set" -> { if (L == null) return; Tables.NAMES.put(cat, cut(t.getString("n"), 32)); Tables.save(); }
            case "c_del" -> { if (L == null || Tables.CATS.size() < 2) return; String u = LootMod.BOXES.entrySet().stream().filter(e -> e.getValue().get("cat").getAsString().equals(cat)).map(e -> e.getValue().get("name").getAsString()).findFirst().orElse(null); if (u != null) { back.putString("msg", "Нельзя: из этого набора наполняется «" + u + "»"); break; } Tables.CATS.remove(cat); Tables.NAMES.remove(cat); for (var e : Tables.CATS.values()) e.removeIf(q -> cat.equals(q.ref())); Tables.save(); }
            case "c_add" -> { if (L == null || L.size() > 200) return; if (t.contains("ref")) { if (Tables.CATS.containsKey(t.getString("ref")) && !t.getString("ref").equals(cat)) L.add(new Tables.Row(ItemStack.EMPTY, t.getString("ref"), 1, 1, 10)); } else { ItemStack q = ItemStack.of(t.getCompound("item")); if (q.isEmpty()) return; int n = q.getCount(); q.setCount(1); L.add(new Tables.Row(q, null, 1, Math.max(1, n), 10)); } Tables.save(); }
            case "c_row" -> { if (L == null || i < 0 || i >= L.size()) return; Tables.Row q = L.get(i); int lo = lim(t.contains("a") ? t.getInt("a") : q.min(), 1, 999), hi = lim(t.contains("b") ? t.getInt("b") : q.max(), 1, 999); if (lo > hi) { if (t.contains("a")) hi = lo; else lo = hi; } L.set(i, new Tables.Row(q.item(), q.ref(), lo, hi, lim(t.contains("w") ? t.getInt("w") : q.weight(), 1, 999))); Tables.save(); }
            case "c_rm" -> { if (L == null || i < 0 || i >= L.size()) return; L.remove(i); Tables.save(); }
            default -> { return; }
        }
        for (ServerLevel x : s.getAllLevels()) Rooms.push(s, x, false); CompoundTag d = data(s); for (ServerPlayer q : s.getPlayerList().getPlayers()) if (q != p && OPEN.contains(q.getUUID())) Net.to(q, "rooms", d); d.merge(back); Net.to(p, "rooms", d);
    }
}
