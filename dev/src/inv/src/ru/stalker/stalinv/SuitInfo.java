package ru.stalker.stalinv;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.world.item.ItemStack;

public final class SuitInfo {
   private static boolean resolved;
   private static Class<?> suitItem;
   private static Field suitField;
   private static Method allMethod;
   private static Method labelM;
   private static Method unitM;
   private static Object[] rows;

   private SuitInfo() {
   }

   private static void resolve() {
      if (!resolved) {
         resolved = true;

         try {
            suitItem = Class.forName("ru.tvink.stalarts.armor.SuitItem");
            suitField = suitItem.getField("suit");
            Class var0 = Class.forName("ru.tvink.stalarts.armor.Suit");
            Class var1 = Class.forName("ru.tvink.stalarts.armor.SuitStats");
            allMethod = var1.getMethod("all", var0);
            rows = (Object[])var1.getField("ROWS").get(null);
            Class var2 = Class.forName("ru.tvink.stalarts.armor.SuitStats$Row");
            labelM = var2.getMethod("label");
            unitM = var2.getMethod("unit");
         } catch (Throwable var3) {
            suitItem = null;
         }
      }
   }

   public static boolean isSuit(ItemStack var0) {
      resolve();
      return suitItem != null && !var0.isEmpty() && suitItem.isInstance(var0.getItem());
   }

   public static List<SuitInfo.Line> lines(ItemStack var0) {
      ArrayList var1 = new ArrayList();
      if (!isSuit(var0)) {
         return var1;
      } else {
         try {
            Object var2 = suitField.get(var0.getItem());
            float[] var3 = (float[])allMethod.invoke(null, var2);
            if (var3 == null) {
               return var1;
            }

            for (int var4 = 0; var4 < Math.min(var3.length, rows.length); var4++) {
               float var5 = var3[var4];
               if (!((double)Math.abs(var5) < 1.0E-4)) {
                  String var6 = (String)labelM.invoke(rows[var4]);
                  String var7 = (String)unitM.invoke(rows[var4]);
                  String var8 = (double)Math.abs(var5 - (float)Math.round(var5)) < 0.001 ? String.valueOf(Math.round(var5)) : Weights.fmt((double)var5);
                  boolean var9 = var6.toLowerCase().contains("скорост") && var5 < 0.0F;
                  String var10 = var7.equals("%") && var5 > 0.0F && !var6.toLowerCase().contains("защит") && !var6.toLowerCase().contains("сопротив")
                     ? "+"
                     : "";
                  var1.add(new SuitInfo.Line(var6, var10 + var8 + (var7.isEmpty() ? "" : (var7.equals("%") ? "%" : " " + var7)), !var9));
               }
            }
         } catch (Throwable var11) {
         }

         return var1;
      }
   }

   public static record Line(String label, String value, boolean positive) {
   }
}
