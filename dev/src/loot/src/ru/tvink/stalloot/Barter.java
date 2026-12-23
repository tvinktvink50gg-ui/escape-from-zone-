package ru.tvink.stalloot;

import com.google.gson.*;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.StringArgumentType;
import java.nio.file.*;
import java.util.*;
import net.minecraft.commands.*;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.*;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.fml.loading.FMLPaths;
import ru.stalker.stalinv.*;

/** Обмен вещи на вещь: config/stalloot-barter.json. Правится из игры: быстрые слоты 1–4 — отдать, 9 — получить */
final class Barter {
    static class Deal { String trader = ""; final List<ItemStack> give = new ArrayList<>(); ItemStack get = ItemStack.EMPTY; boolean build; }
    /** что игрок видел в окне: общие сделки и его сборка у механика (номер строки — отсюда) */
    private static final Map<UUID, List<Deal>> SEEN = new HashMap<>();
    static final List<Deal> ALL = new ArrayList<>(); static int rev = 1;
    static final String[][] DEF = {
        {"Механик", g("aks74u", 30), "wrench", "bolts", "gun_oil"}, {"Механик", g("ak74m", 30), "motor", "gun_oil 2", "bolts 2"}, {"Механик", g("vityaz", 30), "circuit 2", "drill"}, {"Механик", g("as_val", 20), "gpu", "gun_oil 2", "aramid"}, {"Механик", g("pkp", 100), "samovar", "motor 2", "gunpowder 2"}, {"Механик", g("svd", 10), "laptop", "radio_tube 3", "gun_oil"}, {"Механик", "tacz:ammo{AmmoId:\"tacz:545x39\"} 60", "gunpowder", "bolts"}, {"Механик", "tacz:ammo{AmmoId:\"tacz:762x54\"} 40", "gunpowder 2"}, {"Механик", "tacz:ammo{AmmoId:\"zone:9x39\"} 40", "gunpowder", "circuit"}, {"Механик", "stalkercubedr:mediumrepairkit 1", "wrench", "pliers", "duct_tape 2"},
        {"Учёный", "stalarts:science_medkit 1", "eye_jar"}, {"Учёный", "stalarts:science_medkit 3", "brain_jar"}, {"Учёный", "stalarts:psy_block 2", "tentacles"}, {"Учёный", "stalarts:antirad 3", "flask"}, {"Учёный", "stalarts:army_medkit 2", "snork_foot"}, {"Учёный", "stalkercubedr:money_10000 2", "folder", "hdd"}, {"Учёный", "stalmil:ssp_green 1", "flask 2", "laptop", "brain_jar"},
        {"Охотник", g("mossberg", 6), "boar_hoof 2", "dog_tail 2"}, {"Охотник", g("saiga", 8), "chimera_claw", "pseudodog_hide 2"}, {"Охотник", "tacz:ammo{AmmoId:\"tacz:12g\"} 20", "dog_tail"}, {"Охотник", "stalmil:loner_3 1", "pseudodog_hide 3", "aramid"}, {"Охотник", "stalkercubedr:knife 1", "boar_hoof"},
        {"Бармен", "stalkercubedr:beer 3", "cigarettes 2"}, {"Бармен", "stalkercubedr:dryfood 2", "matches 2", "toilet_paper"}, {"Бармен", "stalkercubedr:money_5000 4", "watch"}, {"Бармен", "stalkercubedr:money_10000 3", "gold_chain"}, {"Бармен", "stalkercubedr:money_10000 5", "samovar"}, {"Бармен", "stalarts:medkit 2", "spirit", "thermos"}, {"Бармен", "stalkercubedr:backpack_2lvl 1", "car_battery", "canister", "radio"}, {"Бармен", g("pm", 8), "krona 2", "duct_tape"}};
    static String g(String id, int n) { return "tacz:modern_kinetic_gun{GunId:\"zone:" + id + "\",GunFireMode:\"SEMI\",GunCurrentAmmoCount:" + n + "} 1"; }
    static Path file() { return FMLPaths.CONFIGDIR.get().resolve("stalloot-barter.json"); }
    static ItemStack read(String s) { int e = s.contains("}") ? s.lastIndexOf('}') + 1 : s.contains(" ") ? s.indexOf(' ') : s.length(); String id = s.substring(0, e), n = s.substring(e).trim(); ItemStack t = Tables.stack(id.contains(":") ? id : "stalloot:" + id); if (!t.isEmpty()) t.setCount(n.isEmpty() ? 1 : Integer.parseInt(n)); return t; }
    static String write(ItemStack t) { return BuiltInRegistries.ITEM.getKey(t.getItem()) + (t.hasTag() ? t.getTag().toString() : "") + " " + t.getCount(); }

    static void load() {
        try {
            if (!Files.exists(file())) { JsonArray a = new JsonArray(); for (String[] d : DEF) { JsonObject o = new JsonObject(); o.addProperty("trader", d[0]); JsonArray q = new JsonArray(); for (int i = 2; i < d.length; i++) q.add(d[i].contains(":") ? d[i] : "stalloot:" + d[i] + (d[i].contains(" ") ? "" : " 1")); o.add("give", q); o.addProperty("get", d[1]); a.add(o); } JsonObject o = new JsonObject(); o.add("deals", a); Files.writeString(file(), gson().toJson(o)); }
            ALL.clear(); rev++; for (JsonElement e : JsonParser.parseString(Files.readString(file())).getAsJsonObject().getAsJsonArray("deals")) { JsonObject o = e.getAsJsonObject(); Deal d = new Deal(); d.trader = o.get("trader").getAsString(); d.get = read(o.get("get").getAsString()); boolean ok = !d.get.isEmpty(); for (JsonElement q : o.getAsJsonArray("give")) { ItemStack t = read(q.getAsString()); ok &= !t.isEmpty(); d.give.add(t); } if (ok && !d.give.isEmpty()) ALL.add(d); }
            LootMod.LOG.info("[бартер] сделок {}", ALL.size());
        } catch (Exception e) { LootMod.LOG.error("[бартер] stalloot-barter.json", e); }
    }
    static Gson gson() { return new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create(); }
    static void save() { try { JsonArray a = new JsonArray(); for (Deal d : ALL) { JsonObject o = new JsonObject(); o.addProperty("trader", d.trader); JsonArray q = new JsonArray(); d.give.forEach(t -> q.add(write(t))); o.add("give", q); o.addProperty("get", write(d.get)); a.add(o); } JsonObject o = new JsonObject(); o.add("deals", a); Files.writeString(file(), gson().toJson(o)); } catch (Exception e) { LootMod.LOG.error("[бартер] не сохранено", e); } }

    /** тот же ли предмет: у пушек, патронов и обвесов сравниваем только ид */
    static boolean same(ItemStack want, ItemStack t) { if (t.isEmpty() || want.getItem() != t.getItem()) return false; if (!want.hasTag()) return true; for (String k : new String[]{"GunId", "AmmoId", "AttachmentId", "key", "gun", "vest"}) if (want.getTag().contains(k)) return t.hasTag() && want.getTag().getString(k).equals(t.getTag().getString(k)); return ItemStack.isSameItemSameTags(want, t); }
    /** откуда брать: рюкзак, сумка, быстрые слоты и личный склад (на базе) */
    static List<Grid> grids(ServerPlayer p) { List<Grid> l = new ArrayList<>(List.of(Extra.grids(p).bag(), Extra.grids(p).pouch())); if (!Epoch.raid(p.level())) l.add(Box.stash(p).grid); return l; }
    static int count(ServerPlayer p, ItemStack w) { int n = 0; for (Grid g : grids(p)) for (int s = 0; s < g.size(); s++) if (same(w, g.get(s))) n += g.get(s).getCount(); for (int i = 0; i < 9; i++) if (same(w, p.getInventory().getItem(i))) n += p.getInventory().getItem(i).getCount(); return n; }
    static void take(ServerPlayer p, ItemStack w) { int n = w.getCount(); for (Grid g : grids(p)) for (int s = 0; s < g.size() && n > 0; s++) if (same(w, g.get(s))) n -= g.take(s, Math.min(n, g.get(s).getCount())).getCount(); for (int i = 0; i < 9 && n > 0; i++) { ItemStack t = p.getInventory().getItem(i); if (same(w, t)) { int k = Math.min(n, t.getCount()); t.shrink(k); n -= k; } } }

    static void open(ServerPlayer p, String trader) { CompoundTag n = new CompoundTag(); n.putString("trader", trader); n.putBoolean("open", true); send(p, n); }
    static void send(ServerPlayer p, CompoundTag n) {
        Extra.settle(p); ListTag l = new ListTag(); List<Deal> list = new ArrayList<>(ALL); list.addAll(Parts.deals(p)); for (Parts.Maker m : Parts.MAKERS) m.deals(p, (tr, give, get) -> { Deal d = new Deal(); d.trader = tr; d.build = true; d.give.addAll(give); d.get = get; list.add(d); }); SEEN.put(p.getUUID(), list); for (Deal d : list) { CompoundTag q = new CompoundTag(); q.putString("t", d.trader); q.putBoolean("b", d.build); ListTag g = new ListTag(); int[] have = new int[d.give.size()]; for (int i = 0; i < have.length; i++) { ItemStack t = d.give.get(i); CompoundTag c = t.copyWithCount(1).save(new CompoundTag()); c.putInt("n", t.getCount()); g.add(c); have[i] = count(p, t); } q.put("g", g); q.putIntArray("h", have); CompoundTag c = d.get.copyWithCount(1).save(new CompoundTag()); c.putInt("n", d.get.getCount()); q.put("r", c); l.add(q); }
        n.put("l", l); n.putInt("rev", rev); n.putBoolean("op", p.hasPermissions(2)); Net.to(p, "barter", n);
    }
    static void deal(ServerPlayer p, int i, int r) {
        CompoundTag n = new CompoundTag(); List<Deal> list = SEEN.getOrDefault(p.getUUID(), ALL); if (r != rev || i < 0 || i >= list.size()) { n.putString("msg", "Список обновился"); send(p, n); return; } Deal d = list.get(i); for (ItemStack t : d.give) if (count(p, t) < t.getCount()) { n.putString("msg", "Не хватает: " + Parts.title(t)); send(p, n); return; }
        for (ItemStack t : d.give) take(p, t); Extra.settle(p); int left = d.get.getCount(); boolean drop = false; while (left > 0) { ItemStack t = d.get.copy(); t.setCount(Math.min(left, t.getMaxStackSize())); left -= t.getCount(); ItemStack rest = Extra.give(p, t); if (!rest.isEmpty() && !Epoch.raid(p.level())) { rest = Box.stash(p).grid.insert(rest); n.putString("msg", "Не влезло в рюкзак — лежит на складе"); } if (!rest.isEmpty()) { p.drop(rest, false); drop = true; } }
        if (drop) n.putString("msg", "Нет места: вещи под ногами"); if (!n.contains("msg")) n.putString("ok", (d.build ? "Собрано: " : "Обмен: ") + Parts.title(d.get)); p.playNotifySound(SoundEvents.VILLAGER_WORK_CARTOGRAPHER, SoundSource.PLAYERS, .7f, 1); Extra.settle(p); Extra.save(p); send(p, n);
    }
    static void add(ServerPlayer p, String trader) {
        if (!p.hasPermissions(2)) return; CompoundTag n = new CompoundTag(); Deal d = new Deal(); d.trader = trader.isBlank() ? "Бармен" : trader.trim(); for (int i = 0; i < 4; i++) if (!p.getInventory().getItem(i).isEmpty()) d.give.add(p.getInventory().getItem(i).copy()); d.get = p.getInventory().getItem(8).copy();
        if (d.give.isEmpty() || d.get.isEmpty()) n.putString("msg", "Положи в слоты 1–4, что отдать, и в слот 9, что получить"); else { ALL.add(d); rev++; save(); n.putString("ok", "Сделка добавлена"); } send(p, n);
    }
    static void del(ServerPlayer p, int i, int r) { if (!p.hasPermissions(2) || r != rev || i < 0 || i >= ALL.size()) return; ALL.remove(i); rev++; save(); send(p, new CompoundTag()); }
    static void commands(CommandDispatcher<CommandSourceStack> d) {
        d.register(Commands.literal("barter").executes(c -> { open(c.getSource().getPlayerOrException(), ""); return 1; }).then(Commands.literal("for").requires(s -> s.hasPermission(2)).then(Commands.argument("игрок", EntityArgument.player()).executes(c -> { open(EntityArgument.getPlayer(c, "игрок"), ""); return 1; }).then(Commands.argument("торговец", StringArgumentType.greedyString()).executes(c -> { open(EntityArgument.getPlayer(c, "игрок"), StringArgumentType.getString(c, "торговец")); return 1; })))).then(Commands.literal("у").then(Commands.argument("торговец", StringArgumentType.greedyString()).executes(c -> { open(c.getSource().getPlayerOrException(), StringArgumentType.getString(c, "торговец")); return 1; }))));
    }
}
