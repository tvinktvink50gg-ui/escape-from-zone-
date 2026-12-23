package ru.tvink.stalloot;

import com.google.gson.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.fml.loading.FMLPaths;
import ru.stalker.stalinv.*;

/** Какие бывают ключи: config/stalloot-keys.json. Правится окном «Комнаты и ключи» */
public final class Keys {
    public static final String[] KINDS = {"brass", "steel", "card", "old"}, KIND_NAMES = {"Обычный", "Сейфовый", "Карта", "Старый"};
    static class Key { String id, name = "Ключ", kind = "brass", hint = ""; int uses = 5; final Map<String, Integer> where = new LinkedHashMap<>(); }
    static final Map<String, Key> ALL = new LinkedHashMap<>();
    static Path file() { return FMLPaths.CONFIGDIR.get().resolve("stalloot-keys.json"); }
    static void load() {
        ALL.clear(); try { if (!Files.exists(file())) return; for (JsonElement e : JsonParser.parseString(Files.readString(file())).getAsJsonObject().getAsJsonArray("keys")) { JsonObject o = e.getAsJsonObject(); Key k = new Key(); k.id = o.get("id").getAsString(); k.name = o.get("name").getAsString(); k.kind = o.has("kind") ? o.get("kind").getAsString() : "brass"; k.hint = o.has("hint") ? o.get("hint").getAsString() : ""; k.uses = o.has("uses") ? o.get("uses").getAsInt() : 5; if (o.has("where")) o.getAsJsonObject("where").entrySet().forEach(w -> k.where.put(w.getKey(), w.getValue().getAsInt())); ALL.put(k.id, k); }
            LootMod.LOG.info("[ключи] {}", ALL.size()); } catch (Exception e) { LootMod.LOG.error("[ключи] stalloot-keys.json", e); }
    }
    static void save() {
        try { JsonObject o = new JsonObject(); o.addProperty("_info", "where — в каких ящиках попадается и с какой вероятностью, %"); JsonArray a = new JsonArray(); for (Key k : ALL.values()) { JsonObject q = new JsonObject(); q.addProperty("id", k.id); q.addProperty("name", k.name); q.addProperty("kind", k.kind); q.addProperty("uses", k.uses); q.addProperty("hint", k.hint); JsonObject w = new JsonObject(); k.where.forEach(w::addProperty); q.add("where", w); a.add(q); } o.add("keys", a); Files.writeString(file(), Barter.gson().toJson(o)); } catch (Exception e) { LootMod.LOG.error("[ключи] не сохранено", e); }
    }
    static Key create(String name, String kind) { int i = 1; while (ALL.containsKey("k" + i)) i++; Key k = new Key(); k.id = "k" + i; k.name = name; k.kind = kind; k.where.put("pockets", 2); k.where.put("office", 3); k.where.put("gold", 4); ALL.put(k.id, k); return k; }
    static ItemStack stack(String id) { Key k = ALL.get(id); return k == null ? ItemStack.EMPTY : stack(k); }
    static ItemStack stack(Key k) { var it = LootMod.LOOT.get("key_" + k.kind); ItemStack t = new ItemStack((it == null ? LootMod.LOOT.get("key_brass") : it).get()); CompoundTag n = t.getOrCreateTag(); n.putString("key", k.id); n.putString("n", k.name); n.putString("h", k.hint); n.putInt("u", k.uses); n.putInt("m", k.uses); return t; }
    /** не попался ли в ящике с этой добычей ключ */
    static ItemStack luck(String cat, RandomSource r) { for (Key k : ALL.values()) { int p = k.where.getOrDefault(cat, 0); if (p > 0 && r.nextInt(100) < p) return stack(k); } return ItemStack.EMPTY; }

    interface Slot { ItemStack get(); void set(ItemStack t); }
    /** ключ у игрока: рюкзак, сумка, быстрые слоты; берём самый истёртый */
    static Slot find(ServerPlayer p, String id) {
        Slot best = null; int b = Integer.MAX_VALUE; for (Grid g : List.of(Extra.grids(p).bag(), Extra.grids(p).pouch())) for (int s = 0; s < g.size(); s++) if (KeyItem.id(g.get(s)).equals(id)) { int u = left(g.get(s)), i = s; if (u < b) { b = u; best = new Slot() { public ItemStack get() { return g.get(i); } public void set(ItemStack t) { if (t.isEmpty()) g.take(i, 1); } }; } }
        for (int s = 0; s < 9; s++) if (KeyItem.id(p.getInventory().getItem(s)).equals(id)) { int u = left(p.getInventory().getItem(s)), i = s; if (u < b) { b = u; best = new Slot() { public ItemStack get() { return p.getInventory().getItem(i); } public void set(ItemStack t) { p.getInventory().setItem(i, t); } }; } } return best;
    }
    static int left(ItemStack t) { return t.getTag().getInt("m") <= 0 ? 1000000 : t.getTag().getInt("u"); }
    /** потратить одно открытие; true — ключ сломался */
    static boolean use(ServerPlayer p, Slot s) { ItemStack t = s.get(); boolean dead = false; if (t.getTag().getInt("m") > 0) { int u = t.getTag().getInt("u") - 1; t.getTag().putInt("u", u); if (u <= 0) { s.set(ItemStack.EMPTY); dead = true; } } Extra.settle(p); Extra.save(p); return dead; }
}
