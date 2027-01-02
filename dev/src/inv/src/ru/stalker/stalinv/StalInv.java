package ru.stalker.stalinv;

import java.util.Optional;
import java.util.UUID;
import java.util.function.Supplier;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.common.extensions.IForgeMenuType;
import net.minecraftforge.event.TickEvent.Phase;
import net.minecraftforge.event.TickEvent.PlayerTickEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent;
import net.minecraftforge.event.entity.player.PlayerEvent.SaveToFile;
import net.minecraftforge.event.server.ServerStoppedEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.network.IContainerFactory;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkHooks;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.NetworkEvent.Context;
import net.minecraftforge.network.simple.SimpleChannel;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

@Mod("stalinv")
public class StalInv {
   public static final String MODID = "stalinv";
   public static final String NET_VERSION = "9";
   public static final UUID WEIGHT_MOD = UUID.fromString("6b0e2c1a-6f43-4f2e-9a51-2f1c0d6e7a11");
   public static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(ForgeRegistries.MENU_TYPES, "stalinv");
   public static final RegistryObject<MenuType<EquipMenu>> EQUIP = MENUS.register("equip", () -> IForgeMenuType.create(EquipMenu::client));
   static final DeferredRegister<net.minecraft.world.level.block.Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, "stalinv");
   static final DeferredRegister<net.minecraft.world.item.Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalinv");
   public static final RegistryObject<net.minecraft.world.level.block.Block> STASH = BLOCKS.register("stash", StashBlock::new);
   public static final RegistryObject<net.minecraft.world.item.Item> STASH_ITEM = ITEMS.register("stash", () -> new net.minecraft.world.item.BlockItem(STASH.get(), new net.minecraft.world.item.Item.Properties()));
   public static final SimpleChannel NET = NetworkRegistry.newSimpleChannel(
      new ResourceLocation("stalinv", "main"), () -> NET_VERSION, NetworkRegistry.acceptMissingOr(NET_VERSION), NetworkRegistry.acceptMissingOr(NET_VERSION)
   );

   public StalInv() {
      IEventBus var1 = FMLJavaModLoadingContext.get().getModEventBus();
      MENUS.register(var1);
      BLOCKS.register(var1);
      ITEMS.register(var1);
      var1.addListener(EventPriority.NORMAL, false, net.minecraftforge.event.BuildCreativeModeTabContentsEvent.class, e -> { String t = e.getTabKey().location().toString(); if (t.equals("stalraid:tab") || t.equals("minecraft:functional_blocks")) e.accept(STASH_ITEM); });
      var1.addListener(EventPriority.NORMAL, false, FMLCommonSetupEvent.class, var0 -> { Weights.load(); Sizes.load(); });
      NET.registerMessage(0, StalInv.OpenMsg.class, (var0, var1x) -> {
      }, var0 -> new StalInv.OpenMsg(), StalInv::handleOpen, Optional.of(NetworkDirection.PLAY_TO_SERVER));
      MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, PlayerTickEvent.class, StalInv::onPlayerTick);
      Net2.init(); Hands.init();
      MinecraftForge.EVENT_BUS.addListener(EventPriority.LOW, false, net.minecraftforge.event.entity.living.LivingEvent.LivingJumpEvent.class, Carry::jump);
      MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, false, net.minecraftforge.event.entity.living.LivingDropsEvent.class, Extra::onDrops);
      MinecraftForge.EVENT_BUS.addListener(EventPriority.LOW, false, net.minecraftforge.event.entity.player.EntityItemPickupEvent.class, Net2::pickup);
      MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, net.minecraftforge.event.entity.player.PlayerContainerEvent.Open.class, Net2::container);
      MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, net.minecraftforge.event.entity.player.PlayerEvent.PlayerLoggedInEvent.class, Net2::login);
      MinecraftForge.EVENT_BUS.addListener(EventPriority.LOW, false, net.minecraftforge.event.entity.player.PlayerInteractEvent.RightClickBlock.class, Net2::block);
      MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, net.minecraftforge.event.RegisterCommandsEvent.class, e -> e.getDispatcher().register(net.minecraft.commands.Commands.literal("invsize").requires(s -> s.hasPermission(2)).then(net.minecraft.commands.Commands.argument("w", com.mojang.brigadier.arguments.IntegerArgumentType.integer(1, 8)).then(net.minecraft.commands.Commands.argument("h", com.mojang.brigadier.arguments.IntegerArgumentType.integer(1, 8)).executes(c -> { ItemStack t = c.getSource().getPlayerOrException().getMainHandItem(); if (t.isEmpty()) return 0; int w = com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(c, "w"), h = com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(c, "h"); Sizes.set(t, w, h); Net2.rules(); c.getSource().sendSuccess(() -> Component.literal(t.getHoverName().getString() + ": " + w + " × " + h + " клеток"), true); return 1; })))));
      // /invwear <вещь> — сразу надеть (проверка снаряжения, операторам)
      MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, net.minecraftforge.event.RegisterCommandsEvent.class, e -> e.getDispatcher().register(net.minecraft.commands.Commands.literal("invwear").requires(s -> s.hasPermission(2)).then(net.minecraft.commands.Commands.argument("item", net.minecraft.commands.arguments.item.ItemArgument.item(e.getBuildContext())).executes(c -> { ItemStack t = net.minecraft.commands.arguments.item.ItemArgument.getItem(c, "item").createItemStack(1, false); int i = Wear.extra(Wear.key(t)); if (i < 0) return 0; ServerPlayer p = c.getSource().getPlayerOrException(); if (i == Extra.PACK) Packs.stow(p, Extra.get(p), Packs.PACK); ItemStack o = Extra.get(p).getItem(i); if (Packs.filled(o)) t.getOrCreateTag().put("StalIn", o.getTag().get("StalIn")); Extra.get(p).setItem(i, t); Extra.settle(p); return 1; }))));
      MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, PlayerLoggedOutEvent.class, var0 -> {
         if (var0.getEntity() instanceof ServerPlayer var1x) {
            Hands.forget(var1x); Extra.unload(var1x); Carry.forget(var1x);
         }
      });
      MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, SaveToFile.class, var0 -> Extra.save(var0.getEntity()));
      MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, ServerStoppedEvent.class, var0 -> Extra.clearAll());
      if (FMLEnvironment.dist.isClient()) {
         ClientInit.init(var1);
      }
   }

   public static String factionOf(Player var0) {
      String var1 = var0.getPersistentData().getCompound("PlayerPersisted").getString("stalnpc_faction");
      if (var1.isBlank() && var0.getTeam() != null) {
         var1 = var0.getTeam().getName();
      }

      return var1;
   }

   private static void handleOpen(StalInv.OpenMsg var0, Supplier<Context> var1) {
      Context var2 = var1.get();
      var2.enqueueWork(() -> {
         ServerPlayer var1x = var2.getSender();
         if (var1x != null && !var1x.isSpectator()) {
            try { Net2.open(var1x, null); } catch (Throwable e) { com.mojang.logging.LogUtils.getLogger().error("[stalinv] open", e); }
         }
      });
      var2.setPacketHandled(true);
   }

   private static void onPlayerTick(PlayerTickEvent var0) {
      if (var0.phase == Phase.END && !var0.side.isClient()) {
         Player var1 = var0.player;
         if (var1.tickCount % 4 == 0 && var1.isAlive() && !var1.isCreative() && !var1.isSpectator() && !(var1.containerMenu instanceof EquipMenu)) {
            Extra.settle(var1);
         }

         if (var1.isCreative() && var1.tickCount % 4 == 0) for (int i = 0; i < 9; i++) {                    // творческий: ключ из руки — в рюкзак
            ItemStack k = var1.getInventory().getItem(i);
            if (Sizes.key(k)) for (int j = 9; j < 36; j++) if (var1.getInventory().getItem(j).isEmpty()) { var1.getInventory().setItem(j, k); var1.getInventory().setItem(i, ItemStack.EMPTY); break; }
         }
         if (var1 instanceof ServerPlayer h) Hands.tick(h);
         if (var1.tickCount % 20 == 0) Extra.saveIfDirty(var1);
         if (var1.tickCount % 10 == 0 && var1 instanceof ServerPlayer p) Carry.tick(p);
      }
   }

   public static class OpenMsg {
   }
}
