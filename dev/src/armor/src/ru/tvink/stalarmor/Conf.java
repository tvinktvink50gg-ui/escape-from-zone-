package ru.tvink.stalarmor;

import com.google.gson.*;
import net.minecraftforge.fml.loading.FMLPaths;

import java.nio.file.Files;
import java.util.*;

/** config/stalarmor.json — защита по классам, износ, кому из НПС какая броня */
final class Conf {
    private Conf() {}
    static final float[] REDUCE = {0, .12f, .24f, .35f, .46f, .56f, .66f};
    static float wear = 2.2f, broken = .3f, melee = .55f, blast = .7f; static int whole = 10, wholeBoss = 50, second = 35;
    /** rig — шанс разгрузки, rigs — какие */
    record Set(int chance, List<String> vests, int rig, List<String> rigs) {}
    static final Map<String, Set> NPC = new LinkedHashMap<>();
    static {
        NPC.put("world", new Set(55, List.of("kora_black", "kora_black", "slim_olive", "slim_olive", "plate_olive", "tyre_black", "zvar_pripyat"), 50, List.of("belt_olive", "chest_khaki", "chest_khaki")));
        NPC.put("scav", new Set(45, List.of("kora_black", "kora_black", "slim_olive", "tyre_khaki", "zvar_rad"), 45, List.of("belt_olive", "belt_olive", "chest_khaki")));
        NPC.put("raider", new Set(90, List.of("slim_olive", "plate_olive", "plate_olive", "plate_multi", "storm_green"), 75, List.of("chest_khaki", "mod_coyote", "mod_multi")));
        NPC.put("boss", new Set(100, List.of("storm_green", "stone_olive"), 80, List.of("mod_coyote", "mod_black")));
    }
    static void load() {
        var f = FMLPaths.CONFIGDIR.get().resolve("stalarmor.json");
        try {
            if (Files.exists(f)) {
                JsonObject o = JsonParser.parseString(Files.readString(f)).getAsJsonObject();
                if (o.has("reduce")) for (var e : o.getAsJsonObject("reduce").entrySet()) REDUCE[Integer.parseInt(e.getKey())] = e.getValue().getAsFloat() / 100f;
                wear = num(o, "wear", wear); broken = num(o, "broken", broken * 100) / 100; melee = num(o, "melee", melee * 100) / 100; blast = num(o, "explosion", blast * 100) / 100; whole = (int) num(o, "npcDropWhole", whole); wholeBoss = (int) num(o, "bossDropWhole", wholeBoss); second = (int) num(o, "secondPart", second);
                if (o.has("npc") && num(o, "set", 1) < 2) { o.addProperty("set", 3); o.add("npc", npc()); Files.writeString(f, new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(o)); }      // набор брони сменился: список НПС новый, остальные числа прежние
                else if (o.has("npc")) {
                    if (num(o, "set", 1) < 3) {                                                                       // самодельная броня: дописать к тому, что настроено
                        o.addProperty("set", 3); for (String[] q : new String[][]{{"world", "tyre_black", "zvar_pripyat"}, {"scav", "tyre_khaki", "zvar_rad"}}) if (o.getAsJsonObject("npc").has(q[0])) { JsonArray a = o.getAsJsonObject("npc").getAsJsonObject(q[0]).getAsJsonArray("vests"); a.add(q[1]); a.add(q[2]); }
                        Files.writeString(f, new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(o));
                    }
                    NPC.clear(); for (var e : o.getAsJsonObject("npc").entrySet()) { JsonObject q = e.getValue().getAsJsonObject(); List<String> l = new ArrayList<>(); q.getAsJsonArray("vests").forEach(x -> l.add(x.getAsString())); List<String> rl = new ArrayList<>(); if (q.has("rigs")) q.getAsJsonArray("rigs").forEach(x -> rl.add(x.getAsString())); NPC.put(e.getKey(), new Set(q.get("chance").getAsInt(), l, (int) num(q, "rig", 0), rl)); } }
                return;
            }
            JsonObject o = new JsonObject(); o.addProperty("_info", "Броня. reduce — сколько % урона пули в корпус держит класс с целыми плитами; broken — сколько от этого остаётся у разбитых, %; wear — износ плит на единицу удержанного урона; melee и explosion — доля защиты от ударов и взрывов, %; npcDropWhole / bossDropWhole — шанс (%), что броник упадёт целым, иначе его части, secondPart — шанс второй части; npc — кому какая броня (chance — шанс броника, rig — шанс разгрузки, цвет подбирается под одежду): world — обычные НПС, scav / raider / boss — в рейде");
            JsonObject r = new JsonObject(); for (int i = 2; i < 7; i++) r.addProperty("" + i, Math.round(REDUCE[i] * 100)); o.add("reduce", r); o.addProperty("broken", Math.round(broken * 100)); o.addProperty("wear", wear); o.addProperty("melee", Math.round(melee * 100)); o.addProperty("explosion", Math.round(blast * 100)); o.addProperty("npcDropWhole", whole); o.addProperty("bossDropWhole", wholeBoss); o.addProperty("secondPart", second);
            o.addProperty("set", 3); o.add("npc", npc());
            Files.writeString(f, new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(o));
        } catch (Exception e) { StalArmor.LOG.error("config/stalarmor.json", e); }
    }
    private static JsonObject npc() { JsonObject n = new JsonObject(); NPC.forEach((k, s) -> { JsonObject q = new JsonObject(); q.addProperty("chance", s.chance); q.add("vests", list(s.vests)); q.addProperty("rig", s.rig); q.add("rigs", list(s.rigs)); n.add(k, q); }); return n; }
    private static JsonArray list(List<String> l) { JsonArray a = new JsonArray(); l.forEach(a::add); return a; }
    private static float num(JsonObject o, String k, float d) { return o.has(k) ? o.get(k).getAsFloat() : d; }
}
