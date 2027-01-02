package ru.stalker.stalinv;

import java.util.*;
import net.minecraft.world.Container;
import net.minecraft.world.item.ItemStack;

/** Раскладка предметов по клеткам. Сами предметы лежат в обычных ячейках (инвентарь, сундук), здесь — только где они нарисованы и повёрнуты ли. */
public final class Grid {
    public final int cols; public int rows; public final boolean grow;                      // grow — сундук: если добыча не влезла, сетка растёт вниз
    private final Container[] cont; private final int[] idx; public final int[] cell; public final boolean[] rot, hid; private final ItemStack[] seen; public boolean moved, worn; public byte[] zone; String zkey; public int main; private int ver = Sizes.version;   // main — сколько первых ячеек видят другие моды

    public Grid(int cols, int rows, boolean grow, Object... parts) {                       // parts: контейнер, с какой ячейки, сколько
        this.cols = cols; this.rows = rows; this.grow = grow; int n = 0; for (int i = 0; i < parts.length; i += 3) n += (Integer) parts[i + 2]; cont = new Container[n]; idx = new int[n]; cell = new int[n]; rot = new boolean[n]; hid = new boolean[n]; seen = new ItemStack[n]; Arrays.fill(cell, -1); int k = 0;
        for (int i = 0; i < parts.length; i += 3) for (int j = 0; j < (Integer) parts[i + 2]; j++) { cont[k] = (Container) parts[i]; idx[k++] = (Integer) parts[i + 1] + j; }
    }
    public int size() { return cell.length; }
    public ItemStack get(int s) { return cont[s].getItem(idx[s]); }
    public void set(int s, ItemStack v) { cont[s].setItem(idx[s], v); }
    void changed(int s) { cont[s].setChanged(); }
    boolean allows(int s, ItemStack v) { return !(worn && Packs.filled(v)) && cont[s].canPlaceItem(idx[s], v); }
    int max(int s, ItemStack v) { return Math.min(v.getMaxStackSize(), cont[s].getMaxStackSize()); }

    /** какой предмет занимает клетку; -1 — пусто */
    public int at(int c) { if (c < 0) return -1; int x = c % cols, y = c / cols; for (int s = 0; s < cell.length; s++) { if (cell[s] < 0) continue; ItemStack t = get(s); if (t.isEmpty()) continue; int[] v = Sizes.of(t, rot[s]); int a = cell[s] % cols, b = cell[s] / cols; if (x >= a && x < a + v[0] && y >= b && y < b + v[1]) return s; } return -1; }
    /** кто лежит под прямоугольником; null — не помещается в сетку */
    public Set<Integer> under(int c, int w, int h) { int x = c % cols, y = c / cols; if (c < 0 || x + w > cols || y + h > rows || !one(c, w, h)) return null; Set<Integer> o = new LinkedHashSet<>(); for (int s = 0; s < cell.length; s++) { if (cell[s] < 0) continue; ItemStack t = get(s); if (t.isEmpty()) continue; int[] v = Sizes.of(t, rot[s]); int a = cell[s] % cols, b = cell[s] / cols; if (a < x + w && a + v[0] > x && b < y + h && b + v[1] > y) o.add(s); } return o; }
    /** участки (карманы, подсумки, рюкзак): предмет лежит целиком в одном; 0 — клетки нет */
    void zones(byte[] z) { zone = z; ver = -1; }
    private boolean one(int c, int w, int h) { if (zone == null) return true; byte z = zone[c]; if (z == 0) return false; for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (zone[c + x + y * cols] != z) return false; return true; }
    private boolean[] busy(int skip) { boolean[] b = new boolean[cols * rows]; for (int s = 0; s < cell.length; s++) if (s != skip && cell[s] >= 0 && !get(s).isEmpty()) mark(b, cell[s], Sizes.of(get(s), rot[s])); return b; }
    private void mark(boolean[] b, int c, int[] v) { for (int y = 0; y < v[1]; y++) for (int x = 0; x < v[0]; x++) { int k = c + x + y * cols; if (k < b.length) b[k] = true; } }
    private boolean fits(boolean[] b, int c, int w, int h) { if (c % cols + w > cols || c / cols + h > rows || !one(c, w, h)) return false; for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (b[c + x + y * cols]) return false; return true; }
    /** место для предмета: {клетка, повёрнут}; null — нет */
    private int only = -1;
    private int[] find(boolean[] b, ItemStack t) {
        int[] v = Sizes.of(t); if (zone != null) { for (int k : only < 0 ? Packs.order(t) : new int[]{only}) for (int r = 0; r < (v[0] == v[1] ? 1 : 2); r++) for (int c = 0; c < b.length; c++) if (Packs.kind(zone[c]) == k && fits(b, c, v[r], v[1 - r])) return new int[]{c, r}; return null; }
        for (int r = 0; r < (v[0] == v[1] ? 1 : 2); r++) { int w = v[r], h = v[1 - r]; for (int c = 0; c < b.length; c++) if (fits(b, c, w, h)) return new int[]{c, r}; } return null; }
    int empty(ItemStack t) { for (int s = 0; s < cell.length; s++) if (get(s).isEmpty() && allows(s, t)) return s; return -1; }
    void put(int s, ItemStack t, int c, boolean r) { set(s, t); cell[s] = c; hid[s] = false; rot[s] = r && !square(t); seen[s] = t; moved = true; }
    static boolean square(ItemStack t) { int[] v = Sizes.of(t); return v[0] == v[1]; }
    public ItemStack take(int s, int n) { ItemStack t = get(s), o = t.split(n); if (t.isEmpty()) { set(s, ItemStack.EMPTY); cell[s] = -1; hid[s] = false; moved = true; } else changed(s); return o; }

    /** положить, сколько влезет: сперва в такие же стопки, потом на свободное место. Возвращает остаток */
    public ItemStack insert(ItemStack in) {
        ItemStack t = in.copy(); if (t.isStackable()) for (int s = 0; s < cell.length && !t.isEmpty(); s++) { ItemStack o = get(s); if (o.isEmpty() || hid[s] || !ItemStack.isSameItemSameTags(o, t)) continue; int k = Math.min(t.getCount(), max(s, o) - o.getCount()); if (k > 0) { o.grow(k); t.shrink(k); changed(s); } }
        while (!t.isEmpty()) { int s = empty(t); int[] p = s < 0 ? null : find(busy(-1), t); if (p == null) return t; put(s, t.split(max(s, t)), p[0], p[1] == 1); } return ItemStack.EMPTY;
    }
    public boolean turn(int s) {                                                              // повернуть на месте или рядом
        ItemStack t = get(s); if (t.isEmpty() || cell[s] < 0 || square(t)) return false; int[] v = Sizes.of(t, !rot[s]); boolean[] b = busy(s); int x = cell[s] % cols, y = cell[s] / cols, best = -1; double bd = 99;
        for (int c = 0; c < b.length; c++) if (fits(b, c, v[0], v[1])) { double d = Math.hypot(c % cols - x, c / cols - y); if (d < bd && d <= 3) { bd = d; best = c; } } if (best < 0) return false; cell[s] = best; rot[s] = !rot[s]; moved = true; return true;
    }
    public void sort() { int[] c0 = cell.clone(); boolean[] r0 = rot.clone(); int rw = rows; only = zone == null ? -1 : Packs.PACK; for (int s = 0; s < cell.length; s++) if (zone == null || cell[s] >= 0 && Packs.kind(zone[cell[s]]) == Packs.PACK) cell[s] = -1; boolean ok = pack(false).isEmpty(); only = -1; if (!ok) { System.arraycopy(c0, 0, cell, 0, c0.length); System.arraycopy(r0, 0, rot, 0, r0.length); rows = rw; } moved = true; }

    boolean dirty() { if (ver != Sizes.version) return true; for (int s = 0; s < cell.length; s++) { ItemStack t = get(s); if (t.isEmpty() ? cell[s] >= 0 : cell[s] < 0 || seen[s] != t) return true; } return false; }
    /** привести раскладку в порядок после чужих изменений; возвращает то, что не помещается (уже вынуто) */
    public List<ItemStack> settle() {
        if (!dirty()) return List.of(); ver = Sizes.version; boolean[] b = new boolean[cols * rows];
        for (int s = 0; s < cell.length; s++) { ItemStack t = get(s); if (t.isEmpty()) { if (cell[s] >= 0) moved = true; cell[s] = -1; hid[s] = false; seen[s] = null; continue; } if (cell[s] < 0) continue; int[] v = Sizes.of(t, rot[s]); if (cell[s] < b.length && fits(b, cell[s], v[0], v[1])) { mark(b, cell[s], v); seen[s] = t; } else { cell[s] = -1; moved = true; } }
        return pack(true);
    }
    private List<ItemStack> pack(boolean pull) {
        List<Integer> q = new ArrayList<>(); for (int s = 0; s < cell.length; s++) if (cell[s] < 0 && !get(s).isEmpty()) q.add(s); q.sort((a, c) -> Sizes.area(get(c)) - Sizes.area(get(a))); List<ItemStack> out = new ArrayList<>();
        for (int s : q) { ItemStack t = get(s); int[] p; while ((p = find(busy(-1), t)) == null && grow && rows < 60) rows++; if (p == null) { out.add(pull ? t.copy() : t); if (pull) { set(s, ItemStack.EMPTY); seen[s] = null; } } else { cell[s] = p[0]; rot[s] = p[1] == 1; seen[s] = t; } moved = true; } return out;
    }
    /** патроны и деньги держим в обычных ячейках инвентаря: их ищут TACZ, торговцы и задания */
    void promote() {
        for (int s = main; s < cell.length; s++) { ItemStack t = get(s); if (t.isEmpty()) continue; int v = -1; for (int k = 0; k < main; k++) if (get(k).isEmpty()) { v = k; break; } if (v < 0 && vital(t)) for (int k = 0; k < main; k++) if (!vital(get(k))) { v = k; break; } if (v < 0) continue;
            ItemStack o = get(v); int c = cell[v]; boolean r = rot[v]; set(v, t); set(s, o); cell[v] = cell[s]; rot[v] = rot[s]; seen[v] = t; cell[s] = o.isEmpty() ? -1 : c; rot[s] = r; seen[s] = o.isEmpty() ? null : o; moved = true; }
    }
    public static boolean vital(ItemStack t) { return Money.of(t) > 0 || t.hasTag() && t.getTag().contains("AmmoId"); }

    /** обыск: следующий ещё не осмотренный предмет — по порядку клеток */
    public int nextHidden() { int b = -1; for (int s = 0; s < cell.length; s++) if (hid[s] && cell[s] >= 0 && !get(s).isEmpty() && (b < 0 || cell[s] < cell[b])) b = s; return b; }
    public void hideAll() { for (int s = 0; s < cell.length; s++) hid[s] = !get(s).isEmpty(); }
    int code(int s) { return cell[s] + 1 | (rot[s] ? 1 << 14 : 0) | (hid[s] ? 1 << 15 : 0); }
    void code(int s, int v) { cell[s] = (v & 0x3FFF) - 1; rot[s] = (v & 1 << 14) != 0; hid[s] = (v & 1 << 15) != 0; }
    int[] save() { int[] o = new int[cell.length]; for (int s = 0; s < o.length; s++) o[s] = code(s); return o; }
    void load(int[] v) { for (int s = 0; s < Math.min(v.length, cell.length); s++) { code(s, v[s]); if (!grow && cell[s] >= cols * rows) cell[s] = -1; if (!get(s).isEmpty()) seen[s] = get(s); } }
}
