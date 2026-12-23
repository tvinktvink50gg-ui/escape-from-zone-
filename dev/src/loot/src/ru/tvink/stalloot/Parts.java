package ru.tvink.stalloot;

import com.google.gson.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.entity.living.LivingDropsEvent;
import net.minecraftforge.fml.loading.FMLPaths;
import net.minecraftforge.registries.RegistryObject;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

/**
 * Части оружия. С убитого НПС пушка редко падает целой — чаще одна-две её части; механик собирает из полного набора.
 * Список пушек и частей — stalloot_guns.json (gunparts.py), шансы и что просит механик — config/stalloot-parts.json.
 */
public final class Parts {
    public record Gun(String id, String name, String type, List<String> parts) { }
    public static final Map<String, Gun> GUNS = new LinkedHashMap<>(); public static final Map<String, RegistryObject<GunPart>> ITEMS = new LinkedHashMap<>();
    /** сборки других модов (броня): добавляются в окно механика на лету */
    public interface Sink { void deal(String trader, List<ItemStack> give, ItemStack get); }
    public interface Maker { void deals(ServerPlayer p, Sink s); }
    public static final List<Maker> MAKERS = new ArrayList<>();
    public static String trader() { return trader; }
    /** сколько таких у игрока: рюкзак, сумка, быстрые слоты, на базе — и склад */
    public static int count(ServerPlayer p, ItemStack t) { return Barter.count(p, t); }
    static int whole = 12, wholeBoss = 60, second = 35; static String trader = "Механик"; static final Map<String, List<String>> WORK = new LinkedHashMap<>();
    static final String[][] KINDS = {{"receiver", "Ствольная коробка", "2", "2", "1.5"}, {"barrel", "Ствол с цевьём", "3", "1", "1.3"}, {"stock", "Приклад", "2", "1", "0.6"}, {"frame", "Рамка пистолета", "1", "1", "0.5"}, {"slide", "Затвор пистолета", "1", "1", "0.4"}};

    static void register() {
        for (String[] k : KINDS) ITEMS.put(k[0], LootMod.ITEMS.register("gun_" + k[0], () -> new GunPart(k[0], k[1], Integer.parseInt(k[2]), Integer.parseInt(k[3]), Double.parseDouble(k[4]))));
        for (var e : LootMod.read("stalloot_guns.json").entrySet()) { JsonObject o = e.getValue().getAsJsonObject(); List<String> p = new ArrayList<>(); o.getAsJsonArray("parts").forEach(x -> p.add(x.getAsString())); GUNS.put(e.getKey(), new Gun(e.getKey(), o.get("name").getAsString(), o.get("type").getAsString(), p)); }
    }
    static List<ItemStack> all() { List<ItemStack> l = new ArrayList<>(); for (Gun g : GUNS.values()) for (String k : g.parts) l.add(ITEMS.get(k).get().of(g.id)); return l; }

    static void load() {
        Path f = FMLPaths.CONFIGDIR.get().resolve("stalloot-parts.json");
        try {
            if (!Files.exists(f)) {
                JsonObject o = new JsonObject(); o.addProperty("_info", "Части оружия. whole / wholeBoss — шанс (%), что с НПС / босса упадёт целая пушка; иначе — часть, а с шансом second (%) ещё одна. trader — кто собирает. work — что механик просит за сборку, по виду оружия");
                o.addProperty("whole", whole); o.addProperty("wholeBoss", wholeBoss); o.addProperty("second", second); o.addProperty("trader", trader); JsonObject w = new JsonObject();
                String[][] d = {{"pistol", "stalloot:bolts 1"}, {"smg", "stalloot:bolts 1", "stalloot:gun_oil 1"}, {"shotgun", "stalloot:bolts 1", "stalloot:gun_oil 1"}, {"rifle", "stalloot:bolts 1", "stalloot:gun_oil 1"}, {"dmr", "stalloot:bolts 1", "stalloot:gun_oil 2"}, {"sniper", "stalloot:bolts 1", "stalloot:gun_oil 2"}, {"mg", "stalloot:bolts 2", "stalloot:gun_oil 2"}, {"rpg", "stalloot:circuit 3", "stalloot:wire_coil 2"}};
                for (String[] q : d) { JsonArray a = new JsonArray(); for (int i = 1; i < q.length; i++) a.add(q[i]); w.add(q[0], a); } o.add("work", w); Files.writeString(f, Barter.gson().toJson(o));
            }
            JsonObject o = JsonParser.parseString(Files.readString(f)).getAsJsonObject(); whole = num(o, "whole", whole); wholeBoss = num(o, "wholeBoss", wholeBoss); second = num(o, "second", second); if (o.has("trader")) trader = o.get("trader").getAsString();
            WORK.clear(); if (o.has("work")) for (var e : o.getAsJsonObject("work").entrySet()) { List<String> l = new ArrayList<>(); e.getValue().getAsJsonArray().forEach(x -> l.add(x.getAsString())); WORK.put(e.getKey(), l); }
        } catch (Exception e) { LootMod.LOG.error("[части] config/stalloot-parts.json", e); }
    }
    private static int num(JsonObject o, String k, int d) { return o.has(k) ? o.get(k).getAsInt() : d; }

    /** сборка: пушки, от которых у игрока есть хоть одна часть */
    static List<Barter.Deal> deals(ServerPlayer p) {
        List<Barter.Deal> l = new ArrayList<>();
        for (Gun g : GUNS.values()) {
            boolean any = false; Barter.Deal d = new Barter.Deal(); d.trader = trader; d.build = true;
            for (String k : g.parts) { ItemStack t = ITEMS.get(k).get().of(g.id); d.give.add(t); any |= Barter.count(p, t) > 0; }
            if (!any || g.parts.isEmpty()) continue; for (String s : WORK.getOrDefault(g.type, List.of())) { ItemStack t = Barter.read(s); if (!t.isEmpty()) d.give.add(t); }
            d.get = Barter.read("tacz:modern_kinetic_gun{GunId:\"zone:" + g.id + "\",GunFireMode:\"SEMI\",GunCurrentAmmoCount:0} 1"); if (!d.get.isEmpty()) l.add(d);
        }
        return l;
    }

    /** с убитого НПС: целая пушка — редко, иначе её части (после stalraid, до мода с телом) */
    static void drops(LivingDropsEvent e) {
        LivingEntity m = e.getEntity(); if (m.level().isClientSide || !EntityType.getKey(m.getType()).getNamespace().equals("stalnpc")) return;
        RandomSource r = m.getRandom(); boolean boss = m.getPersistentData().getString("raid_kind").equals("boss"); List<ItemEntity> add = new ArrayList<>(); Set<String> seen = new HashSet<>();
        for (Iterator<ItemEntity> i = e.getDrops().iterator(); i.hasNext(); ) { Gun g = GUNS.get(id(i.next().getItem())); if (g == null || g.parts.isEmpty()) continue; seen.add(g.id); if (r.nextInt(100) < (boss ? wholeBoss : whole)) continue; i.remove(); broken(m, g, r, add); }
        Gun g = GUNS.get(id(m.getMainHandItem())); if (g != null && !g.parts.isEmpty() && !seen.contains(g.id)) broken(m, g, r, add);        // пушка не выпала вовсе — хотя бы часть
        e.getDrops().addAll(add);
    }
    /** имя для сообщений: пушку TACZ сервер сам назвать не может */
    static String title(ItemStack s) { Gun g = GUNS.get(id(s)); return g == null ? s.getHoverName().getString() : g.name; }
    private static String id(ItemStack s) { if (!s.hasTag()) return ""; String i = s.getTag().getString("GunId"); return i.startsWith("zone:") ? i.substring(5) : ""; }
    private static void broken(LivingEntity m, Gun g, RandomSource r, List<ItemEntity> add) {
        List<String> k = new ArrayList<>(g.parts); int n = r.nextInt(100) < second ? 2 : 1;
        for (int i = 0; i < n && !k.isEmpty(); i++) add.add(new ItemEntity(m.level(), m.getX(), m.getY() + .3, m.getZ(), ITEMS.get(k.remove(r.nextInt(k.size()))).get().of(g.id)));
    }
}
