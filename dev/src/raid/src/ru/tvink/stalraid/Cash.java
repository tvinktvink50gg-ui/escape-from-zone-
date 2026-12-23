package ru.tvink.stalraid;

import java.lang.reflect.Field;
import java.util.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.item.*;

/** Деньги — предметы-купюры; их цена берётся из stalinv (Money.VALUES). */
final class Cash {
    @SuppressWarnings("unchecked") static Map<String, Long> values() {
        try { Field f = Class.forName("ru.stalker.stalinv.Money").getField("VALUES"); Map<String, Long> m = (Map<String, Long>) f.get(null); if (m != null && !m.isEmpty()) return m; } catch (Throwable ignored) { } return Map.of("minecraft:gold_nugget", 100L);
    }
    static long of(ItemStack s) { if (s.isEmpty()) return 0; Long v = values().get(BuiltInRegistries.ITEM.getKey(s.getItem()).toString()); return v == null ? 0 : v; }
    static long total(Player p) { long t = 0; Inventory n = p.getInventory(); for (int i = 0; i < n.getContainerSize(); i++) t += of(n.getItem(i)) * n.getItem(i).getCount(); return t; }
    /** забрать сумму, сдачу вернуть купюрами */
    static boolean take(ServerPlayer p, long sum) {
        if (total(p) < sum) return false; Inventory n = p.getInventory(); List<Integer> sl = new ArrayList<>(); for (int i = 0; i < n.getContainerSize(); i++) if (of(n.getItem(i)) > 0) sl.add(i); sl.sort(Comparator.comparingLong(i -> of(n.getItem(i))));
        long left = sum; for (int i : sl) { ItemStack s = n.getItem(i); long v = of(s); while (left > 0 && !s.isEmpty()) { s.shrink(1); left -= v; } if (left <= 0) break; } give(p, -left); return true;
    }
    static void give(ServerPlayer p, long sum) {
        List<Map.Entry<String, Long>> v = new ArrayList<>(values().entrySet()); v.sort((a, b) -> Long.compare(b.getValue(), a.getValue()));
        for (var e : v) while (e.getValue() > 0 && sum >= e.getValue()) { Item it = BuiltInRegistries.ITEM.get(new ResourceLocation(e.getKey())); if (it == Items.AIR) break; int c = (int) Math.min(sum / e.getValue(), it.getMaxStackSize()); sum -= c * e.getValue(); ItemStack s = new ItemStack(it, c); if (!p.getInventory().add(s)) p.drop(s, false); }
    }
    static String fmt(long v) { return String.format(Locale.ROOT, "%,d", v).replace(',', ' ') + " ₽"; }
    /** снять всё из слотов Curios (артефакты, рюкзак), если он есть */
    static void clearCurios(ServerPlayer p) {
        try { Class<?> api = Class.forName("top.theillusivec4.curios.api.CuriosApi"); Object lo = api.getMethod("getCuriosInventory", net.minecraft.world.entity.LivingEntity.class).invoke(null, p); Object o = lo.getClass().getMethod("resolve").invoke(lo); if (!((Optional<?>) o).isPresent()) return;
            Object h = ((Optional<?>) o).get(); Object inv = Class.forName("top.theillusivec4.curios.api.type.capability.ICuriosItemHandler").getMethod("getEquippedCurios").invoke(h); var q = (net.minecraftforge.items.IItemHandlerModifiable) inv; for (int i = 0; i < q.getSlots(); i++) q.setStackInSlot(i, ItemStack.EMPTY); } catch (Throwable ignored) { }
    }
}
