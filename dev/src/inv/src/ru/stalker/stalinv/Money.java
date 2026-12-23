package ru.stalker.stalinv;

import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.registries.ForgeRegistries;

public final class Money {
   public static final Map<String, Long> VALUES = new LinkedHashMap<>();
   public static String symbol = "₽";

   private Money() {
   }

   public static void defaults() {
      VALUES.clear();
      VALUES.put("stalkercubedr:moneyrouble", 1L);
      long[] var0 = new long[]{10L, 50L, 100L, 500L, 1000L, 5000L, 10000L, 50000L, 100000L};

      for (long var4 : var0) {
         VALUES.put("stalkercubedr:money_" + var4, var4);
      }
   }

   public static long of(ItemStack var0) {
      if (var0.isEmpty()) {
         return 0L;
      } else {
         ResourceLocation var1 = ForgeRegistries.ITEMS.getKey(var0.getItem());
         if (var1 == null) {
            return 0L;
         } else {
            Long var2 = VALUES.get(var1.toString());
            return var2 == null ? 0L : var2 * (long)var0.getCount();
         }
      }
   }

   public static String fmt(long var0) {
      String var2 = Long.toString(var0);
      StringBuilder var3 = new StringBuilder();

      for (int var4 = 0; var4 < var2.length(); var4++) {
         if (var4 > 0 && (var2.length() - var4) % 3 == 0) {
            var3.append(' ');
         }

         var3.append(var2.charAt(var4));
      }

      return var3.toString();
   }

   static {
      defaults();
   }
}
