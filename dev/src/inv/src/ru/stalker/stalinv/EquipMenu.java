package ru.stalker.stalinv;

import com.mojang.datafixers.util.Pair;
import java.util.*;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.inventory.*;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.EnchantmentHelper;

/** Снаряжение + рюкзак клетками + сумка; с Box — ещё и склад или сундук слева. */
public class EquipMenu extends AbstractContainerMenu {
    public static final int W = 632, H = 350, TOP = 26, CELL = 24, COLS = Packs.COLS, ROWS = Packs.ROWS, BOX_X = 8, BOX_Y = 46, RX = 418;      // RX — где начинаются карманы, разгрузка и рюкзак
    public static final int S_SUIT = 0, S_RIG = 6, S_PACK = 7, S_WEAPON = 8, S_BELT = 12, S_QUICK = 17, S_GRID = 22, S_POUCH = 110, S_BOX = 114;
    public final Player owner; public final Container extra, belt; public final String faction; public final Box box; public final Grid bag, pouch; private int tick;

    public EquipMenu(int id, Inventory inv, Container extra, Container belt, String faction, Box box) {
        super(StalInv.EQUIP.get(), id); this.owner = inv.player; this.extra = extra; this.belt = belt; this.faction = faction == null ? "" : faction; this.box = box;
        if (owner.level().isClientSide) { bag = new Grid(COLS, ROWS, false, inv, 9, 27, extra, Extra.BAG, Extra.BAG_N); pouch = new Grid(2, 2, false, extra, Extra.POUCH, 4); bag.worn = pouch.worn = true; } else { Extra.settle(owner); bag = Extra.grids(owner).bag(); pouch = Extra.grids(owner).pouch(); }
        boolean b = box != null; int[][] gear = b ? new int[][]{{329, 44}, {355, 44}, {303, 74}, {329, 74}, {277, 44}, {303, 44}, {381, 44}, {277, 74}} : new int[][]{{14, 142}, {14, 108}, {176, 108}, {176, 142}, {14, 40}, {14, 74}, {176, 74}, {176, 40}};   // порядок — Wear.SLOT
        addSlot(new ArmorSlot(inv, 38, gear[0][0], gear[0][1], EquipmentSlot.CHEST, owner) { @Override public boolean mayPlace(ItemStack t) { return super.mayPlace(t) && Wear.why(owner, extra, "suit", t) == null; } });
        for (int i = 1; i < Wear.SLOT.length; i++) { String k = Wear.SLOT[i]; if (k.equals("grenade")) addSlot(new Slot(extra, Extra.GRENADE + i - 2, gear[i][0], gear[i][1]) { @Override public boolean mayPlace(ItemStack t) { return Sizes.grenade(t); } }); else addSlot(new OneSlot(extra, Wear.extra(k), gear[i][0], gear[i][1]) { @Override public boolean mayPlace(ItemStack t) { return Sizes.slot(t, k) && Wear.why(owner, extra, k, t) == null; } }); }
        for (int i = 0; i < 4; i++) addSlot(new Hidden(inv, i) { @Override public boolean mayPlace(ItemStack t) { return Hands.hand(t); } });
        for (int i = 0; i < 5; i++) addSlot(new BeltSlot(belt, i, b ? 277 + i * 26 : 14 + (int) Math.round(i * 40.5), b ? 258 : 272)); for (int i = 0; i < 5; i++) addSlot(new Slot(inv, 4 + i, b ? 277 + i * 26 : 14 + (int) Math.round(i * 40.5), b ? 304 : 318) { @Override public boolean mayPlace(ItemStack t) { return Hands.quick(t) && Sizes.area(t) <= 4; } });
        for (int i = 0; i < 27; i++) addSlot(new Hidden(inv, 9 + i)); for (int i = 0; i < 61; i++) addSlot(new Hidden(extra, 5 + i)); for (int i = 0; i < 4; i++) addSlot(new Hidden(extra, Extra.POUCH + i));
        if (b) { for (int i = 0; i < box.c.getContainerSize(); i++) addSlot(new Hidden(box.c, i)); box.c.startOpen(owner); } track(bag); track(pouch); if (b) { track(box.grid); addDataSlot(new DataSlot() { @Override public int get() { return box.looking + 1; } @Override public void set(int v) { box.looking = v - 1; } }); }
    }
    static EquipMenu client(int id, Inventory inv, FriendlyByteBuf b) {
        try { String f = b.readUtf(); Box x = null; if (b.readBoolean()) { int n = b.readVarInt(), rows = b.readVarInt(); x = Box.client(n, rows, b.readUtf(), b.readBoolean()); } return new EquipMenu(id, inv, new SimpleContainer(Extra.SIZE), ArtBelt.clientContainer(), f, x); } catch (RuntimeException e) { com.mojang.logging.LogUtils.getLogger().error("[stalinv] client menu", e); throw e; }
    }
    /** где в окне оружейные ячейки: x, y, ширина, высота */
    public int[] weapon(int i) { if (box != null) return new int[]{273, 102 + i * 34, 128, 31}; return i < 2 ? new int[]{8 + i * 97, 184, 93, 32} : new int[]{i == 2 ? 8 : 122, 219, i == 2 ? 111 : 76, 28}; }
    public int[] pouchPos() { return new int[]{RX + 148, 42}; }
    /** участки сетки рюкзака, как сейчас надето (пересчитываются и в окне, и на сервере) */
    public List<Packs.Part> parts() { Packs.layout(owner, extra, bag); String k = bag.zkey; if (!k.equals(pkey)) { pkey = k; parts = Packs.parts(owner, extra); } return parts; } private String pkey = "?"; private List<Packs.Part> parts = List.of();
    /** где в окне участок: слева сверху; подсумки — с зазором */
    public int[] partPos(Packs.Part p) { int n = 0; if (p.kind() == Packs.RIG) for (Packs.Part q : parts) if (q.kind() == Packs.RIG && q.x() < p.x()) n++; return new int[]{RX + p.x() * CELL + n * 3, p.kind() == Packs.POCKET ? 42 : p.kind() == Packs.RIG ? 110 : 176}; }

    private void track(Grid g) {
        for (int i = 0; i < g.size(); i++) { int k = i; addDataSlot(new DataSlot() { @Override public int get() { return g.code(k); } @Override public void set(int v) { g.code(k, v); } }); }
        addDataSlot(new DataSlot() { @Override public int get() { return g.rows; } @Override public void set(int v) { g.rows = v; } });
    }
    public Grid grid(int g) { return g == 0 ? bag : g == 1 ? pouch : box == null ? null : box.grid; }
    public Slot slot(int g, int s) { return slots.get((g == 0 ? S_GRID : g == 1 ? S_POUCH : S_BOX) + s); }

    @Override public void broadcastChanges() { if (!owner.level().isClientSide) { Extra.settle(owner); if (box != null) { for (ItemStack t : box.grid.settle()) owner.drop(t, false); if (tick != owner.tickCount) { tick = owner.tickCount; box.search((ServerPlayer) owner); } } } super.broadcastChanges(); }
    @Override public boolean stillValid(Player p) { return p.isAlive() && (box == null || box.stash || box.c.stillValid(p)); }
    @Override public void removed(Player p) {
        if (!p.level().isClientSide) { ItemStack c = getCarried(); if (!c.isEmpty()) { setCarried(ItemStack.EMPTY); if (p.isAlive() && !((ServerPlayer) p).hasDisconnected()) c = Extra.give(p, c); if (!c.isEmpty()) p.drop(c, false); } }
        super.removed(p); if (box != null) box.c.stopOpen(p); if (!p.level().isClientSide) { Extra.settle(p); Extra.save(p); }
    }

    /** снимают рюкзак, разгрузку или костюм с подсумками: содержимое уходит внутрь вещи (не снялась — Extra.settle выложит обратно) */
    @Override public void clicked(int i, int b, ClickType t, Player p) {
        if (!p.level().isClientSide && t != ClickType.QUICK_CRAFT && (i == S_PACK || i == S_RIG || i == S_SUIT) && slots.get(i).hasItem()) { Extra.settle(p); if (i == S_PACK) Packs.stow(p, extra, Packs.PACK); else if (i == S_RIG || extra.getItem(Extra.RIG).isEmpty()) Packs.stow(p, extra, Packs.RIG); }
        super.clicked(i, b, t, p); if (!p.level().isClientSide) Extra.settle(p);
    }

    // ------------------------------------------------------------------ действия с сеткой (только на сервере)
    static final int CLICK = 0, QUICK = 1, DROP = 2, HOTBAR = 3, SORT = 4, TURN = 5, SIZE = 6, KG = 7, BONUS = 8, USE = 9;
    void act(ServerPlayer p, int op, int gi, int a, int b, int f) {
        if (op == SIZE || op == KG || op == BONUS) { if (!p.hasPermissions(2)) return; ItemStack t = gi == 3 ? a >= 0 && a < S_GRID ? slots.get(a).getItem() : ItemStack.EMPTY : grid(gi) != null && has(grid(gi), a) ? grid(gi).get(a) : ItemStack.EMPTY; if (!t.isEmpty()) { if (op == SIZE) Sizes.set(t, b & 15, b >> 4 & 15); else Carry.set(t, op == BONUS, b / 100.0); Net2.rules(); broadcastChanges(); } return; }
        if (op == USE) { if (gi == 3 ? a >= 0 && a < 9 && Hands.usable(p.getInventory().getItem(a)) : gi < 2 && has(grid(gi), a) && Hands.usable(grid(gi).get(a))) Hands.use(p, gi, a); broadcastChanges(); return; }
        Grid g = grid(gi); if (g == null || p.isSpectator()) return; boolean right = (f & 1) != 0, rot = (f & 2) != 0;
        switch (op) {
            case CLICK -> click(g, a, b, right, rot);
            case QUICK -> { if (has(g, a)) quick(p, gi, g, a); }
            case DROP -> { if (has(g, a)) p.drop(g.take(a, right ? 1 : g.get(a).getCount()), true); }
            case HOTBAR -> { if (b < 0 || b > 8 || has(g, a) && !(b < 4 ? Hands.hand(g.get(a)) : Hands.quick(g.get(a)))) return; ItemStack h = p.getInventory().getItem(b); if (has(g, a)) { ItemStack t = g.get(a); if (b > 3 && Sizes.area(t) > 4) return; t = g.take(a, t.getCount()); p.getInventory().setItem(b, t); if (!h.isEmpty()) { ItemStack r = g.insert(h); if (!r.isEmpty()) r = Extra.give(p, r); if (!r.isEmpty()) p.drop(r, false); } } }
            case SORT -> { if (g.nextHidden() < 0) g.sort(); }
            case TURN -> { if (has(g, a)) g.turn(a); }
        }
        p.getInventory().setChanged(); if (box != null) box.c.setChanged(); broadcastChanges();
    }
    private static boolean has(Grid g, int s) { return s >= 0 && s < g.size() && !g.hid[s] && !g.get(s).isEmpty(); }
    private void click(Grid g, int a, int hover, boolean right, boolean rot) {
        ItemStack c = getCarried(); int hs = hover < 0 || hover >= g.cols * g.rows ? -1 : g.at(hover); if (hs >= 0 && g.hid[hs]) return;
        if (c.isEmpty()) { if (hs >= 0) setCarried(g.take(hs, right ? (g.get(hs).getCount() + 1) / 2 : g.get(hs).getCount())); return; }
        if (hs >= 0 && c.isStackable() && ItemStack.isSameItemSameTags(g.get(hs), c)) { ItemStack o = g.get(hs); int k = Math.min(right ? 1 : c.getCount(), g.max(hs, o) - o.getCount()); if (k > 0) { o.grow(k); c.shrink(k); g.changed(hs); } return; }
        int[] v = Sizes.of(c, rot); if (a < 0 || a >= g.cols * g.rows) return; Set<Integer> u = g.under(a, v[0], v[1]); if (u == null || u.size() > 1) return;
        if (u.isEmpty()) { int s = g.empty(c); if (s < 0) return; g.put(s, c.split(right ? 1 : Math.min(c.getCount(), g.max(s, c))), a, rot); return; }
        int s = u.iterator().next(); if (g.hid[s] || right || !g.allows(s, c) || c.getCount() > g.max(s, c)) return; ItemStack old = g.get(s); g.put(s, c.copy(), a, rot); setCarried(old);
    }
    private void quick(Player p, int gi, Grid g, int s) {
        ItemStack t = g.get(s), r = t.copy();
        if (gi == 2) { for (int i : new int[]{S_PACK, S_RIG}) if (!r.isEmpty() && Sizes.slot(r, Wear.SLOT[i])) moveItemStackTo(r, i, i + 1, false); if (!r.isEmpty()) r = bag.insert(r); } else if (box != null) r = box.grid.insert(r); else if (gi == 1) r = bag.insert(r);
        else { if (LivingEntity.getEquipmentSlotForItem(r) == EquipmentSlot.CHEST) moveItemStackTo(r, 0, 1, false); if (!r.isEmpty() && Sizes.vest(r)) moveItemStackTo(r, 1, 2, false); if (!r.isEmpty() && Sizes.grenade(r)) moveItemStackTo(r, 2, 4, false); if (!r.isEmpty() && Sizes.slot(r, "helmet")) moveItemStackTo(r, 4, 5, false); if (!r.isEmpty() && Sizes.slot(r, "mask")) moveItemStackTo(r, 5, 6, false); if (!r.isEmpty() && Sizes.slot(r, "rig")) moveItemStackTo(r, 6, 7, false); if (!r.isEmpty() && Sizes.slot(r, "pack")) moveItemStackTo(r, 7, 8, false); if (!r.isEmpty() && ArtBelt.isArtifact(r)) moveItemStackTo(r, S_BELT, S_QUICK, false); if (!r.isEmpty() && Sizes.isGun(r)) { if (Sizes.of(r)[0] <= 2) moveItemStackTo(r, S_WEAPON + 2, S_WEAPON + 3, false); else moveItemStackTo(r, S_WEAPON, S_WEAPON + 2, false); } else if (!r.isEmpty() && Sizes.area(r) <= 4 && Hands.quick(r)) moveItemStackTo(r, S_QUICK, S_GRID, false); }
        int k = t.getCount() - r.getCount(); if (k > 0) { if (g.get(s) == t) g.take(s, k); }
    }
    @Override public ItemStack quickMoveStack(Player p, int i) {                              // Shift по ячейкам снаряжения
        if (p.level().isClientSide || i < 0 || i >= S_GRID) return ItemStack.EMPTY; Slot q = slots.get(i); if (!q.hasItem() || !q.mayPickup(p)) return ItemStack.EMPTY; ItemStack r = Packs.filled(q.getItem()) ? q.getItem().copy() : bag.insert(q.getItem()); if (!r.isEmpty() && box != null && box.looking < 0) r = box.grid.insert(r); if (r.getCount() != q.getItem().getCount()) q.set(r); return ItemStack.EMPTY;
    }

    /** ячейка, которую рисует и нажимает сам экран */
    static class Hidden extends Slot { Hidden(Container c, int i) { super(c, i, -9999, -9999); } @Override public boolean isActive() { return false; } }
    static class ArmorSlot extends Slot {
        private final EquipmentSlot type; private final Player owner;
        ArmorSlot(Inventory c, int i, int x, int y, EquipmentSlot t, Player p) { super(c, i, x, y); type = t; owner = p; }
        @Override public int getMaxStackSize() { return 1; }
        @Override public boolean mayPlace(ItemStack s) { return s.canEquip(type, owner); }
        @Override public boolean mayPickup(Player p) { ItemStack s = getItem(); return (s.isEmpty() || p.isCreative() || !EnchantmentHelper.hasBindingCurse(s)) && super.mayPickup(p); }
        @Override public void set(ItemStack s) { ItemStack o = getItem(); super.set(s); owner.onEquipItem(type, o, s); }
    }
    static class BeltSlot extends Slot { BeltSlot(Container c, int i, int x, int y) { super(c, i, x, y); } @Override public int getMaxStackSize() { return 1; } @Override public boolean mayPlace(ItemStack s) { return ArtBelt.isArtifact(s); } }
    static class OneSlot extends Slot { OneSlot(Container c, int i, int x, int y) { super(c, i, x, y); } @Override public int getMaxStackSize() { return 1; } }
}
