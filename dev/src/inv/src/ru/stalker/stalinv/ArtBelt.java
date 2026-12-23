package ru.stalker.stalinv;

import java.lang.reflect.Method;
import net.minecraft.core.NonNullList;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.Container;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.ContainerListener;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

public final class ArtBelt {
   public static final int SIZE = 5;
   private static Class<?> artifactClass;
   private static Method saveMethod;
   private static boolean resolved;

   private ArtBelt() {
   }

   private static void resolve() {
      if (!resolved) {
         resolved = true;

         try {
            artifactClass = Class.forName("ru.tvink.stalarts.ArtifactItem");
            saveMethod = Class.forName("ru.tvink.stalarts.Belt").getMethod("save", Player.class, NonNullList.class);
         } catch (Throwable var1) {
            artifactClass = null;
            saveMethod = null;
         }
      }
   }

   public static boolean present() {
      resolve();
      return artifactClass != null;
   }

   public static boolean isArtifact(ItemStack var0) {
      resolve();
      return artifactClass != null && !var0.isEmpty() && artifactClass.isInstance(var0.getItem());
   }

   public static NonNullList<ItemStack> load(Player var0) {
      NonNullList var1 = NonNullList.withSize(5, ItemStack.EMPTY);
      CompoundTag var2 = var0.getPersistentData().getCompound("PlayerPersisted");
      CompoundTag var3 = var2.getCompound("stalarts");
      if (var3.contains("Belt")) {
         ContainerHelper.loadAllItems(var3.getCompound("Belt"), var1);
      }

      return var1;
   }

   private static void save(Player var0, NonNullList<ItemStack> var1) {
      resolve();
      if (saveMethod != null) {
         try {
            saveMethod.invoke(null, var0, var1);
            return;
         } catch (Throwable var5) {
         }
      }

      CompoundTag var2 = var0.getPersistentData();
      CompoundTag var3 = var2.getCompound("PlayerPersisted");
      CompoundTag var4 = var3.getCompound("stalarts");
      var4.put("Belt", ContainerHelper.saveAllItems(new CompoundTag(), var1, true));
      var3.put("stalarts", var4);
      var2.put("PlayerPersisted", var3);
   }

   static void clear(Player p) { save(p, NonNullList.withSize(5, ItemStack.EMPTY)); }

   public static Container clientContainer() {
      return new ArtBelt.BeltContainer();
   }

   public static Container serverContainer(final Player var0) {
      ArtBelt.BeltContainer var1 = new ArtBelt.BeltContainer();
      NonNullList var2 = load(var0);

      for (int var3 = 0; var3 < 5; var3++) {
         var1.setItem(var3, (ItemStack)var2.get(var3));
      }

      var1.addListener(new ContainerListener() {
         public void containerChanged(Container var1) {
            NonNullList var2 = NonNullList.withSize(5, ItemStack.EMPTY);

            for (int var3 = 0; var3 < 5; var3++) {
               var2.set(var3, var1.getItem(var3).copy());
            }

            ArtBelt.save(var0, var2);
         }
      });
      return var1;
   }

   static class BeltContainer extends SimpleContainer {
      BeltContainer() {
         super(5);
      }

      public boolean canPlaceItem(int var1, ItemStack var2) {
         return ArtBelt.isArtifact(var2);
      }

      public int getMaxStackSize() {
         return 1;
      }
   }
}
