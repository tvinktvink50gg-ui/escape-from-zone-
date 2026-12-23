package ru.stalker.stalinv;

import java.util.ArrayList;
import java.util.List;
import java.util.Map.Entry;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation;
import net.minecraftforge.registries.ForgeRegistries;

public final class EffectInfo {
   private EffectInfo() {
   }

   private static String sec(int var0) {
      double var1 = (double)Math.max(1, var0) / 20.0;
      return Weights.fmt(var1).replace(",0", "") + " с";
   }

   public static List<String> describe(MobEffectInstance var0) {
      ArrayList var1 = new ArrayList();
      MobEffect var2 = var0.getEffect();
      int var3 = var0.getAmplifier();
      int var4 = var3 + 1;
      ResourceLocation var5 = ForgeRegistries.MOB_EFFECTS.getKey(var2);
      String var6 = var5 == null ? "" : var5.toString();
      switch (var6) {
         case "minecraft:regeneration":
            var1.add("Лечит 0,5 сердца каждые " + sec(50 >> var3));
            break;
         case "minecraft:poison":
            var1.add("Отнимает 0,5 сердца каждые " + sec(25 >> var3));
            var1.add("Не может убить: оставляет 0,5 сердца");
            break;
         case "minecraft:wither":
            var1.add("Отнимает 0,5 сердца каждые " + sec(40 >> var3));
            var1.add("Может убить");
            break;
         case "minecraft:instant_health":
            var1.add("Мгновенно лечит " + (2 << var3) + " сердца");
            break;
         case "minecraft:instant_damage":
            var1.add("Мгновенно наносит " + (3 << var3) + " сердца урона");
            break;
         case "minecraft:resistance":
            var1.add("Входящий урон -" + Math.min(100, 20 * var4) + "%");
            break;
         case "minecraft:fire_resistance":
            var1.add("Полная защита от огня и лавы");
            break;
         case "minecraft:water_breathing":
            var1.add("Можно дышать под водой");
            break;
         case "minecraft:night_vision":
            var1.add("Видно в темноте как днём");
            break;
         case "minecraft:invisibility":
            var1.add("Невидимость: мобы замечают с меньшей дистанции");
            break;
         case "minecraft:blindness":
            var1.add("Обзор сужен до нескольких блоков");
            var1.add("Нельзя бежать и наносить крит. удары");
            break;
         case "minecraft:darkness":
            var1.add("Экран периодически темнеет");
            break;
         case "minecraft:nausea":
            var1.add("Изображение качается и искажается");
            break;
         case "minecraft:hunger":
            var1.add("Голод расходуется быстрее (+" + Weights.fmt(0.1 * (double)var4) + " истощения/с)");
            break;
         case "minecraft:saturation":
            var1.add("Восполняет " + var4 + " ед. сытости каждый тик");
            break;
         case "minecraft:jump_boost":
            var1.add("Прыжок выше на " + Weights.fmt(0.1 * (double)var4) + " блока (прибл.)");
            var1.add("Урон от падения меньше на " + var4 + " ед.");
            break;
         case "minecraft:slow_falling":
            var1.add("Медленное падение, нет урона от падения");
            break;
         case "minecraft:levitation":
            var1.add("Поднимает вверх на " + Weights.fmt(0.9 * (double)var4) + " блока/с");
            break;
         case "minecraft:glowing":
            var1.add("Подсвечен сквозь стены для всех");
            break;
         case "minecraft:absorption":
            var1.add("Даёт " + 2 * var4 + " поглощающих сердца");
            break;
         case "minecraft:conduit_power":
            var1.add("Дыхание, ночное зрение и ускорение под водой");
            break;
         case "minecraft:dolphins_grace":
            var1.add("Плавание намного быстрее");
            break;
         case "minecraft:bad_omen":
            var1.add("Вход в деревню вызовет рейд уровня " + var4);
            break;
         case "minecraft:hero_of_the_village":
            var1.add("Скидки у жителей деревни");
      }

      for (Entry var14 : var2.getAttributeModifiers().entrySet()) {
         AttributeModifier var9 = (AttributeModifier)var14.getValue();
         double var10 = var2.getAttributeModifierValue(var3, var9);
         String var12 = Component.translatable(((Attribute)var14.getKey()).getDescriptionId()).getString();
         String var13;
         if (var9.getOperation() == Operation.ADDITION) {
            var13 = (var10 >= 0.0 ? "+" : "") + Weights.fmt(var10);
         } else {
            var13 = (var10 >= 0.0 ? "+" : "") + Math.round(var10 * 100.0) + "%";
         }

         var1.add(var12 + ": " + var13);
      }

      if (var1.isEmpty()) {
         var1.add(
            (var2.isBeneficial() ? "Полезный эффект" : (var2.getCategory() == MobEffectCategory.HARMFUL ? "Вредный эффект" : "Нейтральный эффект"))
               + (var5 != null && !var5.getNamespace().equals("minecraft") ? " (мод " + var5.getNamespace() + ")" : "")
         );
      }

      return var1;
   }
}
