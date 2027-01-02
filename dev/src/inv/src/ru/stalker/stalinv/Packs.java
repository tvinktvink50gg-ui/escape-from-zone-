package ru.stalker.stalinv;

import java.util.*;
import java.util.function.Function;
import net.minecraft.nbt.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.Container;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * Карманы, разгрузка и рюкзак — участки одной сетки 8×10: ряд 0 — карманы, 1–2 — подсумки, 3–9 — рюкзак. Участок есть, пока вещь надета; сняли — содержимое лежит внутри неё (NBT «StalIn»).
 * Вместимость пишется строкой: «7x6» — один отсек, «4*1x2 2x2» — четыре подсумка 1×2 и один 2×2.
 */
public final class Packs {
    private Packs() {}
    public static final int COLS = 8, ROWS = 10, POCKET = 0, RIG = 1, PACK = 2; static final int[] ROW = {0, 1, 3}, MAXH = {1, 2, 7}; private static final String IN = "StalIn";
    public record Part(int kind, int x, int y, int w, int h) { boolean has(int c) { int a = c % COLS, b = c / COLS; return a >= x && b >= y && a < x + w && b < y + h; } }
    /** подсумки, пришитые к костюму (ставит stalarmor) */
    public static Function<ItemStack, String> SUIT = s -> "";
    static final Map<String, String> STORE = new HashMap<>();                                  // правки из config/stalinv-sizes.json, раздел store

    public static String store(ItemStack s) { if (s.isEmpty()) return ""; String o = STORE.get(String.valueOf(ForgeRegistries.ITEMS.getKey(s.getItem()))); return o != null ? o : s.getItem() instanceof Sized z ? z.store() : ""; }
    static ItemStack suit(Player p) { return p.getItemBySlot(EquipmentSlot.CHEST); }
    /** на чём держится участок */
    static ItemStack owner(Player p, Container x, int kind) { if (kind == PACK) return x.getItem(Extra.PACK); if (kind != RIG) return ItemStack.EMPTY; ItemStack r = x.getItem(Extra.RIG); return !r.isEmpty() ? r : suit(p); }
    private static String spec(Player p, Container x, int kind) {
        if (kind == POCKET) return "4x1"; if (kind == PACK) { ItemStack b = x.getItem(Extra.PACK); return !b.isEmpty() ? store(b) : starter(1) == null ? "8x7" : ""; }          // рюкзаков в сборке нет — место есть всегда
        ItemStack r = x.getItem(Extra.RIG); return !r.isEmpty() ? store(r) : SUIT.apply(suit(p));
    }
    static String key(Player p, Container x) { return spec(p, x, RIG) + "|" + spec(p, x, PACK); }
    public static List<Part> parts(Player p, Container x) { List<Part> l = new ArrayList<>(); for (int k = 0; k < 3; k++) parse(l, k, spec(p, x, k)); return l; }
    private static void parse(List<Part> l, int kind, String s) {
        int cx = 0; for (String q : s.trim().split("\\s+")) { if (q.isEmpty()) continue; int n = 1, i = q.indexOf('*'); if (i > 0) { n = Integer.parseInt(q.substring(0, i)); q = q.substring(i + 1); } String[] v = q.split("x"); int w = Math.min(COLS, Integer.parseInt(v[0])), h = Math.min(MAXH[kind], Integer.parseInt(v[1]));
            while (n-- > 0 && cx + w <= COLS) { l.add(new Part(kind, cx, ROW[kind], w, h)); cx += w; } }
    }
    static byte[] zones(List<Part> l) { byte[] z = new byte[COLS * ROWS]; int i = 0; for (Part p : l) { i++; for (int y = 0; y < p.h; y++) for (int x = 0; x < p.w; x++) z[p.x + x + (p.y + y) * COLS] = (byte) (p.kind * 32 + i); } return z; }
    static int kind(byte z) { return z == 0 ? -1 : (z - 1) / 32; }
    /** куда класть сперва: патроны и гранаты — под руку, остальное — в рюкзак */
    static int[] order(ItemStack t) { return Grid.vital(t) && Money.of(t) <= 0 || Sizes.grenade(t) ? new int[]{RIG, POCKET, PACK} : new int[]{PACK, RIG, POCKET}; }
    /** подстроить участки под то, что надето */
    static void layout(Player p, Container x, Grid g) { String k = key(p, x); if (!k.equals(g.zkey)) { g.zkey = k; g.zones(zones(parts(p, x))); } }

    // ------------------------------------------------------------------ содержимое внутри снятой вещи
    public static boolean filled(ItemStack s) { return s.hasTag() && s.getTag().contains(IN); }
    public static List<ItemStack> inside(ItemStack s) { List<ItemStack> l = new ArrayList<>(); if (filled(s)) for (Tag t : s.getTag().getList(IN, 10)) { ItemStack i = ItemStack.of(((CompoundTag) t).getCompound("i")); if (!i.isEmpty()) l.add(i); } return l; }
    static double weight(ItemStack s) { double w = 0; if (filled(s)) for (ItemStack t : inside(s)) w += Weights.of(t) * t.getCount(); return w; }
    /** собрать содержимое участка внутрь вещи: её сейчас снимут */
    static void stow(Player p, Container x, int kind) {
        ItemStack o = owner(p, x, kind); if (o.isEmpty() || filled(o)) return; Grid g = Extra.grids(p).bag(); layout(p, x, g); ListTag l = new ListTag();
        for (int s = 0; s < g.size(); s++) { if (g.cell[s] < 0 || g.get(s).isEmpty() || kind(g.zone[g.cell[s]]) != kind) continue; CompoundTag t = new CompoundTag(); t.putInt("c", g.cell[s] - ROW[kind] * COLS); t.putBoolean("r", g.rot[s]); t.put("i", g.get(s).save(new CompoundTag())); l.add(t); g.take(s, g.get(s).getCount()); }
        if (!l.isEmpty()) o.getOrCreateTag().put(IN, l);
    }
    /** надели — выложить обратно на свои клетки; возвращает то, что не влезло */
    static List<ItemStack> unstow(Player p, Container x, Grid g) {
        List<ItemStack> out = List.of();
        for (int kind = RIG; kind <= PACK; kind++) { ItemStack o = owner(p, x, kind); if (!filled(o)) continue; ListTag l = o.getTag().getList(IN, 10); o.removeTagKey(IN); if (out.isEmpty()) out = new ArrayList<>(); List<ItemStack> late = new ArrayList<>();
            for (Tag q : l) { CompoundTag t = (CompoundTag) q; ItemStack i = ItemStack.of(t.getCompound("i")); if (i.isEmpty()) continue; int c = t.getInt("c") + ROW[kind] * COLS; boolean r = t.getBoolean("r"); int[] v = Sizes.of(i, r); int s = g.empty(i); Set<Integer> u = s < 0 ? null : g.under(c, v[0], v[1]); if (u != null && u.isEmpty()) g.put(s, i, c, r); else late.add(i); }
            for (ItemStack i : late) { ItemStack r = g.insert(i); if (!r.isEmpty()) out.add(r); } }
        return out;
    }
    /** рюкзак, с которым начинают; null — мода с рюкзаками нет */
    static ItemStack starter(int big) { var i = ForgeRegistries.ITEMS.getValue(new ResourceLocation("stalarmor", big > 0 ? "bag_trek" : "bag_sidor")); return i == null || i == net.minecraft.world.item.Items.AIR ? null : new ItemStack(i); }
}
