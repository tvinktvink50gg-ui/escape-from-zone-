package ru.tvink.stalbase;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.*;
import net.minecraft.nbt.*;
import net.minecraft.resources.*;
import net.minecraft.server.level.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.structure.templatesystem.*;
import net.minecraft.world.level.saveddata.SavedData;

/** Личные убежища: дверь на базе одна, за ней у каждого своя комната в отдельном измерении. Уровни улучшений хранятся здесь же (пока все 0). */
final class Shelter extends SavedData {
    static final ResourceKey<Level> DIM = ResourceKey.create(Registries.DIMENSION, new ResourceLocation(StalBase.ID, "shelter")); static final int STEP = 512, ROW = 64, Y = 64, VER = 1;
    static final class Room { int n, ver; final CompoundTag up = new CompoundTag(); }
    private final Map<UUID, Room> rooms = new HashMap<>(); private static StructureTemplate form;
    static Shelter get(net.minecraft.server.MinecraftServer s) { return s.overworld().getDataStorage().computeIfAbsent(Shelter::read, Shelter::new, "stalbase_shelters"); }
    static Shelter read(CompoundTag t) { Shelter s = new Shelter(); for (Tag q : t.getList("rooms", 10)) { CompoundTag c = (CompoundTag) q; Room r = new Room(); r.n = c.getInt("n"); r.ver = c.getInt("ver"); r.up.merge(c.getCompound("up")); s.rooms.put(c.getUUID("id"), r); } return s; }
    @Override public CompoundTag save(CompoundTag t) { ListTag l = new ListTag(); rooms.forEach((u, r) -> { CompoundTag c = new CompoundTag(); c.putUUID("id", u); c.putInt("n", r.n); c.putInt("ver", r.ver); c.put("up", r.up); l.add(c); }); t.put("rooms", l); return t; }
    static BlockPos origin(int n) { return new BlockPos(n % ROW * STEP, Y, n / ROW * STEP); }
    Room room(UUID u) { return rooms.computeIfAbsent(u, k -> { Room r = new Room(); r.n = rooms.size(); setDirty(); return r; }); }

    static boolean enter(ServerPlayer p) {
        ServerLevel w = p.server.getLevel(DIM); if (w == null) { StalBase.say(p, "Убежища ещё не созданы: перезапусти мир"); return false; } Shelter s = get(p.server); Room r = s.room(p.getUUID()); BlockPos o = origin(r.n);
        if (r.ver != VER) { if (!build(w, o)) return false; r.ver = VER; s.setDirty(); } p.stopRiding(); p.closeContainer(); p.teleportTo(w, o.getX() + Plan.enter[0], o.getY() + Plan.enter[1], o.getZ() + Plan.enter[2], (float) Plan.enter[3], 0); p.fallDistance = 0; marks(p); return true;
    }
    /** комната из base/shelter.nbt (вырезана из карты генератором); прежняя версия заменяется, вещи игрока — на личном складе, не в комнате */
    private static boolean build(ServerLevel w, BlockPos o) {
        try { if (form == null) { form = new StructureTemplate(); form.load(w.holderLookup(Registries.BLOCK), NbtIo.readCompressed(Plan.res("shelter.nbt"))); } form.placeInWorld(w, o, o, new StructurePlaceSettings().setKnownShape(true), w.random, 2 | 16); return true; } catch (Exception e) { StalBase.LOG.error("[база] убежище", e); return false; }
    }
    /** подписи ниш и дверь — для этой комнаты */
    static void marks(ServerPlayer p) {
        BlockPos o = origin(get(p.server).room(p.getUUID()).n); CompoundTag n = new CompoundTag(); ListTag l = new ListTag(); int[] e = Plan.exit; l.add(StalBase.mark(new Plan.Mark("leave", "", "Выход на базу", "ПКМ — выйти", new int[]{o.getX() + e[0] - 1, o.getY() + e[1], o.getZ() + e[2], o.getX() + e[3], o.getY() + e[4], o.getZ() + e[5]})));
        for (Plan.Mark m : Plan.SLOTS) { int[] b = m.b(); l.add(StalBase.mark(new Plan.Mark("label", m.id(), m.text(), m.hint(), new int[]{o.getX() + b[0], o.getY() + b[1], o.getZ() + b[2], o.getX() + b[3], o.getY() + b[4], o.getZ() + b[5]}))); } n.put("l", l); Net.to(p, "marks", n);
    }
}
