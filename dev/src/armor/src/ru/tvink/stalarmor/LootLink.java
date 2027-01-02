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
        Tables.MORE.put("weapon", List.of("stalarmor:kora_black 1 3", "stalarmor:slim_olive 1 2", "stalarmor:belt_olive 1 3", "stalarmor:chest_khaki 1 3", "stalarmor:part_plates{vest:\"c3\"} 1 4", "stalarmor:part_plates{vest:\"c4\"} 1 2", "stalarmor:part_straps 1 5", "stalarmor:steel 1 3", "stalarmor:ratnik 1 1", "stalarmor:gp5 1 3", "stalarmor:zvar_pripyat 1 1", "stalarmor:bag_raid 1 1", "stalarmor:bag_tour 1 2", "stalarmor:tyre_black 1 2", "stalarmor:tanker 1 2"));
        Tables.MORE.put("med", List.of("stalarmor:filter 1 6", "stalarmor:resp 1 3", "stalarmor:gp5 1 2"));
        Tables.MORE.put("vault", List.of("stalarmor:plate_olive 1 4", "stalarmor:plate_multi 1 2", "stalarmor:storm_green 1 2", "stalarmor:mod_coyote 1 3", "stalarmor:mod_multi 1 2", "stalarmor:part_plates{vest:\"c5\"} 1 4", "stalarmor:part_plates{vest:\"c6\"} 1 1", "stalarmor:pano 1 2", "stalarmor:heavy 1 1", "stalarmor:fast 1 2", "stalarmor:filter 1-2 5", "stalarmor:bag_raid_multi 1 2", "stalarmor:bag_trek 1 2"));
        Tables.MORE.put("garage", List.of("stalarmor:part_straps 1 5", "stalarmor:belt_olive 1 3", "stalarmor:weld_danger 1 2", "stalarmor:weld_skull 1 1", "stalarmor:miner_orange 1 3", "stalarmor:moto_blue 1 2", "stalarmor:moto_red 1 1", "stalarmor:tyre_khaki 1 2", "stalarmor:zvar_rad 1 1", "stalarmor:bag_sidor 1 4", "stalarmor:bag_tour_brown 1 2", "stalarmor:bag_trek_blue 1 1"));
    }
    private static ItemStack loot(String id, int n) { var i = BuiltInRegistries.ITEM.get(new ResourceLocation("stalloot", id)); return i == Items.AIR ? ItemStack.EMPTY : new ItemStack(i, n); }
    /** разгрузки, маски, шлемы и фильтры на обмен — всегда в списке */
    private static final String[][] SHOP = {{"bag_sidor", "matches 1"}, {"bag_tour", "duct_tape 2", "cigarettes 1"}, {"bag_tour_black", "duct_tape 2", "cigarettes 1"}, {"bag_raid", "aramid 2", "duct_tape 2"}, {"bag_raid_black", "aramid 2", "duct_tape 2"}, {"bag_raid_multi", "aramid 2", "duct_tape 2"}, {"bag_trek", "aramid 3", "bolts 2", "duct_tape 2"}, {"weld_skull", "bolts 1", "paint 2"}, {"weld_petryk", "bolts 1", "paint 3"}, {"weld_jaws", "bolts 1", "paint 2"}, {"weld_danger", "bolts 1", "paint 2"}, {"miner_orange", "krona 1", "bolts 1"}, {"miner_white", "krona 1", "bolts 1"}, {"tanker", "radio 1", "duct_tape 1"}, {"tanker_brown", "radio 1", "duct_tape 1"}, {"moto_blue", "paint 2", "aramid 1"}, {"moto_red", "paint 2", "aramid 1"}, {"ushanka", "cigarettes 1", "matches 1"}, {"ushanka_black", "cigarettes 1", "matches 1"}, {"hustka_red", "matches 2"}, {"hustka_black", "matches 2"}, {"belt_olive", "duct_tape 2"}, {"chest_khaki", "duct_tape 2", "aramid 1"}, {"chest_black", "duct_tape 2", "aramid 1"}, {"mod_coyote", "aramid 2", "radio 1"}, {"mod_black", "aramid 2", "radio 1"}, {"filter 2", "krona 1", "duct_tape 1"}, {"resp", "cigarettes 1", "duct_tape 1"}, {"gp5", "thermos 1", "duct_tape 2"}, {"pmk", "hose 1", "spirit 1"}, {"pano", "hose 2", "aramid 1", "watch 1"}, {"baff", "matches 2"}, {"baff_olive", "matches 2"}, {"steel", "bolts 1", "paint 1"}, {"steel_black", "bolts 1", "paint 1"}, {"ratnik", "aramid 1", "bolts 1"}, {"ratnik_black", "aramid 1", "bolts 1"}, {"fast", "aramid 1", "radio 1"}, {"fast_black", "aramid 1", "radio 1"}, {"heavy", "aramid 2", "motor 1", "bolts 2"}};
    private static ItemStack own(String s) { String[] q = s.split(" "); var i = BuiltInRegistries.ITEM.get(new ResourceLocation("stalarmor", q[0])); return new ItemStack(i, q.length > 1 ? Integer.parseInt(q[1]) : 1); }
    private static void deals(ServerPlayer p, Parts.Sink out) {
        for (String[] d : SHOP) { List<ItemStack> g = new ArrayList<>(); for (int i = 1; i < d.length; i++) { String[] q = d[i].split(" "); add(g, loot(q[0], Integer.parseInt(q[1]))); } if (!g.isEmpty()) out.deal(Parts.trader(), g, own(d[0])); }
        for (var e : StalArmor.VESTS.entrySet()) {                                           // сборка: от чего есть чехол
            ItemStack shell = StalArmor.SHELL.get().of(e.getKey()); if (e.getValue().get().rig() || Parts.count(p, shell) == 0) continue; VestItem v = e.getValue().get();
            List<ItemStack> g = new ArrayList<>(List.of(shell, StalArmor.PLATES.get().of("c" + v.v.cls()), StalArmor.STRAPS.get().of(""))); add(g, loot("duct_tape", 1)); if (v.v.cls() >= 5) add(g, loot("aramid", 1)); out.deal(Parts.trader(), g, new ItemStack(v));
        }
        // починка: надетый и лежащие в рюкзаке побитые броники
        List<ItemStack> l = new ArrayList<>(); var bag = Extra.grids(p).bag(); for (int i = 0; i < bag.size(); i++) if (bag.get(i).getItem() instanceof VestItem && bag.get(i).isDamaged()) l.add(bag.get(i));
        for (ItemStack s : l) { VestItem v = (VestItem) s.getItem(); List<ItemStack> g = new ArrayList<>(List.of(s.copy())); if (VestItem.whole(s) < .6f) g.add(StalArmor.PLATES.get().of("c" + v.v.cls())); else add(g, loot("duct_tape", 2)); ItemStack r = s.copy(); r.setDamageValue(0); out.deal(Parts.trader(), g, r); }
    }
    private static void add(List<ItemStack> g, ItemStack s) { if (!s.isEmpty()) g.add(s); }
}
