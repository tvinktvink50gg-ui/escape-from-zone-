package ru.tvink.stalarmor;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import ru.stalker.stalinv.Extra;
import ru.tvink.stalloot.Parts;
import ru.tvink.stalloot.Tables;

import java.util.ArrayList;
import java.util.List;

/** Связь со stalloot: сборка и починка у механика, броня в ящиках */
final class LootLink {
    private LootLink() {}
    static void init() {
        Parts.MAKERS.add(LootLink::deals);
        Tables.MORE.put("weapon", List.of("stalarmor:kora_black 1 3", "stalarmor:old_khaki 1 3", "stalarmor:rig_olive 1 3", "stalarmor:part_plates{vest:\"c3\"} 1 4", "stalarmor:part_plates{vest:\"c4\"} 1 2", "stalarmor:part_straps 1 5"));
        Tables.MORE.put("vault", List.of("stalarmor:carrier_olive 1 4", "stalarmor:carrier_multi 1 2", "stalarmor:assault_tan 1 2", "stalarmor:part_plates{vest:\"c5\"} 1 4", "stalarmor:part_plates{vest:\"c6\"} 1 1"));
        Tables.MORE.put("garage", List.of("stalarmor:part_straps 1 5", "stalarmor:scrap_rust 1 2"));
    }
    private static ItemStack loot(String id, int n) { var i = BuiltInRegistries.ITEM.get(new ResourceLocation("stalloot", id)); return i == Items.AIR ? ItemStack.EMPTY : new ItemStack(i, n); }
    private static void deals(ServerPlayer p, Parts.Sink out) {
        for (var e : StalArmor.VESTS.entrySet()) {                                           // сборка: от чего есть чехол
            ItemStack shell = StalArmor.SHELL.get().of(e.getKey()); if (Parts.count(p, shell) == 0) continue; VestItem v = e.getValue().get();
            List<ItemStack> g = new ArrayList<>(List.of(shell, StalArmor.PLATES.get().of("c" + v.v.cls()), StalArmor.STRAPS.get().of(""))); add(g, loot("duct_tape", 1)); if (v.v.cls() >= 5) add(g, loot("aramid", 1)); out.deal(Parts.trader(), g, new ItemStack(v));
        }
        // починка: надетый и лежащие в рюкзаке побитые броники
        List<ItemStack> l = new ArrayList<>(); var bag = Extra.grids(p).bag(); for (int i = 0; i < bag.size(); i++) if (bag.get(i).getItem() instanceof VestItem && bag.get(i).isDamaged()) l.add(bag.get(i));
        for (ItemStack s : l) { VestItem v = (VestItem) s.getItem(); List<ItemStack> g = new ArrayList<>(List.of(s.copy())); if (VestItem.whole(s) < .6f) g.add(StalArmor.PLATES.get().of("c" + v.v.cls())); else add(g, loot("duct_tape", 2)); ItemStack r = s.copy(); r.setDamageValue(0); out.deal(Parts.trader(), g, r); }
    }
    private static void add(List<ItemStack> g, ItemStack s) { if (!s.isEmpty()) g.add(s); }
}
