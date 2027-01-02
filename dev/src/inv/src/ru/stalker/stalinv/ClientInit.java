package ru.stalker.stalinv;

import net.minecraft.ChatFormatting;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.client.gui.screens.MenuScreens.ScreenConstructor;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.event.ScreenEvent.Opening;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.player.ItemTooltipEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;

public final class ClientInit {
   private ClientInit() {
   }

   public static void init(IEventBus var0) {
      var0.addListener(
         EventPriority.NORMAL,
         false,
         FMLClientSetupEvent.class,
         var0x -> var0x.enqueueWork(() -> MenuScreens.register((MenuType)StalInv.EQUIP.get(), new ScreenConstructor<EquipMenu, EquipScreen>() {
                  public EquipScreen create(EquipMenu var1, Inventory var2, Component var3) {
                     return new EquipScreen(var1, var2, var3);
                  }
               }))
      );
      MinecraftForge.EVENT_BUS.addListener(EventPriority.LOW, false, Opening.class, ClientInit::onOpening);
      MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, net.minecraftforge.event.TickEvent.ClientTickEvent.class, HandsClient::tick);
      MinecraftForge.EVENT_BUS.addListener(EventPriority.LOW, false, net.minecraftforge.client.event.InputEvent.MouseScrollingEvent.class, HandsClient::wheel);
      MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, false, net.minecraftforge.client.event.RenderGuiEvent.Pre.class, e -> { if (Minecraft.getInstance().screen instanceof EquipScreen) e.setCanceled(true); });
      MinecraftForge.EVENT_BUS.addListener(EventPriority.LOW, false, net.minecraftforge.client.event.RenderTooltipEvent.Color.class, e -> { if (Minecraft.getInstance().screen instanceof EquipScreen) { e.setBackground(0xF2101315); e.setBorderStart(0xFF8A7344); e.setBorderEnd(0xFF3A4346); } });
      var0.addListener(EventPriority.NORMAL, false, net.minecraftforge.client.event.RegisterGuiOverlaysEvent.class, e -> { e.registerAboveAll("carry", CarryHud::draw); e.registerAboveAll("using", HandsClient::draw); });
      MinecraftForge.EVENT_BUS.addListener(EventPriority.LOW, false, net.minecraftforge.client.event.MovementInputUpdateEvent.class, CarryHud::input);
      MinecraftForge.EVENT_BUS.addListener(EventPriority.LOW, false, net.minecraftforge.client.event.ComputeFovModifierEvent.class, CarryHud::fov);
      MinecraftForge.EVENT_BUS
         .addListener(
            EventPriority.LOW,
            false,
            ItemTooltipEvent.class,
            var0x -> {
               if (Minecraft.getInstance().screen instanceof EquipScreen) {
                  ItemStack var1 = var0x.getItemStack();
                  double var2 = Weights.of(var1);
                  String var4 = "Вес: "
                     + Weights.kg(var2)
                     + " кг"
                     + (var1.getCount() > 1 ? "  (×" + var1.getCount() + " = " + Weights.fmt(var2 * (double)var1.getCount()) + " кг)" : "");
                  var0x.getToolTip().add(Component.literal(var4).withStyle(ChatFormatting.DARK_GRAY));
                  if (Hands.usable(var1)) var0x.getToolTip().add(Component.literal(Hands.hand(var1) ? "F — использовать" : "F или цифра быстрой ячейки — использовать").withStyle(ChatFormatting.GRAY)); else if (Sizes.grenade(var1)) var0x.getToolTip().add(Component.literal("Цифра быстрой ячейки — бросить").withStyle(ChatFormatting.GRAY));
                  double bonus = Carry.bonus(var1);
                  if (bonus > 0) var0x.getToolTip().add(Component.literal("Запас груза: +" + Weights.fmt(bonus) + " кг").withStyle(ChatFormatting.GREEN));
                  long var5 = Money.of(var1);
                  if (var5 > 0L) {
                     var0x.getToolTip().add(Component.literal("Номинал: " + Money.fmt(var5) + " " + Money.symbol).withStyle(ChatFormatting.GOLD));
                  }
               }
            }
         );
   }

   static boolean serverHasMod() {
      ClientPacketListener var0 = Minecraft.getInstance().getConnection();
      return var0 != null && StalInv.NET.isRemotePresent(var0.getConnection());
   }

   public static String beltKeyName() {
      Minecraft var0 = Minecraft.getInstance();

      for (KeyMapping var4 : var0.options.keyMappings) {
         if ("STALKER".equals(var4.getCategory()) && var4.getDefaultKey().getValue() == 66) {
            return var4.getTranslatedKeyMessage().getString();
         }
      }

      return "B";
   }

   private static void onOpening(Opening var0) {
      if (var0.getNewScreen() != null && var0.getNewScreen().getClass() == InventoryScreen.class) {
         Minecraft var1 = Minecraft.getInstance();
         if (var1.player != null && !var1.player.isCreative() && !var1.player.isSpectator()) {
            if (serverHasMod()) {
               var0.setCanceled(true);
               StalInv.NET.sendToServer(new StalInv.OpenMsg());
            }
         }
      }
   }
}
