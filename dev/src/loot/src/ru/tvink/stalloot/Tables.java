package ru.tvink.stalloot;

import com.google.gson.*;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import java.nio.file.*;
import java.util.*;
import net.minecraft.commands.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.TagParser;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Container;
import net.minecraft.world.item.*;
import net.minecraftforge.fml.loading.FMLPaths;

/** Что где лежит: config/stalloot.json. Строка: «ид{nbt} мин-макс вес». Имя другой категории со знаком # — взять из неё */
public final class Tables {
    record Row(ItemStack item, String ref, int min, int max, int weight) { }
    static final Map<String, List<Row>> CATS = new LinkedHashMap<>(); static int minutes = 45;
    static final String[][] DEF = {
        {"pockets", "Карманы и шкафчики", "stalloot:cigarettes 1 14", "stalloot:matches 1 14", "stalkercubedr:money_100 1-3 10", "stalkercubedr:money_500 1-2 6", "stalloot:krona 1 8", "stalloot:watch 1 2", "stalloot:gold_chain 1 1", "stalkercubedr:keycardgreen 1 1", "stalkercubedr:bread 1 5", "stalarts:bandage 1-2 7", "#ammo_small 8", "stalkercubedr:chocolatebar_1 1 6"},
        {"bag", "Сумки", "#pockets 20", "#food 18", "#med 12", "#home 16", "#ammo_small 14", "stalloot:thermos 1 6", "stalloot:aramid 1 2", "stalloot:laptop 1 1", "#pistol 3"},
        {"office", "Картотеки и столы", "stalloot:folder 1 7", "stalloot:cigarettes 1 10", "stalloot:matches 1 10", "stalkercubedr:money_500 1-2 6", "stalloot:hdd 1 3", "stalloot:krona 1 8", "stalloot:watch 1 1", "stalkercubedr:document_1 1 4", "stalkercubedr:fleshdrive_1 1 4", "stalloot:spirit 1 3"},
        {"tools", "Инструмент", "stalloot:wrench 1 10", "stalloot:hammer 1 12", "stalloot:pliers 1 12", "stalloot:drill 1 5", "stalloot:duct_tape 1 12", "stalloot:bolts 1 12", "stalloot:wire_coil 1 9", "stalloot:gun_oil 1 6", "stalloot:paint 1 7", "stalloot:hose 1 5", "stalkercubedr:smallrepairkit 1 3"},
        {"med", "Медицина", "stalarts:bandage 1-3 20", "stalarts:medkit 1 14", "stalarts:army_medkit 1 5", "stalarts:science_medkit 1 2", "stalarts:antirad 1-2 9", "stalarts:antidote 1 5", "stalarts:psy_block 1 4", "stalloot:spirit 1 8", "stalkercubedr:barvinok 1 4"},
        {"food", "Еда", "stalkercubedr:bread 1-2 14", "stalkercubedr:beer 1-2 10", "stalkercubedr:nonstop 1 9", "stalkercubedr:chocolatebar_1 1-2 9", "stalkercubedr:dryfood 1 6", "stalkercubedr:tea 1 5", "stalloot:thermos 1 4", "stalloot:kettle 1 3"},
        {"weapon", "Оружейные ящики", "#rifle 9", "#pistol 14", "#ammo 40", "stalloot:gunpowder 1 9", "stalloot:gun_oil 1 10", "stalloot:aramid 1 3", "stalarts:army_medkit 1 4", "stalnpc:flashbang 1-2 4"},
        {"tech", "Компьютеры", "stalloot:gpu 1 4", "stalloot:hdd 1 14", "stalloot:circuit 1 18", "stalloot:wire_coil 1 10", "stalloot:krona 1 8", "stalkercubedr:fleshdrive_1 1 5"},
        {"gold", "Сейфы", "stalkercubedr:money_1000 1-5 20", "stalkercubedr:money_5000 1-3 12", "stalkercubedr:money_10000 1-2 5", "stalloot:gold_chain 1 10", "stalloot:watch 1 10", "stalloot:medal 1 8", "stalloot:folder 1 8", "stalloot:flask 1 3", "#pistol 5", "stalkercubedr:keycardyellow 1 3"},
        {"home", "Быт (полки)", "stalloot:kettle 1 10", "stalloot:thermos 1 10", "stalloot:toilet_paper 1 14", "stalloot:cigarettes 1 12", "stalloot:matches 1 12", "stalloot:spirit 1 8", "stalloot:radio 1 6", "stalloot:samovar 1 1", "stalkercubedr:bread 1 6"},
        {"garage", "Гараж, склад", "stalloot:car_battery 1 8", "stalloot:canister 1 10", "stalloot:motor 1 7", "stalloot:paint 1 12", "stalloot:hose 1 10", "stalloot:bolts 1 14", "#tools 24"},
        {"science", "Наука", "stalloot:flask 1 8", "stalloot:folder 1 12", "stalloot:laptop 1 6", "stalloot:radio_tube 1 14", "stalloot:circuit 1 12", "stalloot:eye_jar 1 5", "stalloot:brain_jar 1 2", "stalarts:science_medkit 1 5", "stalarts:psy_block 1 6"},
        {"mutant", "Части мутантов", "stalloot:dog_tail 1 14", "stalloot:boar_hoof 1 14", "stalloot:pseudodog_hide 1 9", "stalloot:eye_jar 1 9", "stalloot:snork_foot 1 7", "stalloot:tentacles 1 5", "stalloot:chimera_claw 1 2", "stalloot:brain_jar 1 1"},
        {"vault", "Закрытые комнаты", "#rifle 16", "#gold 16", "#med 10", "#ammo 14", "stalloot:gpu 1 6", "stalloot:laptop 1 7", "stalloot:gold_chain 1 8", "stalloot:watch 1 7", "stalloot:samovar 1 4", "stalloot:car_battery 1 6", "stalloot:aramid 1 7", "stalloot:brain_jar 1 3", "stalloot:chimera_claw 1 3", "stalarts:science_medkit 1-2 8", "stalkercubedr:money_10000 1-3 8", "stalloot:medal 1 6"},
        {"ammo", "Патроны", "tacz:ammo{AmmoId:\"tacz:545x39\"} 20-60 16", "tacz:ammo{AmmoId:\"tacz:762x39\"} 20-60 14", "tacz:ammo{AmmoId:\"tacz:556x45\"} 20-60 12", "tacz:ammo{AmmoId:\"tacz:762x54\"} 10-40 8", "tacz:ammo{AmmoId:\"zone:9x39\"} 10-30 7", "tacz:ammo{AmmoId:\"tacz:12g\"} 6-20 12", "tacz:ammo{AmmoId:\"tacz:308\"} 10-30 6", "#ammo_small 16"},
        {"ammo_small", "Патроны пистолетные", "tacz:ammo{AmmoId:\"tacz:9mm\"} 10-40 16", "tacz:ammo{AmmoId:\"tacz:45acp\"} 10-30 10", "tacz:ammo{AmmoId:\"tacz:50ae\"} 5-14 3"},
        {"pistol", "Пистолеты", gun("pm"), gun("tt33"), gun("nagant"), gun("beretta") + "", gun("usp"), gun("deagle").replace(" 10", " 3")},
        {"rifle", "Автоматы и ружья", gun("aks74u"), gun("ak74m"), gun("akm"), gun("mossberg"), gun("r870"), gun("ppsh"), gun("bizon"), gun("vityaz"), gun("saiga").replace(" 10", " 5"), gun("svd").replace(" 10", " 2"), gun("as_val").replace(" 10", " 2"), gun("pkp").replace(" 10", " 1")}};
    static String gun(String g) { return "tacz:modern_kinetic_gun{GunId:\"zone:" + g + "\",GunFireMode:\"SEMI\",GunCurrentAmmoCount:3} 1 10"; }

    /** добыча из других модов: категория → строки; в файл не пишется, пока её не правили в игре */
    public static final Map<String, List<String>> MORE = new LinkedHashMap<>();
    static void load() {
        Path f = FMLPaths.CONFIGDIR.get().resolve("stalloot.json");
        try {
            if (!Files.exists(f)) { JsonObject o = new JsonObject(); o.addProperty("_info", "Строка: ид{nbt} сколько(мин-макс) вес. #категория вес — взять из другой категории. refreshMinutes — через сколько минут ящики наполняются снова в обычном мире (0 — никогда); в рейде — каждый новый рейд"); o.addProperty("refreshMinutes", 45); o.addProperty("v", 2); JsonObject c = new JsonObject(); for (String[] d : DEF) { JsonObject q = new JsonObject(); q.addProperty("name", d[1]); JsonArray a = new JsonArray(); for (int i = 2; i < d.length; i++) a.add(d[i]); q.add("items", a); c.add(d[0], q); } o.add("categories", c); Files.writeString(f, new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(o)); }
            JsonObject o = JsonParser.parseString(Files.readString(f)).getAsJsonObject(); minutes = o.has("refreshMinutes") ? o.get("refreshMinutes").getAsInt() : 45; CATS.clear(); NAMES.clear(); LOST.clear();
            for (var e : o.getAsJsonObject("categories").entrySet()) { JsonObject q = e.getValue().getAsJsonObject(); NAMES.put(e.getKey(), q.has("name") ? q.get("name").getAsString() : e.getKey()); List<Row> l = new ArrayList<>(); for (JsonElement s : q.getAsJsonArray("items")) { Row r = row(s.getAsString()); if (r != null) l.add(r); else LOST.computeIfAbsent(e.getKey(), k -> new ArrayList<>()).add(s.getAsString()); } CATS.put(e.getKey(), l); }
            if (!o.has("v")) { for (String[] d : DEF) if (!CATS.containsKey(d[0])) { List<Row> l = new ArrayList<>(); for (int i = 2; i < d.length; i++) { Row r = row(d[i]); if (r != null) l.add(r); } CATS.put(d[0], l); NAMES.put(d[0], d[1]); } save(); }
            for (var e : MORE.entrySet()) { List<Row> l = CATS.get(e.getKey()); if (l == null) continue; for (String s : e.getValue()) { Row r = row(s); if (r != null && l.stream().noneMatch(q -> q.item != null && ItemStack.isSameItem(q.item, r.item))) l.add(r); } }
            LootMod.LOG.info("[добыча] категорий {}, предметов {}", CATS.size(), CATS.values().stream().mapToInt(List::size).sum());
        } catch (Exception e) { LootMod.LOG.error("[добыча] config/stalloot.json", e); }
    }
    public static final Map<String, String> NAMES = new LinkedHashMap<>();
    /** строки с предметами модов, которых сейчас нет: не теряем при сохранении */
    static final Map<String, List<String>> LOST = new HashMap<>();
    static String line(Row r) { return (r.ref != null ? "#" + r.ref : BuiltInRegistries.ITEM.getKey(r.item.getItem()) + (r.item.hasTag() ? r.item.getTag().toString() : "") + " " + (r.min == r.max ? "" + r.min : r.min + "-" + r.max)) + " " + r.weight; }
    static void save() { try { JsonObject o = new JsonObject(); o.addProperty("_info", "Строка: ид{nbt} сколько(мин-макс) вес. #категория вес — взять из другой категории. Проще править в игре: «Набор слесаря», ПКМ в воздух"); o.addProperty("refreshMinutes", minutes); o.addProperty("v", 2); JsonObject c = new JsonObject(); CATS.forEach((k, l) -> { JsonObject q = new JsonObject(); q.addProperty("name", NAMES.getOrDefault(k, k)); JsonArray a = new JsonArray(); l.forEach(r -> a.add(line(r))); LOST.getOrDefault(k, List.of()).forEach(a::add); q.add("items", a); c.add(k, q); }); o.add("categories", c); Files.writeString(FMLPaths.CONFIGDIR.get().resolve("stalloot.json"), new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(o)); } catch (Exception e) { LootMod.LOG.error("[добыча] не сохранено", e); } }
    static Row row(String s) {
        s = s.trim(); if (s.startsWith("#")) { String[] q = s.substring(1).split("\\s+"); return new Row(ItemStack.EMPTY, q[0], 1, 1, q.length > 1 ? Integer.parseInt(q[1]) : 10); } int e = s.contains("}") ? s.lastIndexOf('}') + 1 : s.contains(" ") ? s.indexOf(' ') : s.length(); String[] q = s.substring(e).trim().split("\\s+"); ItemStack t = stack(s.substring(0, e)); if (t.isEmpty()) return null;
        String[] n = (q.length > 0 && !q[0].isEmpty() ? q[0] : "1").split("-"); int a = Integer.parseInt(n[0]), b = n.length > 1 ? Integer.parseInt(n[1]) : a; return new Row(t, null, a, b, q.length > 1 ? Integer.parseInt(q[1]) : 10);
    }
    /** «ид{nbt}» → предмет; нет такого мода — пусто */
    static ItemStack stack(String s) { if (s.startsWith("key:")) return Keys.stack(s.substring(4)); int i = s.indexOf('{'); ResourceLocation id = ResourceLocation.tryParse(i < 0 ? s : s.substring(0, i)); if (id == null || !BuiltInRegistries.ITEM.containsKey(id)) return ItemStack.EMPTY; ItemStack t = new ItemStack(BuiltInRegistries.ITEM.get(id)); if (i >= 0) try { t.setTag(TagParser.parseTag(s.substring(i))); } catch (CommandSyntaxException e) { LootMod.LOG.warn("[добыча] {}: {}", s, e.getMessage()); } return t; }
    public static ItemStack roll(String cat, RandomSource r) { return roll(cat, r, 0); }
    private static ItemStack roll(String cat, RandomSource r, int deep) {
        List<Row> l = CATS.get(cat); if (l == null || l.isEmpty() || deep > 5) return ItemStack.EMPTY; int n = 0; for (Row q : l) n += q.weight; int k = r.nextInt(Math.max(1, n)); for (Row q : l) { k -= q.weight; if (k < 0) { if (q.ref != null) return roll(q.ref, r, deep + 1); ItemStack t = q.item.copy(); t.setCount(Math.min(t.getMaxStackSize(), q.min + r.nextInt(q.max - q.min + 1))); return t; } } return ItemStack.EMPTY;
    }
    /** наполнить ящик: по числу клеток, иногда почти пусто */
    static void fill(Container c, String cat, int cells, RandomSource r) { boolean rich = cat.equals("vault"); int left = !rich && r.nextInt(12) == 0 ? 0 : Math.max(2, cells - r.nextInt(cells / 2 + 1)) + (rich ? 4 : 0), s = 0; ItemStack key = Keys.luck(cat, r); if (!key.isEmpty()) c.setItem(s++, key); for (int i = 0; i < 9 && left > 0 && s < c.getContainerSize(); i++) { ItemStack t = roll(cat, r); if (t.isEmpty()) continue; int a = ru.stalker.stalinv.Sizes.area(t); if (a > left && s > 0) continue; c.setItem(s++, t); left -= Math.max(2, a); } }
    static void commands(CommandDispatcher<CommandSourceStack> d) { d.register(Commands.literal("loot_zone").requires(s -> s.hasPermission(2)).then(Commands.literal("reload").executes(c -> { Keys.load(); load(); Parts.load(); Barter.load(); c.getSource().sendSuccess(() -> Component.literal("Добыча и бартер перечитаны из config"), true); return 1; }))); }
}
