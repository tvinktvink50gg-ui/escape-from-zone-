package ru.stalker.stalinv;

import net.minecraft.nbt.*;
import net.minecraft.server.level.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.saveddata.SavedData;

/** Чужое хранилище рядом с рюкзаком: личный склад или сундук. */
public final class Box {
    public int looking = -1, left; public Runnable found, tickle;                             // обыск: какой предмет осматривают, сколько тиков осталось
    public final Container c; public final Grid grid; public final String title; public final boolean stash;
    Box(Container c, Grid g, String title, boolean stash) { this.c = c; this.grid = g; this.title = title; this.stash = stash; }
    private static <K, V> java.util.Map<K, V> lru() { return new java.util.LinkedHashMap<>(64, .75f, true) { @Override protected boolean removeEldestEntry(java.util.Map.Entry<K, V> e) { return size() > 256; } }; }
    static final int COLS = 10; private static final java.util.Map<Container, Grid> SHARED = lru();   // раскладка сундука — одна на всех, кто смотрит

    public static Box chest(Container c, String title) { Grid g = SHARED.computeIfAbsent(c, k -> new Grid(COLS, Math.max(4, (c.getContainerSize() + COLS - 1) / COLS + 1), true, c, 0, c.getContainerSize())); return new Box(c, g, title, false); }
    static Box client(int n, int rows, String title, boolean stash) { Container c = new SimpleContainer(n); return new Box(c, new Grid(COLS, rows, false, c, 0, n), title, stash); }

    /** добыча: пока не обыскано, предметы видны только силуэтом и открываются по одному */
    public static Box loot(Container c, String title, boolean hidden, Runnable found) { boolean fresh = !SHARED.containsKey(c); Box b = chest(c, title); if (hidden && fresh) { b.grid.settle(); b.grid.hideAll(); } b.found = found; return b; }
    public static void forget(Container c) { SHARED.remove(c); }
    void search(net.minecraft.server.level.ServerPlayer p) {
        if (stash) return; if (looking >= 0 && (!grid.hid[looking] || grid.get(looking).isEmpty())) looking = -1; if (looking < 0) { looking = grid.nextHidden(); if (looking < 0) return; left = 14 + Math.min(26, Sizes.area(grid.get(looking)) * 3); }
        if (--left > 0) return; grid.hid[looking] = false; looking = -1; p.level().playSound(null, p.blockPosition(), net.minecraft.sounds.SoundEvents.ARMOR_EQUIP_LEATHER, net.minecraft.sounds.SoundSource.PLAYERS, .35f, .8f + p.getRandom().nextFloat() * .5f); if (tickle != null) tickle.run(); if (grid.nextHidden() < 0 && found != null) found.run();
    }

    /** тело: инвентарь, броня и всё, что было в рюкзаке, — одной сеткой */
    static class Body implements Container {
        final java.util.List<java.util.List<ItemStack>> parts; final java.util.function.Predicate<Player> ok; final int extra;
        Body(java.util.List<java.util.List<ItemStack>> p, java.util.function.Predicate<Player> ok) { parts = p; this.ok = ok; extra = Math.max(80, p.get(p.size() - 1).size()); }
        private int fixed() { int n = 0; for (int i = 0; i < parts.size() - 1; i++) n += parts.get(i).size(); return n; }
        @Override public int getContainerSize() { return fixed() + extra; }
        @Override public boolean isEmpty() { for (var l : parts) for (ItemStack t : l) if (!t.isEmpty()) return false; return true; }
        @Override public ItemStack getItem(int i) { for (int k = 0; k < parts.size(); k++) { var l = parts.get(k); if (i < l.size()) return l.get(i); if (k == parts.size() - 1) return ItemStack.EMPTY; i -= l.size(); } return ItemStack.EMPTY; }
        @Override public void setItem(int i, ItemStack t) { for (int k = 0; k < parts.size(); k++) { var l = parts.get(k); if (i < l.size()) { l.set(i, t); return; } if (k == parts.size() - 1) { if (t.isEmpty()) return; while (l.size() <= i) l.add(ItemStack.EMPTY); l.set(i, t); return; } i -= l.size(); } }
        @Override public ItemStack removeItem(int i, int n) { ItemStack t = getItem(i), o = t.split(n); if (t.isEmpty()) setItem(i, ItemStack.EMPTY); return o; }
        @Override public ItemStack removeItemNoUpdate(int i) { ItemStack t = getItem(i); setItem(i, ItemStack.EMPTY); return t; }
        @Override public void setChanged() { }
        @Override public boolean stillValid(Player p) { return ok.test(p); }
        @Override public void clearContent() { for (var l : parts) for (int i = 0; i < l.size(); i++) l.set(i, ItemStack.EMPTY); }
    }
    private static final java.util.Map<Object, Body> BODIES = lru();
    /** тело из мода corpse (без зависимости от него) */
    @SuppressWarnings("unchecked") static Box corpse(Object menu, Player who) throws ReflectiveOperationException {
        Object e = menu.getClass().getMethod("getCorpse").invoke(menu); if (!(boolean) menu.getClass().getMethod("isEditable").invoke(menu) || (boolean) menu.getClass().getMethod("isHistory").invoke(menu)) return null;
        var ent = (net.minecraft.world.entity.Entity) e; boolean fresh = !BODIES.containsKey(e); Body b = BODIES.get(e);
        if (b == null) { Object d = e.getClass().getMethod("getDeath").invoke(e); java.util.List<java.util.List<ItemStack>> l = new java.util.ArrayList<>(); for (String q : new String[]{"getMainInventory", "getArmorInventory", "getOffHandInventory", "getAdditionalItems"}) l.add((java.util.List<ItemStack>) d.getClass().getMethod(q).invoke(d)); b = new Body(l, p -> ent.isAlive() && ent.distanceTo(p) < 8); BODIES.put(e, b); }
        boolean mine = false; try { var u = (java.util.Optional<java.util.UUID>) e.getClass().getMethod("getCorpseUUID").invoke(e); mine = u.isPresent() && u.get().equals(who.getUUID()); } catch (ReflectiveOperationException ignored) { }
        String n = ""; try { n = String.valueOf(e.getClass().getMethod("getCorpseName").invoke(e)); } catch (ReflectiveOperationException ignored) { } return loot(b, n.isBlank() ? "Тело" : "Тело: " + n, fresh && !mine, null);
    }

    /** личный склад игрока: world/data/stalstash_<uuid>.dat */
    static class Stash extends SavedData {
        static final int N = 200, ROWS = 30; final SimpleContainer c = new SimpleContainer(N) { @Override public void setChanged() { super.setChanged(); Stash.this.setDirty(); } }; final Grid g = new Grid(COLS, ROWS, false, c, 0, N);
        static Stash read(CompoundTag t) { Stash s = new Stash(); for (Tag q : t.getList("items", 10)) { CompoundTag i = (CompoundTag) q; int k = i.getInt("Slot"); if (k >= 0 && k < N) s.c.setItem(k, ItemStack.of(i)); } s.g.load(t.getIntArray("grid")); s.setDirty(false); return s; }
        @Override public CompoundTag save(CompoundTag t) { ListTag l = new ListTag(); for (int i = 0; i < N; i++) if (!c.getItem(i).isEmpty()) { CompoundTag q = new CompoundTag(); q.putInt("Slot", i); c.getItem(i).save(q); l.add(q); } t.put("items", l); t.putIntArray("grid", g.save()); return t; }
        static Stash of(Player p) { return ((ServerLevel) p.level()).getServer().overworld().getDataStorage().computeIfAbsent(Stash::read, Stash::new, "stalstash_" + p.getUUID()); }
    }
    public static Box stash(Player p) { Stash s = Stash.of(p); return new Box(s.c, s.g, "Личный склад", true); }
}
