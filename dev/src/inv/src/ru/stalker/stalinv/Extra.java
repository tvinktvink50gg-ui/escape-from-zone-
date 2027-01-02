package ru.stalker.stalinv;

import java.util.ArrayList;
import java.util.List;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.world.Container;
import net.minecraft.world.ContainerListener;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameRules;

public final class Extra {
   /** 0 — броник (раньше пластина), 1 и 2 — гранаты, 3 — шлем, 4 — маска, 70 — разгрузка, 71 — рюкзак */
   public static final int VEST = 0;
   public static final int GRENADE = 1;
   public static final int HELMET = 3;
   public static final int MASK = 4;
   public static final int BAG = 5;
   public static final int BAG_N = 61;
   public static final int POUCH = 66;
   public static final int RIG = 70;
   public static final int PACK = 71;
   public static final int SIZE = 72;
   private static final String KEY = "stalinv_extra";
   private static final Map<UUID, SimpleContainer> CACHE = new HashMap<>();
   private static final Map<UUID, Boolean> dirty = new HashMap<>();

   private Extra() {
   }

   private static CompoundTag root(Player var0) {
      CompoundTag var1 = var0.getPersistentData();
      CompoundTag var2 = var1.getCompound("PlayerPersisted");
      var1.put("PlayerPersisted", var2);
      return var2;
   }

   public static SimpleContainer get(Player var0) {
      SimpleContainer var1 = CACHE.get(var0.getUUID());
      if (var1 != null) {
         return var1;
      } else {
         SimpleContainer var2 = new SimpleContainer(SIZE);
         ListTag var3 = root(var0).getList("stalinv_extra", 10);
         ArrayList<ItemStack> var4 = new ArrayList<>();

         for (int var5 = 0; var5 < var3.size(); var5++) {
            CompoundTag var6 = var3.getCompound(var5);
            int var7 = var6.getInt("Slot");
            ItemStack var8 = ItemStack.of(var6);
            if (!var8.isEmpty()) {
               if (var7 >= 0 && var7 < SIZE) {
                  var2.setItem(var7, var8);
               } else {
                  var4.add(var8);
               }
            }
         }

         for (ItemStack var12 : var4) {
            for (int var14 = 5; var14 < 66 && !var12.isEmpty(); var14++) {
               if (var2.getItem(var14).isEmpty()) {
                  var2.setItem(var14, var12);
                  var12 = ItemStack.EMPTY;
               }
            }

            if (!var12.isEmpty()) {
               var0.drop(var12, false);
            }
         }

         if (root(var0).getInt("stalinv_extra_ver") < 2) {
            for (int var10 = 1; var10 < 5; var10++) {
               ItemStack var13 = var2.getItem(var10);
               if (!var13.isEmpty()) {
                  var2.setItem(var10, ItemStack.EMPTY);

                  for (int var15 = 5; var15 < 66; var15++) {
                     if (var2.getItem(var15).isEmpty()) {
                        var2.setItem(var15, var13);
                        var13 = ItemStack.EMPTY;
                        break;
                     }
                  }

                  if (!var13.isEmpty()) {
                     var0.drop(var13, false);
                  }
               }
            }

            }
         if (root(var0).getInt("stalinv_extra_ver") < 3) { root(var0).putInt("stalinv_extra_ver", 3); root(var0).putBoolean("stalinv_first", true); }

         final UUID var11 = var0.getUUID();
         var2.addListener(new ContainerListener() {
            public void containerChanged(Container var1) {
               Extra.dirty.put(var11, Boolean.TRUE);
            }
         });
         CACHE.put(var11, var2);
         return var2;
      }
   }

   public static void save(Player var0) {
      SimpleContainer var1 = CACHE.get(var0.getUUID());
      if (var1 != null) {
         ListTag var2 = new ListTag();

         for (int var3 = 0; var3 < var1.getContainerSize(); var3++) {
            ItemStack var4 = var1.getItem(var3);
            if (!var4.isEmpty()) {
               CompoundTag var5 = new CompoundTag();
               var5.putInt("Slot", var3);
               var4.save(var5);
               var2.add(var5);
            }
         }

         root(var0).put("stalinv_extra", var2);
         dirty.remove(var0.getUUID());
      }
   }

   public static void saveIfDirty(Player var0) {
      if (dirty.containsKey(var0.getUUID())) {
         save(var0);
      }
   }

   public static void unload(Player var0) {
      save(var0);
      CACHE.remove(var0.getUUID());
      dirty.remove(var0.getUUID());
      GRIDS.remove(var0.getUUID());
   }

   public static void clearAll() {
      CACHE.clear();
      GRIDS.clear();
      dirty.clear();
   }

   // ------------------------------------------------------------------ раскладка
   public record Grids(Player owner, Grid bag, Grid pouch) { }
   private static final Map<UUID, Grids> GRIDS = new HashMap<>();

   public static Grids grids(Player p) {
      Grids g = GRIDS.get(p.getUUID()); if (g != null && g.owner == p) return g; SimpleContainer c = get(p);
      Grid bag = new Grid(Packs.COLS, Packs.ROWS, false, p.getInventory(), 9, 27, c, BAG, BAG_N), pouch = new Grid(2, 2, false, c, POUCH, 4); bag.main = 27; bag.worn = pouch.worn = true; Packs.layout(p, c, bag); bag.load(root(p).getIntArray("stalinv_grid")); pouch.load(root(p).getIntArray("stalinv_pouch"));
      g = new Grids(p, bag, pouch); GRIDS.put(p.getUUID(), g); return g;
   }
   /** разложить всё по местам; лишнее — под ноги */
   public static void settle(Player p) {
      Grids g = grids(p); SimpleContainer ex = get(p); boolean first = root(p).getBoolean("stalinv_first"); if (first) first(p, g, ex); Packs.layout(p, ex, g.bag); List<ItemStack> out = new ArrayList<>(Packs.unstow(p, ex, g.bag)); out.addAll(g.pouch.settle()); out.addAll(g.bag.settle());
      Hands.tidy(p, g.bag); for (int k = 0; k < 10; k++) { int i = k == 9 ? 40 : k; ItemStack t = p.getInventory().getItem(i); boolean bulk = Sizes.bulky(t); if (bulk || k > 3 && k < 9 && i != p.getInventory().selected && Sizes.area(t) > 4) { ItemStack r = g.bag.insert(t); if (r.getCount() != t.getCount()) p.getInventory().setItem(i, r); if (bulk && !r.isEmpty()) { p.getInventory().setItem(i, ItemStack.EMPTY); p.drop(r, false); full(p); } } }   // крупное не висит в быстрых слотах
      for (String k : new String[]{"mask", "helmet", "vest", "rig", "pack"}) { int i = Wear.extra(k); ItemStack t = ex.getItem(i); if (!t.isEmpty() && Wear.why(p, ex, k, t) != null) { if (k.equals("rig")) Packs.stow(p, ex, Packs.RIG); ex.setItem(i, ItemStack.EMPTY); out.add(t); } }   // надели костюм со своим шлемом или бронёй в обход окна — лишнее в рюкзак
      g.bag.promote(); for (ItemStack t : out) { ItemStack r = g.bag.insert(t); if (!r.isEmpty() && first) r = Box.stash(p).grid.insert(r); if (!r.isEmpty()) { p.drop(r, false); full(p); } }
      if (g.bag.moved || g.pouch.moved) { g.bag.moved = g.pouch.moved = false; root(p).putIntArray("stalinv_grid", g.bag.save()); root(p).putIntArray("stalinv_pouch", g.pouch.save()); dirty.put(p.getUUID(), true); }
   }
   /** первый вход с раздельным инвентарём: выдать рюкзак по числу вещей; что не влезло — на личный склад */
   private static void first(Player p, Grids g, SimpleContainer ex) {
      root(p).remove("stalinv_first"); if (!ex.getItem(PACK).isEmpty()) return; int n = 0; for (int s = 0; s < g.bag.size(); s++) if (!g.bag.get(s).isEmpty()) n += Sizes.area(g.bag.get(s)); ItemStack b = Packs.starter(n > 16 ? 1 : 0); if (b != null) ex.setItem(PACK, b);
   }
   private static final Map<UUID, Integer> TOLD = new HashMap<>();
   static void full(Player p) { Integer t = TOLD.get(p.getUUID()); if (t != null && p.tickCount - t < 40 && p.tickCount >= t) return; TOLD.put(p.getUUID(), p.tickCount); p.displayClientMessage(net.minecraft.network.chat.Component.literal("Нет места"), true); }

   /** подобрать предмет: оружие — в пустой оружейный слот, остальное — в рюкзак. Возвращает остаток */
   public static ItemStack give(Player p, ItemStack t) {
      if (Sizes.isGun(t)) { int[] v = Sizes.of(t); boolean pistol = v[0] <= 2; for (int i = pistol ? 2 : 0; i < (pistol ? 3 : 2); i++) if (p.getInventory().getItem(i).isEmpty()) { p.getInventory().setItem(i, t.copy()); return ItemStack.EMPTY; } }
      String wk = Wear.key(t); if (wk.equals("pack") || wk.equals("rig") && Packs.filled(t)) { int i = Wear.extra(wk); SimpleContainer x = get(p); if (x.getItem(i).isEmpty() && Wear.why(p, x, wk, t) == null) { x.setItem(i, t.copyWithCount(1)); settle(p); return ItemStack.EMPTY; } }      // рюкзак сразу на спину
      ItemStack r = t.copy(); if (r.isStackable() && !Sizes.bulky(r)) for (int i = 0; i < 9 && !r.isEmpty(); i++) { ItemStack o = p.getInventory().getItem(i); if (!o.isEmpty() && ItemStack.isSameItemSameTags(o, r)) { int k = Math.min(r.getCount(), o.getMaxStackSize() - o.getCount()); o.grow(k); r.shrink(k); } }
      if (!r.isEmpty()) { settle(p); r = grids(p).bag.insert(r); settle(p); } p.getInventory().setChanged(); return r;
   }

   /** смерть: всё, кроме сумки, падает вместе с остальными вещами (их забирает тело) */
   public static void onDrops(net.minecraftforge.event.entity.living.LivingDropsEvent e) {
      if (!(e.getEntity() instanceof Player p) || p.level().isClientSide) return; SimpleContainer c = get(p);
      if (!p.level().getGameRules().getBoolean(GameRules.RULE_KEEPINVENTORY)) for (int i = 0; i < SIZE; i++) { if (i >= POUCH && i < RIG) continue; ItemStack t = c.removeItemNoUpdate(i); if (!t.isEmpty()) { var d = new net.minecraft.world.entity.item.ItemEntity(p.level(), p.getX(), p.getEyeY() - .3, p.getZ(), t); d.setDefaultPickUpDelay(); e.getDrops().add(d); } }
      save(p);
   }
   /** «пропал без вести» в рейде: теряет всё, кроме сумки */
   public static void loseAll(Player p) { p.getInventory().clearContent(); SimpleContainer c = get(p); for (int i = 0; i < SIZE; i++) if (i < POUCH || i >= RIG) c.setItem(i, ItemStack.EMPTY); ArtBelt.clear(p); settle(p); save(p); }
}
