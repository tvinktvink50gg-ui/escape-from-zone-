package ru.tvink.staledit.client;

import java.lang.reflect.*;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.fml.ModList;
import ru.tvink.staledit.StalEdit;

/** Окна и инструменты других модов: каталог построек, планшет рейдов, декор */
final class Mods {
    static final boolean DECOR = ModList.get().isLoaded("staldecor"), RAID = ModList.get().isLoaded("stalraid"), CAT = ModList.get().isLoaded("stalbuilder"), LOOT = ModList.get().isLoaded("stalloot");
    static boolean fine(ItemStack s) { return DECOR && In.fine(s); }
    private static final class In { static boolean fine(ItemStack s) { return s.getItem() instanceof ru.tvink.staldecor.Fine; } static void raid() { ru.tvink.stalraid.Net.send("e_get", new CompoundTag()); } }
    /** точки рейда могли переехать — перечитать */
    static void raid() { if (RAID) In.raid(); }
    static void tablet(int d) { call("ru.tvink.stalraid.client.Tool", "cycle", new Class<?>[]{int.class}, d); }
    static void raidScreen() { call("ru.tvink.stalraid.client.Tool", "open", new Class<?>[0]); }
    static void catalog() { call("ru.stalker.stalbuilder.ClientState", "openCatalog", new Class<?>[0]); }
    private static void call(String c, String m, Class<?>[] t, Object... a) { try { Method q = Class.forName(c).getDeclaredMethod(m, t); q.setAccessible(true); q.invoke(null, a); } catch (Exception e) { StalEdit.LOG.warn("[редактор] {}.{}: {}", c, m, e.toString()); } }
    private static Field f(String n) throws Exception { Field f = Class.forName("ru.stalker.stalbuilder.ClientState").getDeclaredField(n); f.setAccessible(true); return f; }
    /** в каталоге нажали «Поставить» — дальше ставим своим призраком */
    static String placing() { if (!CAT) return null; try { Field f = f("placing"); Object e = f.get(null); if (e == null || f("placingEdit").getBoolean(null)) return null; f.set(null, null); Method m = e.getClass().getDeclaredMethod("id"); m.setAccessible(true); return (String) m.invoke(e); } catch (Exception e) { return null; } }
    /** выделенное — в каталог: родное окно «Новая постройка» */
    static void save(BlockPos a, BlockPos b) { try { f("selA").set(null, a); f("selB").set(null, b); f("editEntry").set(null, null); Class<?> p = Class.forName("ru.stalker.stalbuilder.PropsScreen"), m = Class.forName("ru.stalker.stalbuilder.PropsScreen$Mode"), n = Class.forName("ru.stalker.stalbuilder.Net$Entry"); Constructor<?> c = p.getDeclaredConstructor(m, n, Screen.class); c.setAccessible(true); Ed.mc().setScreen((Screen) c.newInstance(m.getEnumConstants()[0], null, null)); } catch (Exception e) { StalEdit.LOG.warn("[редактор] каталог: {}", e.toString()); } }
}
