package ru.stalker.stalinv;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Map.Entry;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.ElytraItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.PotionItem;
import net.minecraft.world.item.ShieldItem;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.TieredItem;
import net.minecraftforge.fml.loading.FMLPaths;
import net.minecraftforge.registries.ForgeRegistries;

public final class Weights {
   public static double maxWeight = 60.0;
   public static boolean slowdown = true;
   private static final Map<String, Double> OVERRIDES = new HashMap<>();
   private static final Map<String, Double> NAMESPACES = new HashMap<>();
   public static final Map<String, String> FACTIONS = new LinkedHashMap<>();

   public static String factionName(String var0) {
      if (var0 != null && !var0.isBlank()) {
         String var1 = FACTIONS.get(var0.trim().toLowerCase(Locale.ROOT));
         if (var1 != null) {
            return var1;
         } else {
            String var2 = var0.trim().replace('_', ' ');
            return Character.toUpperCase(var2.charAt(0)) + var2.substring(1);
         }
      } else {
         return "Без группировки";
      }
   }

   public static double totalAll(Player var0) {
      double var1 = total(var0.getInventory());
      SimpleContainer var3 = Extra.get(var0);

      for (int var4 = 0; var4 < var3.getContainerSize(); var4++) {
         ItemStack var5 = var3.getItem(var4);
         if (!var5.isEmpty()) {
            var1 += of(var5) * (double)var5.getCount();
         }
      }

      for (ItemStack var7 : ArtBelt.load(var0)) {
         if (!var7.isEmpty()) {
            var1 += of(var7) * (double)var7.getCount();
         }
      }

      return var1;
   }

   private Weights() {
   }

   public static void load() {
      Path var0 = FMLPaths.CONFIGDIR.get().resolve("stalinv.json");
      Gson var1 = new GsonBuilder().setPrettyPrinting().create();

      try {
         if (!Files.exists(var0)) {
            JsonObject var2 = new JsonObject();
            var2.addProperty(
               "_info",
               "Вес в кг за 1 предмет. maxWeight - переносимый вес, slowdown - замедление при перегрузе. items: точные id, namespaces: вес по умолчанию для всех предметов мода"
            );
            var2.addProperty("maxWeight", 60.0);
            var2.addProperty("slowdown", true);
            JsonObject var3 = new JsonObject();
            var3.addProperty("minecraft:totem_of_undying", 0.5);
            var3.addProperty("minecraft:arrow", 0.05);
            var3.addProperty("tacz:ammo", 0.02);
            var3.addProperty("tacz:ammo_box", 1.5);
            var3.addProperty("tacz:attachment", 0.3);
            var2.add("items", var3);
            JsonObject var4 = new JsonObject();
            var4.addProperty("stalarts", 0.5);
            var2.add("namespaces", var4);
            JsonObject var5 = new JsonObject();

            for (Entry var7 : Money.VALUES.entrySet()) {
               var5.addProperty((String)var7.getKey(), (Number)var7.getValue());
            }

            var2.add("currency", var5);
            var2.addProperty("currencySymbol", "₽");
            JsonObject var19 = new JsonObject();

            for (Entry var8 : FACTIONS.entrySet()) {
               var19.addProperty((String)var8.getKey(), (String)var8.getValue());
            }

            var2.add("factions", var19);
            Files.writeString(var0, var1.toJson(var2), StandardCharsets.UTF_8);
         }

         JsonObject var10 = (JsonObject)var1.fromJson(Files.readString(var0, StandardCharsets.UTF_8), JsonObject.class);
         if (var10.has("maxWeight")) {
            maxWeight = Math.max(1.0, var10.get("maxWeight").getAsDouble());
         }

         if (var10.has("slowdown")) {
            slowdown = var10.get("slowdown").getAsBoolean();
         }

         OVERRIDES.clear();
         NAMESPACES.clear();
         if (var10.has("items")) {
            for (Entry var15 : var10.getAsJsonObject("items").entrySet()) {
               OVERRIDES.put((String)var15.getKey(), ((JsonElement)var15.getValue()).getAsDouble());
            }
         }

         if (var10.has("currency")) {
            Money.VALUES.clear();

            for (Entry var16 : var10.getAsJsonObject("currency").entrySet()) {
               Money.VALUES.put((String)var16.getKey(), ((JsonElement)var16.getValue()).getAsLong());
            }
         }

         if (var10.has("currencySymbol")) {
            Money.symbol = var10.get("currencySymbol").getAsString();
         }

         if (var10.has("factions")) {
            for (Entry var17 : var10.getAsJsonObject("factions").entrySet()) {
               FACTIONS.put(((String)var17.getKey()).toLowerCase(Locale.ROOT), ((JsonElement)var17.getValue()).getAsString());
            }
         }

         if (var10.has("namespaces")) {
            for (Entry var18 : var10.getAsJsonObject("namespaces").entrySet()) {
               NAMESPACES.put((String)var18.getKey(), ((JsonElement)var18.getValue()).getAsDouble());
            }
         }
      } catch (Exception var9) {
         System.err.println("[stalinv] config error: " + var9);
      }
   }

   /** вес вещи вместе с тем, что лежит внутри (снятый рюкзак) */
   public static double of(ItemStack s) { return own(s) + Packs.weight(s); }

   private static double own(ItemStack var0) {
      if (var0.isEmpty()) {
         return 0.0;
      } else {
         Item var1 = var0.getItem();
         ResourceLocation var2 = ForgeRegistries.ITEMS.getKey(var1);
         if (var2 != null) {
            Double kg = Carry.kg(var0);                                          // правила сервера — главные
            if (kg != null) return kg;
            if (Sizes.isGun(var0)) {
               return 0.35 + 0.35 * Sizes.area(var0);
            }

            Double var3 = OVERRIDES.get(var2.toString());
            if (var3 != null) {
               return var3;
            }

            if (var1 instanceof Sized z) {
               return z.kg();
            }

            if (var2.getNamespace().equals("tacz") && var2.getPath().contains("gun")) {
               return 0.35 + 0.35 * Sizes.area(var0);
            }
         }

         if (var1 instanceof ArmorItem var5) {
            return 1.0 + (double)var5.getDefense() * 1.2 + (double)var5.getToughness() * 0.8;
         } else if (var1 instanceof ElytraItem) {
            return 2.0;
         } else if (var1 instanceof ShieldItem) {
            return 3.0;
         } else if (var1 instanceof SwordItem) {
            return 1.5;
         } else if (var1 instanceof TieredItem) {
            return 1.8;
         } else if (!(var1 instanceof BowItem) && !(var1 instanceof CrossbowItem)) {
            if (var2 != null) {
               Double var4 = NAMESPACES.get(var2.getNamespace());
               if (var4 != null) {
                  return var4;
               }
            }

            if (var1 instanceof PotionItem) {
               return 0.4;
            } else if (var0.isEdible()) {
               return 0.25;
            } else {
               return var1 instanceof BlockItem ? 0.25 : 0.1;
            }
         } else {
            return 1.2;
         }
      }
   }

   public static double total(Inventory var0) {
      double var1 = 0.0;

      for (int var3 = 0; var3 < var0.getContainerSize(); var3++) {
         ItemStack var4 = var0.getItem(var3);
         if (!var4.isEmpty()) {
            var1 += of(var4) * (double)var4.getCount();
         }
      }

      return var1;
   }


   /** вес одного предмета: лёгкое — с сотыми */
   public static String kg(double v) { return v > 0 && v < 0.1 ? String.format(Locale.ROOT, "%.2f", v).replace('.', ',') : fmt(v); }

   public static String fmt(double var0) {
      return String.format(Locale.ROOT, "%.1f", var0).replace('.', ',');
   }

   static {
      String[][] var0 = new String[][]{
         {"loner", "Одиночки"},
         {"stalker", "Одиночки"},
         {"stalkers", "Одиночки"},
         {"duty", "Долг"},
         {"dolg", "Долг"},
         {"freedom", "Свобода"},
         {"svoboda", "Свобода"},
         {"bandit", "Бандиты"},
         {"bandits", "Бандиты"},
         {"military", "Военные"},
         {"army", "Военные"},
         {"monolith", "Монолит"},
         {"scientist", "Учёные"},
         {"scientists", "Учёные"},
         {"ecologist", "Учёные"},
         {"mercenary", "Наёмники"},
         {"mercenaries", "Наёмники"},
         {"clear_sky", "Чистое небо"},
         {"clearsky", "Чистое небо"},
         {"renegade", "Ренегаты"},
         {"zombie", "Зомбированные"}
      };

      for (String[] var4 : var0) {
         FACTIONS.put(var4[0], var4[1]);
      }
   }
}
