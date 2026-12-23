package ru.stalker.stalinv;

import net.minecraft.nbt.*;
import net.minecraft.server.level.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.saveddata.SavedData;

/** Чужое хранилище рядом с рюкзаком: личный склад или сундук. */
public final class Box {
    public final Container c; public final Grid grid; public final String title; public final boolean stash;
    Box(Container c, Grid g, String title, boolean stash) { this.c = c; this.grid = g; this.title = title; this.stash = stash; }
    static final int COLS = 10; private static final java.util.Map<Container, Grid> SHARED = new java.util.WeakHashMap<>();   // раскладка сундука — одна на всех, кто смотрит

    static Box chest(Container c, String title) { Grid g = SHARED.computeIfAbsent(c, k -> new Grid(COLS, Math.max(4, (c.getContainerSize() + COLS - 1) / COLS + 1), true, c, 0, c.getContainerSize())); return new Box(c, g, title, false); }
    static Box client(int n, int rows, String title, boolean stash) { Container c = new SimpleContainer(n); return new Box(c, new Grid(COLS, rows, false, c, 0, n), title, stash); }

    /** личный склад игрока: world/data/stalstash_<uuid>.dat */
    static class Stash extends SavedData {
        static final int N = 200, ROWS = 30; final SimpleContainer c = new SimpleContainer(N) { @Override public void setChanged() { super.setChanged(); Stash.this.setDirty(); } }; final Grid g = new Grid(COLS, ROWS, false, c, 0, N);
        static Stash read(CompoundTag t) { Stash s = new Stash(); for (Tag q : t.getList("items", 10)) { CompoundTag i = (CompoundTag) q; int k = i.getInt("Slot"); if (k >= 0 && k < N) s.c.setItem(k, ItemStack.of(i)); } s.g.load(t.getIntArray("grid")); s.setDirty(false); return s; }
        @Override public CompoundTag save(CompoundTag t) { ListTag l = new ListTag(); for (int i = 0; i < N; i++) if (!c.getItem(i).isEmpty()) { CompoundTag q = new CompoundTag(); q.putInt("Slot", i); c.getItem(i).save(q); l.add(q); } t.put("items", l); t.putIntArray("grid", g.save()); return t; }
        static Stash of(Player p) { return ((ServerLevel) p.level()).getServer().overworld().getDataStorage().computeIfAbsent(Stash::read, Stash::new, "stalstash_" + p.getUUID()); }
    }
    static Box stash(Player p) { Stash s = Stash.of(p); return new Box(s.c, s.g, "Личный склад", true); }
}
