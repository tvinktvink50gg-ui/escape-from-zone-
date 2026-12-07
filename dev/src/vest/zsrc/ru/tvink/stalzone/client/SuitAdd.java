package ru.tvink.stalzone.client;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.registries.ForgeRegistries;

import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/** Какая модель костюма/жилета у предмета в слоте груди. */
public final class SuitAdd {
    private SuitAdd() {}

    /** бронежилеты ZeroContact и наши -> модель */
    static final Map<String, String> VESTS = Map.of(
            "zerocontact:armor_6b2", "vest_6b2",
            "zerocontact:armor_6b23_1", "vest_6b23",
            "zerocontact:armor_6b23_2", "vest_6b23h",
            "zerocontact:jpc_armor", "vest_jpc",
            "zerocontact:armor_defender_2", "vest_defender",
            "stalvest:stalker_vest", "vest_stalker",
            "stalvest:granit_vest", "vest_granit");

    public static Set<String> add(Set<String> s, String id) { Set<String> n = new HashSet<>(s); n.add(id); return Set.copyOf(n); }

    public static String suitId(ItemStack s) {
        if (s.isEmpty()) return null;
        ResourceLocation id = ForgeRegistries.ITEMS.getKey(s.getItem());
        if (id == null) return null;
        if ("stalarts".equals(id.getNamespace())) return SuitMeshClient.AVAILABLE.contains(id.getPath()) ? id.getPath() : null;
        return VESTS.get(id.toString());
    }
}
