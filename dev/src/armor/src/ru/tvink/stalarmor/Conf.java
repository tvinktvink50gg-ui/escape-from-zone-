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
    record Set(int chance, List<String> vests) {}
    static final Map<String, Set> NPC = new LinkedHashMap<>();
    static {
        NPC.put("world", new Set(35, List.of("kora_black", "kora_grey", "rig_coyote", "rig_olive", "old_khaki", "old_birch", "scrap_rust", "carrier_olive")));
        NPC.put("scav", new Set(45, List.of("kora_black", "kora_navy", "rig_coyote", "rig_black", "old_khaki", "old_birch", "scrap_rust", "scrap_green", "scrap_dark")));
        NPC.put("raider", new Set(80, List.of("carrier_olive", "carrier_coyote", "carrier_black", "carrier_multi", "carrier_navy", "old_red", "assault_tan", "assault_green")));
        NPC.put("boss", new Set(100, List.of("assault_black", "assault_digital", "sapper_lite", "sapper_black", "sapper_grey", "sapper_olive")));
    }
    static void load() {
        var f = FMLPaths.CONFIGDIR.get().resolve("stalarmor.json");
        try {
            if (Files.exists(f)) {
                JsonObject o = JsonParser.parseString(Files.readString(f)).getAsJsonObject();
                if (o.has("reduce")) for (var e : o.getAsJsonObject("reduce").entrySet()) REDUCE[Integer.parseInt(e.getKey())] = e.getValue().getAsFloat() / 100f;
                wear = num(o, "wear", wear); broken = num(o, "broken", broken * 100) / 100; melee = num(o, "melee", melee * 100) / 100; blast = num(o, "explosion", blast * 100) / 100; whole = (int) num(o, "npcDropWhole", whole); wholeBoss = (int) num(o, "bossDropWhole", wholeBoss); second = (int) num(o, "secondPart", second);
                if (o.has("npc")) { NPC.clear(); for (var e : o.getAsJsonObject("npc").entrySet()) { JsonObject q = e.getValue().getAsJsonObject(); List<String> l = new ArrayList<>(); q.getAsJsonArray("vests").forEach(x -> l.add(x.getAsString())); NPC.put(e.getKey(), new Set(q.get("chance").getAsInt(), l)); } }
                return;
            }
            JsonObject o = new JsonObject(); o.addProperty("_info", "Броня. reduce — сколько % урона пули в корпус держит класс с целыми плитами; broken — сколько от этого остаётся у разбитых, %; wear — износ плит на единицу удержанного урона; melee и explosion — доля защиты от ударов и взрывов, %; npcDropWhole / bossDropWhole — шанс (%), что броник упадёт целым, иначе его части, secondPart — шанс второй части; npc — кому какая броня: world — обычные НПС, scav / raider / boss — в рейде");
            JsonObject r = new JsonObject(); for (int i = 2; i < 7; i++) r.addProperty("" + i, Math.round(REDUCE[i] * 100)); o.add("reduce", r); o.addProperty("broken", Math.round(broken * 100)); o.addProperty("wear", wear); o.addProperty("melee", Math.round(melee * 100)); o.addProperty("explosion", Math.round(blast * 100)); o.addProperty("npcDropWhole", whole); o.addProperty("bossDropWhole", wholeBoss); o.addProperty("secondPart", second);
            JsonObject n = new JsonObject(); NPC.forEach((k, s) -> { JsonObject q = new JsonObject(); q.addProperty("chance", s.chance); JsonArray a = new JsonArray(); s.vests.forEach(a::add); q.add("vests", a); n.add(k, q); }); o.add("npc", n);
            Files.writeString(f, new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(o));
        } catch (Exception e) { StalArmor.LOG.error("config/stalarmor.json", e); }
    }
    private static float num(JsonObject o, String k, float d) { return o.has(k) ? o.get(k).getAsFloat() : d; }
}
