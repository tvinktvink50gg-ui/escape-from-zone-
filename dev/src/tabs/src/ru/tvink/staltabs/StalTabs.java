package ru.tvink.staltabs;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ScreenEvent;
import net.minecraftforge.common.CreativeModeTabRegistry;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.IExtensionPoint;
import net.minecraftforge.fml.ModLoadingContext;
import net.minecraftforge.fml.common.Mod;

import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.*;
import java.util.function.Supplier;

/** Творческий режим: вкладки со строительными блоками и декором — в начало, оружие/броня/аптечки — в конец;
 *  у вкладок TACZ, чей значок — стандартная пушка (их убрали из сборки), значок = первая пушка во вкладке. Только клиент. */
@Mod("staltabs")
public class StalTabs {
    public StalTabs() {
        ModLoadingContext.get().registerExtensionPoint(IExtensionPoint.DisplayTest.class,
            () -> new IExtensionPoint.DisplayTest(() -> IExtensionPoint.DisplayTest.IGNORESERVERONLY, (a, b) -> true));
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> MinecraftForge.EVENT_BUS.addListener(Client::open));
    }

    static class Client {
        static Object lastParams;

        static void open(ScreenEvent.Opening e) {
            if (!(e.getNewScreen() instanceof CreativeModeInventoryScreen)) return;
            Minecraft mc = Minecraft.getInstance();
            if (mc.player == null || mc.level == null) return;
            try {
                CreativeModeTabs.tryRebuildTabContents(mc.player.connection.enabledFeatures(),
                    mc.options.operatorItemsTab().get() && mc.player.canUseGameMasterBlocks(), mc.level.registryAccess());
                fixIcons();
                if (reorder()) {                                              // страницы вкладок считаются при создании окна — пересоздать
                    boolean op = mc.options.operatorItemsTab().get() && mc.player.canUseGameMasterBlocks();
                    e.setNewScreen(new CreativeModeInventoryScreen(mc.player, mc.player.connection.enabledFeatures(), op));
                }
            } catch (Throwable t) { System.err.println("[staltabs] " + t); }
        }

        static ResourceLocation id(CreativeModeTab t) { return BuiltInRegistries.CREATIVE_MODE_TAB.getKey(t); }

        /** доля блоков среди предметов вкладки */
        static double blockShare(CreativeModeTab t) {
            Collection<ItemStack> it = t.getDisplayItems(); if (it.isEmpty()) return 0;
            int b = 0; for (ItemStack s : it) if (s.getItem() instanceof BlockItem) b++;
            return b / (double) it.size();
        }

        static int rank(CreativeModeTab t) {
            if (t.getType() != CreativeModeTab.Type.CATEGORY) return -1;            // поиск, панель, инвентарь — на местах
            ResourceLocation r = id(t); String ns = r == null ? "" : r.getNamespace();
            double bs = blockShare(t);
            if (ns.equals("minecraft")) return bs >= 0.5 ? 0 : 2;                  // ванильные блоки — первыми, прочая ваниль — в середину
            if (ns.equals("tacz") || ns.equals("lrtactical")) return 4;            // оружие — в самый конец
            return bs >= 0.5 ? 1 : 3;                                             // блоки и декор модов — сразу за ванильными; снаряжение — перед оружием
        }

        @SuppressWarnings("unchecked")
        static boolean reorder() throws Exception {
            Field f = CreativeModeTabRegistry.class.getDeclaredField("SORTED_TABS"); f.setAccessible(true);
            List<CreativeModeTab> list = (List<CreativeModeTab>) f.get(null);
            List<Integer> slots = new ArrayList<>(); List<CreativeModeTab> cats = new ArrayList<>();
            for (int i = 0; i < list.size(); i++) if (rank(list.get(i)) >= 0) { slots.add(i); cats.add(list.get(i)); }
            Map<CreativeModeTab, Integer> rk = new HashMap<>(); for (CreativeModeTab t : cats) rk.put(t, rank(t));
            List<CreativeModeTab> sorted = new ArrayList<>(cats); sorted.sort(Comparator.comparingInt(rk::get));   // устойчивая сортировка
            boolean ch = !sorted.equals(cats);
            for (int i = 0; i < slots.size(); i++) list.set(slots.get(i), sorted.get(i));
            return ch;
        }

        static void fixIcons() throws Exception {
            Field icon = null, gen = null;
            for (Field fl : CreativeModeTab.class.getDeclaredFields()) {
                if (Modifier.isStatic(fl.getModifiers())) continue;
                if (fl.getType() == ItemStack.class) icon = fl;
                if (fl.getType() == Supplier.class) gen = fl;
            }
            if (icon == null) return; icon.setAccessible(true); if (gen != null) gen.setAccessible(true);
            for (CreativeModeTab t : BuiltInRegistries.CREATIVE_MODE_TAB) {
                ResourceLocation r = id(t); if (r == null || !r.getNamespace().equals("tacz")) continue;
                ItemStack cur = t.getIconItem();
                String gid = cur.hasTag() ? cur.getTag().getString("GunId") : "";
                if (gid.isEmpty() || !gid.startsWith("tacz:")) continue;        // значок не стандартная пушка — не трогаем
                Iterator<ItemStack> it = t.getDisplayItems().iterator(); if (!it.hasNext()) continue;
                ItemStack first = it.next().copy();
                icon.set(t, first); if (gen != null) gen.set(t, (Supplier<ItemStack>) () -> first);
            }
        }
    }
}
