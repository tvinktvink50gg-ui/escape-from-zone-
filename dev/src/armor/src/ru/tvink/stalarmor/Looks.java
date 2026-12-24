package ru.tvink.stalarmor;

import com.google.gson.JsonObject;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.registries.ForgeRegistries;

import java.util.HashMap;
import java.util.Map;

/** Как костюм выглядит на человеке и герметичен ли он (stalarmor_looks.json). */
public final class Looks {
    private Looks() {}
    /** wear — одежда stalface, vest — броник по умолчанию, own — встроенный шлем с маской, back — что на спине, tint — цвет застёжки химзащиты */
    public record Look(String id, String wear, String vest, String own, String back, int tint, int bio, int rad) { public boolean sealed() { return own != null; } }
    private static final Map<String, Look> ALL = new HashMap<>();
    static { for (var e : StalArmor.read("stalarmor_looks.json").getAsJsonObject().entrySet()) { JsonObject o = e.getValue().getAsJsonObject(); ALL.put(e.getKey(), new Look(e.getKey(), s(o, "wear"), s(o, "vest"), s(o, "own"), s(o, "back"), o.has("tint") ? Integer.parseInt(s(o, "tint").substring(1), 16) : -1, n(o, "bio"), n(o, "rad"))); } }
    private static String s(JsonObject o, String k) { return o.has(k) ? o.get(k).getAsString() : null; }
    private static int n(JsonObject o, String k) { return o.has(k) ? o.get(k).getAsInt() : 0; }

    public static Look of(ItemStack s) {
        if (s.isEmpty()) return null; var k = ForgeRegistries.ITEMS.getKey(s.getItem()); if (k == null) return null;
        return ALL.get(k.getNamespace().equals("stalmil") || k.getNamespace().equals("stalarts") ? k.getPath() : k.toString());
    }
    public static Look of(LivingEntity e) { return of(e.getItemBySlot(EquipmentSlot.CHEST)); }
    /** для stalface (через отражение) */
    public static String wear(ItemStack s) { Look l = of(s); return l == null ? null : l.wear; }
    /** шлем с маской встроены в костюм */
    public static boolean sealed(ItemStack s) { Look l = of(s); return l != null && l.sealed(); }
    static boolean sealed(LivingEntity e) { Look l = of(e); return l != null && l.sealed(); }
}
