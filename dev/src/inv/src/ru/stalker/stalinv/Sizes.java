package ru.stalker.stalinv;

import com.google.gson.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.*;
import net.minecraft.world.item.*;
import net.minecraftforge.fml.loading.FMLPaths;
import net.minecraftforge.registries.ForgeRegistries;

/** Размер предмета в клетках. Правится в config/stalinv-sizes.json, сервер присылает свои правила игрокам. */
public final class Sizes {
    private static final Map<String, int[]> GUNS = new LinkedHashMap<>(), ITEMS = new LinkedHashMap<>(), WORDS = new LinkedHashMap<>();
    private static final Map<Item, int[]> CACHE = new IdentityHashMap<>(); private static final int[] ONE = {1, 1}; static String json = "{}"; public static int version; private static final List<String> BULK = new ArrayList<>(List.of("stalkercubedr:skin", "stalkercubedr:tail", "stalkercubedr:arm", "stalkercubedr:eye", "stalkercubedr:gastank", "stalkercubedr:deathrat", "stalkercubedr:largecase", "stalkercubedr:militarygrate"));
    static {
        String[] g = {"8x3 pkp mg42 gauss sgauss", "7x3 m249 rpd rpk", "8x2 svd sv98 l96a1", "7x2 rpk16 sr25 g28 mossberg r870 spas", "6x2 ak74m akm an94 as_val vss hk416 lr300 m4a1 scarh sg550 saiga", "5x2 aks74u aug g36 l85a1 evo3 ppsh scarl usas vityaz", "4x2 bizon groza p90 vector", "3x2 mp7", "2x1 beretta deagle nagant pm tt33 usp"};
        for (String s : g) { String[] q = s.split(" "); for (int i = 1; i < q.length; i++) GUNS.put(q[i], parse(q[0])); }
        // части имён предметов — по порядку, первое совпадение
        String[] w = {"3x3 backpack_1lvl", "3x4 backpack_2lvl", "4x4 backpack_3lvl", "3x3 backpack", "2x5 guitar", "2x2 medpack", "2x1 armymedkit army_medkit scientificmedkit science_medkit", "2x2 bigrepairkit toolkit", "2x1 repairkit", "3x2 largecase militarygrate", "2x2 case_ skin psyhelmet titaniummesh",
            "1x3 sapshovel", "2x3 gastank", "2x1 photocamera dryfood pnv nvg ammo_box", "1x2 knife beer vodka water drink nonstop wine cola emittingdetector dozimetr detector armburer armizlom prc_148", "2x2 raw_hide"};
        for (String s : w) { String[] q = s.split(" "); for (int i = 1; i < q.length; i++) WORDS.put(q[i], parse(q[0])); }
    }
    private Sizes() { }
    static int[] parse(String s) { String[] q = s.toLowerCase(Locale.ROOT).split("[xх*]"); return new int[]{Math.max(1, Math.min(8, Integer.parseInt(q[0].trim()))), Math.max(1, Math.min(8, Integer.parseInt(q[1].trim())))}; }

    static boolean isGun(ItemStack s) { return s.hasTag() && s.getTag().contains("GunId"); }
    static String gunId(ItemStack s) { String id = s.getTag().getString("GunId"); return id.substring(id.indexOf(':') + 1); }
    /** ширина и высота, как предмет лежит без поворота */
    public static int[] of(ItemStack s) {
        if (s.isEmpty()) return ONE; if (isGun(s)) { int[] v = GUNS.get(gunId(s)); return v == null ? new int[]{5, 2} : v; }
        if (s.hasTag() && s.getTag().contains("AttachmentId") && !ITEMS.containsKey("tacz:attachment")) { String a = s.getTag().getString("AttachmentId"); if (a.matches("zone:(sup_308|sup_12)")) return new int[]{3, 1}; return a.matches("zone:(pso1|p29|prism|lpvo|sniper|sup_.*|light_tube|light_old|laser_combo|bipod|akm_rail)") || a.contains("silenc") || a.contains("scope") || a.contains("stock") || a.contains("suppress") ? new int[]{2, 1} : ONE; }
        return CACHE.computeIfAbsent(s.getItem(), k -> item(s));
    }
    /** ключ или ключ-карта: в руки не взять никогда, даже в творческом режиме */
    public static boolean key(ItemStack s) { if (s.isEmpty()) return false; ResourceLocation id = ForgeRegistries.ITEMS.getKey(s.getItem()); return id != null && (id.getNamespace().equals("stalloot") || id.getNamespace().equals("stalkercubedr")) && (id.getPath().startsWith("key_") || id.getPath().equals("key") || id.getPath().startsWith("keycard")); }
    /** броник / граната — для своих ячеек */
    public static boolean slot(ItemStack s, String k) { return s.getItem() instanceof Sized z && z.slot().equals(k); }
    public static boolean vest(ItemStack s) { return s.getItem() instanceof Sized z && z.slot().equals("vest"); }
    public static boolean grenade(ItemStack s) { if (s.isEmpty()) return false; if (s.getItem() instanceof Sized z) return z.slot().equals("grenade"); ResourceLocation id = ForgeRegistries.ITEMS.getKey(s.getItem()); return id != null && !(s.getItem() instanceof BlockItem) && id.getPath().matches(".*(grenade|flashbang|molotov|smoke|frag|rgd|rgn|rgo|f1_|_f1|m67|m84).*|f1") && !id.getPath().contains("launcher"); }
    /** нельзя держать в руках */
    public static boolean bulky(ItemStack s) { if (s.isEmpty()) return false; if (key(s)) return true; if (s.getItem() instanceof Sized z) return z.bulky(); ResourceLocation id = ForgeRegistries.ITEMS.getKey(s.getItem()); if (id == null || s.getItem() instanceof SpawnEggItem || s.getItem() instanceof ArmorItem) return false; String n = id.toString(); if (n.startsWith("stalkercubedr:army") || n.startsWith("stalkercubedr:armor")) return false; for (String b : BULK) if (n.startsWith(b)) return true; return false; }
    /** правка из игры: размер этого предмета (или этой пушки) */
    static void set(ItemStack s, int w, int h) {
        w = Math.max(1, Math.min(8, w)); h = Math.max(1, Math.min(8, h)); String k = isGun(s) ? "guns" : "items", id = isGun(s) ? gunId(s) : String.valueOf(ForgeRegistries.ITEMS.getKey(s.getItem()));
        int fw = w, fh = h; edit(o -> { if (!o.has(k)) o.add(k, new JsonObject()); o.getAsJsonObject(k).addProperty(id, fw + "x" + fh); });
    }
    /** поправить правила, сохранить в файл и применить */
    static void edit(java.util.function.Consumer<JsonObject> f) {
        try { JsonObject o = JsonParser.parseString(json).getAsJsonObject(); f.accept(o); json = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(o); Files.writeString(FMLPaths.CONFIGDIR.get().resolve("stalinv-sizes.json"), json); apply(json); } catch (Exception e) { System.err.println("[stalinv] правила не сохранены: " + e); }
    }
    private static int[] item(ItemStack s) {
        Item it = s.getItem(); ResourceLocation id = ForgeRegistries.ITEMS.getKey(it); String n = id == null ? "" : id.toString(), p = id == null ? "" : id.getPath(); int[] v = ITEMS.get(n); if (v != null) return v; if (it instanceof Sized z) return z.cells();
        EquipmentSlot e = LivingEntity.getEquipmentSlotForItem(s); if (it instanceof ArmorItem || e.isArmor() && !(it instanceof BlockItem)) return e == EquipmentSlot.CHEST ? p.contains("exo") || p.contains("heavy") || p.startsWith("hvy") || p.startsWith("sx") ? new int[]{3, 4} : new int[]{3, 3} : new int[]{2, 2};
        if (!p.contains("spawn_egg") && !(it instanceof BlockItem)) for (var w : WORDS.entrySet()) if (p.contains(w.getKey())) return w.getValue();
        if (it instanceof SwordItem || it instanceof TieredItem) return new int[]{1, 3}; if (it instanceof BowItem || it instanceof CrossbowItem) return new int[]{2, 3}; if (it instanceof ShieldItem) return new int[]{2, 2}; return ONE;
    }
    public static int[] of(ItemStack s, boolean rot) { int[] v = of(s); return rot ? new int[]{v[1], v[0]} : v; }
    public static int area(ItemStack s) { int[] v = of(s); return v[0] * v[1]; }

    static void load() {
        Path f = FMLPaths.CONFIGDIR.get().resolve("stalinv-sizes.json");
        try {
            if (!Files.exists(f)) { JsonObject o = new JsonObject(); o.addProperty("_info", "Размер в клетках: ширина x высота. guns — по ид пушки, items — точный ид предмета (например \"minecraft:diamond\": \"1x1\"), words — по части имени"); o.add("guns", dump(GUNS)); o.add("items", new JsonObject()); o.add("words", dump(WORDS)); JsonArray b = new JsonArray(); BULK.forEach(b::add); o.addProperty("_bulk", "bulk — что нельзя держать в руках: начало ид предмета"); o.add("bulk", b); Files.writeString(f, new GsonBuilder().setPrettyPrinting().create().toJson(o)); }
            json = Files.readString(f); JsonObject all = JsonParser.parseString(json).getAsJsonObject(); if (Carry.fill(all)) edit(o -> Carry.fill(o)); if (!all.has("hand")) edit(o -> { if (o.has("hand")) return; o.addProperty("_hand", "hand — что ещё можно держать в руках в выживании, кроме оружия, медицины и артефактов: начало ид предмета"); o.add("hand", new JsonArray()); }); apply(json);
        } catch (Exception e) { System.err.println("[stalinv] stalinv-sizes.json: " + e); }
    }
    private static JsonObject dump(Map<String, int[]> m) { JsonObject o = new JsonObject(); m.forEach((k, v) -> o.addProperty(k, v[0] + "x" + v[1])); return o; }
    static void apply(String s) {
        JsonObject o = JsonParser.parseString(s).getAsJsonObject(); CACHE.clear(); Hands.reset(); version++; Hands.EXTRA.clear(); if (o.has("hand")) for (JsonElement e : o.getAsJsonArray("hand")) Hands.EXTRA.add(e.getAsString()); if (o.has("bulk")) { BULK.clear(); for (JsonElement e : o.getAsJsonArray("bulk")) BULK.add(e.getAsString()); } fill(o, "guns", GUNS); fill(o, "items", ITEMS); fill(o, "words", WORDS); Packs.STORE.clear(); if (o.has("store")) for (var e : o.getAsJsonObject("store").entrySet()) Packs.STORE.put(e.getKey(), e.getValue().getAsString()); Carry.apply(o);
    }
    private static void fill(JsonObject o, String k, Map<String, int[]> m) { if (!o.has(k)) return; for (var e : o.getAsJsonObject(k).entrySet()) try { m.put(e.getKey(), parse(e.getValue().getAsString())); } catch (Exception ignored) { } }
}
