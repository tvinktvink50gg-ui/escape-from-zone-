package ru.tvink.stalloot;

import java.util.*;
import java.util.function.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.*;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.world.item.ItemStack;

/** Для редактора карты (staledit): замки переезжают вместе с домом, ключ на дверь — одним щелчком. Имена методов не менять */
public final class EditApi {
    /** замки, чей блок попал в область; tag — как в файле */
    public static ListTag in(MinecraftServer s, Predicate<BlockPos> in) { ListTag o = new ListTag(); Rooms r = Rooms.get(s); for (Tag q : r.save(new CompoundTag()).getList("l", 10)) if (in.test(BlockPos.of(((CompoundTag) q).getLong("p")))) o.add(q); return o; }
    public static void drop(MinecraftServer s, ListTag l) { if (l.isEmpty()) return; Rooms r = Rooms.get(s); for (Tag q : l) r.all.remove(BlockPos.of(((CompoundTag) q).getLong("p"))); done(s, r); }
    /** поставить замки на новых местах; вернёт, что получилось. move — тот же замок, иначе копия без его ящиков и точек */
    public static ListTag put(MinecraftServer s, ListTag l, UnaryOperator<BlockPos> f, boolean move) {
        if (l.isEmpty()) return new ListTag(); Rooms r = Rooms.get(s); CompoundTag t = new CompoundTag(); ListTag n = new ListTag(); for (Tag q : l) { CompoundTag c = ((CompoundTag) q).copy(); c.putLong("p", Rooms.canon(s.overworld(), f.apply(BlockPos.of(c.getLong("p")))).asLong()); c.putLongArray("b", Arrays.stream(c.getLongArray("b")).map(v -> f.apply(BlockPos.of(v)).asLong()).toArray()); if (!move) { c.put("u", new ListTag()); c.putLongArray("o", new long[0]); } n.add(c); }
        t.put("l", n); r.all.putAll(Rooms.read(t).all); done(s, r); return n;
    }
    private static void done(MinecraftServer s, Rooms r) { r.setDirty(); Rooms.push(s, s.overworld(), true); RoomEd.all(s); }

    /** закрыть выбранным в наборе слесаря ключом сразу, без окна */
    public static String lock(ServerPlayer p, BlockPos at) {
        if (!p.hasPermissions(2) || p.level() != p.server.overworld()) return "§cКлючи настраиваются в основном мире"; BlockPos b = Rooms.canon(p.level(), at); Rooms r = Rooms.get(p.server); Keys.Key k = Keys.ALL.get(LockTool.key(p.getMainHandItem())); Rooms.Room m = r.all.get(b); if (k == null || m == null) { boolean had = m != null; LockTool.block(p, b, had || k == null); m = r.all.get(b); return had || m == null ? "" : "§aЗакрыто: §f" + name(m.key); }
        m.key = k.id; done(p.server, r); return "§aТеперь открывает: §f" + k.name;
    }
    public static String unlock(ServerPlayer p, BlockPos at) { if (!p.hasPermissions(2) || p.level() != p.server.overworld()) return ""; BlockPos b = Rooms.canon(p.level(), at); if (!Rooms.get(p.server).all.containsKey(b)) return "§7Здесь нет замка"; RoomEd.remove(p.server, b, false); return "§eЗамок снят"; }
    /** взять в набор тот ключ, что у этой двери */
    public static String take(ServerPlayer p, BlockPos at) { Rooms.Room m = Rooms.get(p.server).all.get(Rooms.canon(p.level(), at)); Keys.Key k = m == null ? null : Keys.ALL.get(m.key); ItemStack s = p.getMainHandItem(); if (k == null || !s.is(LootMod.LOCKS.get())) return "§7Здесь нет замка"; s.getOrCreateTag().putString("key", k.id); s.getTag().putString("name", k.name); return "§aВыбран ключ: §f" + k.name; }
    public static void open(ServerPlayer p, BlockPos at) { if (at == null) RoomEd.open(p, null); else LockTool.block(p, Rooms.canon(p.level(), at)); }
    /** колесо: каким ключом закрывать или что класть */
    public static void cycle(ServerPlayer p, int d) { if (!p.isCreative()) return; if (p.getMainHandItem().is(LootMod.LOCKS.get())) { if (p.hasPermissions(2)) LockTool.cycle(p, d); } else Placer.cycle(p, d); }
    private static String name(String id) { Keys.Key k = Keys.ALL.get(id); return k == null ? "новый ключ" : k.name; }
}
