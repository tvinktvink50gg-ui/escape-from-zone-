package ru.tvink.stalbase;

import com.google.gson.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.*;
import net.minecraft.world.item.*;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraftforge.fml.loading.FMLPaths;
import ru.stalker.stalinv.*;
import ru.tvink.stalraid.Stats;

/** Торговля за деньги: config/stalbase-shops.json. Деньги и товар берутся из рюкзака, сумки, быстрых ячеек и личного склада. */
final class Shop {
    record Good(ItemStack item, long price, int lvl) { }
    static final class Trader { String id, name, barter = ""; boolean heal; final Map<String, Double> rate = new LinkedHashMap<>(); final List<Good> goods = new ArrayList<>(); }
    static final Map<String, Trader> ALL = new LinkedHashMap<>(); static long[] LVL = {0, 100_000, 400_000}; static final Map<String, Long> CHEAP = new HashMap<>();
    static final Set<String> BEAST = Set.of("boar_hoof", "dog_tail", "chimera_claw", "pseudodog_hide", "snork_foot", "tentacles", "eye_jar", "brain_jar");
    /** ид|бартер|лечит; что и почём скупает; товары «предмет цена [уровень]» */
    static final String[][] DEF = {
        {"supply", "", "", "gun=.45 ammo=.4 armor=.42 attach=.4",
            "gun:zone:pm 6500", "gun:zone:aks74u 27000", "gun:zone:mossberg 19000", "gun:zone:vityaz 33000", "gun:zone:akm 37000", "gun:zone:ak74m 42000 2", "gun:zone:saiga 34000 2", "gun:zone:svd 82000 2", "gun:zone:an94 64000 3", "gun:zone:groza 68000 3", "gun:zone:pkp 125000 3",
            "ammo:tacz:9mm:60 2400", "ammo:tacz:545x39:60 3900", "ammo:tacz:762x39:60 4200", "ammo:tacz:12g:20 1700", "ammo:tacz:45acp:60 2800", "ammo:tacz:556x45:60 4500 2", "ammo:tacz:762x54:40 5200 2", "ammo:zone:9x39:40 7600 3", "stalnpc:flashbang 3200", "stalnpc:smoke 1800",
            "stalarmor:kora_black 14000", "stalarmor:slim_olive 26000", "stalarmor:plate_olive 48000 2", "stalarmor:storm_green 92000 3", "stalarmor:stone_olive 150000 3", "stalarmor:steel 9000", "stalarmor:ratnik 24000 2", "stalarmor:fast 31000 2", "stalarmor:heavy 64000 3", "stalarmor:belt_olive 5500", "stalarmor:chest_khaki 12000", "stalarmor:mod_coyote 26000 2", "stalarmor:bag_sidor 6000", "stalarmor:bag_tour 17000", "stalarmor:bag_raid 38000 2", "stalarmor:bag_trek 72000 3"},
        {"mechanic", "Механик", "", "gun=.5 attach=.5 loot=.45 armor=.3",
            "stalkercubedr:smallrepairkit 4500", "stalkercubedr:mediumrepairkit 12000 2", "stalloot:gun_oil 2600", "stalloot:bolts 1800", "stalloot:duct_tape 1500", "stalloot:wrench 2800", "stalloot:pliers 2400", "stalloot:gunpowder 4800 2", "stalloot:circuit 7200 2", "attach:zone:okp7 14000", "attach:zone:pso1 26000 2", "attach:zone:akm_rail 5000", "attach:zone:sup_ak 32000 2", "attach:zone:kobra 12000", "attach:zone:dtk_ak 11000", "attach:zone:grip_vert 7000", "attach:zone:light_mini 8000", "attach:zone:holo 21000 2", "attach:zone:sniper 46000 3"},
        {"fence", "", "", "gun=.3 ammo=.25 armor=.28 attach=.28 med=.3 art=.35 food=.3 beast=.35 loot=.38 other=.3",
            "stalloot:matches 700", "stalloot:cigarettes 1400", "stalloot:krona 1300", "stalloot:spirit 2600", "stalloot:thermos 4200", "stalloot:canister 3600", "stalarmor:bag_sidor_grey 5400", "stalarmor:baff 1500", "stalarmor:hustka_black 2200", "stalarmor:ushanka 3400", "gun:zone:tt33 6200", "gun:zone:ppsh 21000 2", "stalloot:car_battery 16000 2"},
        {"medic", "", "heal", "med=.5",
            "stalarts:bandage 800", "stalarts:medkit 3800", "stalarts:army_medkit 8800", "stalarts:science_medkit 15500 2", "stalarts:antirad 2400", "stalarts:antidote 2600", "stalarts:psy_block 4200", "stalkercubedr:barvinok 3000"},
        {"scientist", "Учёный", "", "art=.6 beast=.5 med=.35",
            "stalarmor:gp5 4200", "stalarmor:pmk 9800", "stalarmor:resp 2600", "stalarmor:filter 2200", "stalarts:antirad 2100", "stalarts:psy_block 3800", "stalarts:science_medkit 14500 2", "stalmil:ssp_green 78000 2", "stalmil:ssp_orange 92000 3"},
        {"hunter", "Охотник", "", "beast=.65 gun=.35 food=.4",
            "gun:zone:mossberg 17500", "gun:zone:r870 21500", "gun:zone:nagant 7800", "ammo:tacz:12g:20 1500", "ammo:tacz:762x54:20 2500", "stalkercubedr:knife 3600", "stalmil:loner_3 24000", "stalmil:loner_5 41000 2", "stalkercubedr:dryfood 900"},
        {"barman", "Бармен", "", "food=.5 loot=.42",
            "stalkercubedr:bread 350", "stalkercubedr:dryfood 800", "stalkercubedr:tea 250", "stalkercubedr:beer 600", "stalkercubedr:nonstop 900", "stalkercubedr:chocolatebar_1 450", "stalloot:cigarettes 1200"}};

    static Path file() { return FMLPaths.CONFIGDIR.get().resolve("stalbase-shops.json"); }
    /** «gun:zone:pm», «ammo:tacz:9mm:60», «attach:zone:okp7», «stalloot:bolts 3» — короткая запись предмета */
    static ItemStack item(String s) {
        int n = 1; String[] q = s.split(" "); s = q[0]; if (q.length > 1) n = Integer.parseInt(q[1]); ItemStack t;
        if (s.startsWith("gun:")) { t = People.gun(s.substring(4)); if (!t.isEmpty()) { t.getTag().putInt("GunCurrentAmmoCount", 0); t.getTag().remove("HasBulletInBarrel"); } return t; }
        if (s.startsWith("ammo:") || s.startsWith("attach:")) { boolean a = s.startsWith("ammo:"); String[] p = s.split(":"); t = new ItemStack(BuiltInRegistries.ITEM.get(new ResourceLocation("tacz", a ? "ammo" : "attachment")), p.length > 3 ? Integer.parseInt(p[3]) : 1); if (!t.isEmpty()) t.getOrCreateTag().putString(a ? "AmmoId" : "AttachmentId", p[1] + ":" + p[2]); return t; }
        ResourceLocation id = ResourceLocation.tryParse(s); return id == null || !BuiltInRegistries.ITEM.containsKey(id) ? ItemStack.EMPTY : new ItemStack(BuiltInRegistries.ITEM.get(id), n);
    }
    static void load() {
        try {
            Path f = file(); if (!Files.exists(f)) { JsonObject o = new JsonObject(); o.addProperty("_info", "Торговцы базы. goods: предмет и цена за строку (gun:<пушка>, ammo:<патрон>:<сколько>, attach:<обвес>, <ид> <сколько>), lvl — уровень доверия 1…3. buys — доля цены, которую торговец даёт за вид вещи: gun, ammo, attach, armor, med, art (артефакты), food, beast (части мутантов), loot (добыча), other. levels — на сколько наторговать до уровня. Цены вещей — config/stalraid-prices.json"); JsonArray lv = new JsonArray(); for (long v : LVL) lv.add(v); o.add("levels", lv); JsonObject tr = new JsonObject();
                for (String[] d : DEF) { JsonObject t = new JsonObject(); if (!d[1].isEmpty()) t.addProperty("barter", d[1]); if (!d[2].isEmpty()) t.addProperty("heal", true); JsonObject b = new JsonObject(); for (String q : d[3].split(" ")) b.addProperty(q.split("=")[0], Double.parseDouble(q.split("=")[1])); t.add("buys", b); JsonArray g = new JsonArray(); for (int i = 4; i < d.length; i++) { String[] q = d[i].split(" "); JsonObject e = new JsonObject(); e.addProperty("item", q[0]); e.addProperty("price", Long.parseLong(q[1])); if (q.length > 2) e.addProperty("lvl", Integer.parseInt(q[2])); g.add(e); } t.add("goods", g); tr.add(d[0], t); } o.add("traders", tr); Files.writeString(f, new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(o)); }
            JsonObject o = JsonParser.parseString(Files.readString(f)).getAsJsonObject(); ALL.clear(); CHEAP.clear(); JsonArray lv = o.getAsJsonArray("levels"); LVL = new long[lv.size()]; for (int i = 0; i < LVL.length; i++) LVL[i] = lv.get(i).getAsLong(); List<String> bad = new ArrayList<>();
            for (var e : o.getAsJsonObject("traders").entrySet()) { JsonObject j = e.getValue().getAsJsonObject(); Trader t = new Trader(); t.id = e.getKey(); t.barter = Plan.str(j, "barter"); t.heal = j.has("heal") && j.get("heal").getAsBoolean(); for (var b : j.getAsJsonObject("buys").entrySet()) t.rate.put(b.getKey(), b.getValue().getAsDouble());
                for (JsonElement q : j.getAsJsonArray("goods")) { JsonObject g = q.getAsJsonObject(); String s = g.get("item").getAsString(); ItemStack i = item(s); if (i.isEmpty() || !known(i)) { bad.add(s); continue; } long p = g.get("price").getAsLong(); t.goods.add(new Good(i, p, g.has("lvl") ? g.get("lvl").getAsInt() : 1)); CHEAP.merge(key(i), p / i.getCount(), Math::min); } ALL.put(t.id, t); }
            StalBase.LOG.info("[база] торговцев {}, товаров {}{}", ALL.size(), ALL.values().stream().mapToInt(t -> t.goods.size()).sum(), bad.isEmpty() ? "" : ", нет в игре: " + bad);
        } catch (Exception e) { StalBase.LOG.error("[база] stalbase-shops.json", e); }
    }
    /** есть ли в паках TACZ такая пушка, патрон, обвес */
    private static boolean known(ItemStack t) {
        if (!t.hasTag()) return true; for (String[] k : new String[][]{{"GunId", "getCommonGunIndex"}, {"AmmoId", "getCommonAmmoIndex"}, {"AttachmentId", "getCommonAttachmentIndex"}}) if (t.getTag().contains(k[0])) try { return ((Optional<?>) Class.forName("com.tacz.guns.api.TimelessAPI").getMethod(k[1], ResourceLocation.class).invoke(null, new ResourceLocation(t.getTag().getString(k[0])))).isPresent(); } catch (Throwable e) { return true; } return true;
    }
    static String key(ItemStack t) { String id = BuiltInRegistries.ITEM.getKey(t.getItem()).toString(); if (t.hasTag()) for (String k : new String[]{"GunId", "AmmoId", "AttachmentId"}) if (t.getTag().contains(k)) return t.getTag().getString(k); return id; }
    static String kind(ItemStack t) {
        if (t.hasTag()) { if (t.getTag().contains("GunId")) return "gun"; if (t.getTag().contains("AmmoId")) return "ammo"; if (t.getTag().contains("AttachmentId")) return "attach"; } ResourceLocation id = BuiltInRegistries.ITEM.getKey(t.getItem()); String n = id.getNamespace(), p = id.getPath(); if (t.isEdible() || p.matches("bread|dryfood|tea|beer|nonstop|chocolatebar.*|sausage.*|canned.*|vodka|water.*")) return "food";
        return switch (n) { case "stalarmor", "stalmil", "stalzone", "stalsuits" -> p.equals("filter") ? "med" : "armor"; case "stalarts" -> p.matches(".*medkit|bandage|anti.*|psy_block|.*splint.*|.*painkill.*") ? "med" : "art"; case "stalloot" -> BEAST.contains(p) ? "beast" : p.startsWith("key") ? "none" : p.startsWith("gun") || p.startsWith("part") ? "gun" : "loot"; case "stalkercubedr" -> p.matches("barvinok|.*medkit.*|bandage.*") ? "med" : p.startsWith("keycard") ? "none" : "other"; default -> "other"; };
    }
    /** сколько торговец даст за одну штуку; 0 — не берёт */
    static long offer(Trader t, ItemStack s) {
        if (s.isEmpty() || Money.of(s) > 0 || Sizes.key(s)) return 0; String k = kind(s); Double r = t.rate.get(k); if (r == null) return 0; long v = Stats.price(s); Long c = CHEAP.get(key(s)); double p = v * r; if (c != null) p = Math.min(p, c * Math.min(r, .5)); if (s.isDamageableItem()) p *= .3 + .7 * (1 - s.getDamageValue() / (double) s.getMaxDamage()); return p >= 100 ? Math.round(p / 10) * 10 : Math.max(1, (long) p);
    }

    // ------------------------------------------------------------------ кошелёк
    static List<Grid> grids(ServerPlayer p) { return List.of(Extra.grids(p).bag(), Extra.grids(p).pouch(), Box.stash(p).grid); }
    static long money(ServerPlayer p) { long n = 0; for (Grid g : grids(p)) for (int s = 0; s < g.size(); s++) n += Money.of(g.get(s)); for (int i = 0; i < 9; i++) n += Money.of(p.getInventory().getItem(i)); return n; }
    /** цена одной купюры: Money.of считает всю стопку */
    static long note(ItemStack t) { return t.isEmpty() ? 0 : Money.of(t) / t.getCount(); }
    private record Cash(Grid g, int s, long v) { }
    static boolean pay(ServerPlayer p, long sum) {
        if (money(p) < sum) return false; List<Cash> l = new ArrayList<>(); for (Grid g : grids(p)) for (int s = 0; s < g.size(); s++) if (Money.of(g.get(s)) > 0) l.add(new Cash(g, s, note(g.get(s)))); for (int i = 0; i < 9; i++) if (Money.of(p.getInventory().getItem(i)) > 0) l.add(new Cash(null, i, note(p.getInventory().getItem(i)))); l.sort(Comparator.comparingLong(Cash::v)); long left = sum;
        for (Cash c : l) { int have = c.g == null ? p.getInventory().getItem(c.s).getCount() : c.g.get(c.s).getCount(), n = (int) Math.min(have, (left + c.v - 1) / c.v); if (n <= 0) break; if (c.g == null) p.getInventory().getItem(c.s).shrink(n); else c.g.take(c.s, n); left -= n * c.v; if (left <= 0) break; } if (left < 0) cash(p, -left); return true;
    }
    static void cash(ServerPlayer p, long sum) { List<Map.Entry<String, Long>> v = new ArrayList<>(Money.VALUES.entrySet()); v.sort((a, b) -> Long.compare(b.getValue(), a.getValue())); for (var e : v) { Item it = BuiltInRegistries.ITEM.get(new ResourceLocation(e.getKey())); if (it == Items.AIR || e.getValue() <= 0) continue; while (sum >= e.getValue()) { int c = (int) Math.min(sum / e.getValue(), it.getMaxStackSize()); sum -= c * e.getValue(); give(p, new ItemStack(it, c)); } } }
    /** в рюкзак, не влезло — на личный склад, и там нет места — под ноги; 0, 1, 2 */
    static int give(ServerPlayer p, ItemStack all) {
        int r = 0, left = all.getCount(); while (left > 0) { ItemStack t = all.copyWithCount(Math.min(left, all.getMaxStackSize())); left -= t.getCount(); ItemStack rest = Extra.give(p, t); if (!rest.isEmpty()) { rest = Box.stash(p).grid.insert(rest); r = Math.max(r, 1); } if (!rest.isEmpty()) { p.drop(rest, false); r = 2; } } return r;
    }

    // ------------------------------------------------------------------ доверие: сколько наторговал
    static final class Trust extends SavedData {
        final Map<String, Long> m = new HashMap<>(); static Trust read(CompoundTag t) { Trust s = new Trust(); for (String k : t.getAllKeys()) s.m.put(k, t.getLong(k)); return s; } @Override public CompoundTag save(CompoundTag t) { m.forEach(t::putLong); return t; }
        static Trust of(ServerPlayer p) { return p.server.overworld().getDataStorage().computeIfAbsent(Trust::read, Trust::new, "stalbase_trust"); } static String k(ServerPlayer p, String t) { return p.getUUID() + "/" + t; } static long get(ServerPlayer p, String t) { return of(p).m.getOrDefault(k(p, t), 0L); } static void add(ServerPlayer p, String t, long v) { Trust s = of(p); s.m.merge(k(p, t), v, Long::sum); s.setDirty(); }
    }
    static int level(long v) { int l = 1; for (int i = 1; i < LVL.length; i++) if (v >= LVL[i]) l = i + 1; return l; }

    // ------------------------------------------------------------------ окно
    static long healPrice(ServerPlayer p) { long bad = p.getActiveEffects().stream().filter(e -> e.getEffect().getCategory() == MobEffectCategory.HARMFUL).count(); double miss = p.getMaxHealth() - p.getHealth(); return miss < .5 && bad == 0 ? 0 : Math.round((400 + miss * 120 + bad * 500) / 50) * 50; }
    static CompoundTag stack(ItemStack t) { CompoundTag c = t.copyWithCount(1).save(new CompoundTag()); c.putInt("n", t.getCount()); return c; }
    static void send(ServerPlayer p, String id, boolean open, String msg, boolean good) {
        Trader t = ALL.get(id); Plan.Man m = Plan.man(id); if (t == null || m == null) return; Extra.settle(p); CompoundTag n = new CompoundTag(); n.putString("id", id); n.putString("name", m.name()); n.putString("role", m.role()); n.putBoolean("open", open); if (open) n.putString("say", Talk.say(id, p.getRandom())); if (!msg.isEmpty()) { n.putString("msg", msg); n.putBoolean("good", good); }
        long v = Trust.get(p, id); int l = level(v); n.putLong("trust", v); n.putInt("lvl", l); n.putLongArray("lv", LVL); n.putLong("money", money(p)); n.putString("barter", t.barter); n.putBoolean("heals", t.heal); if (t.heal) { n.putLong("heal", healPrice(p)); n.putFloat("hp", p.getHealth()); n.putFloat("max", p.getMaxHealth()); }
        ListTag g = new ListTag(); for (Good q : t.goods) { CompoundTag c = stack(q.item); c.putLong("p", q.price); c.putInt("l", q.lvl); g.add(c); } n.put("goods", g); ListTag s = new ListTag(); List<Grid> gr = grids(p); for (int a = 0; a < gr.size(); a++) for (int i = 0; i < gr.get(a).size() && s.size() < 300; i++) { ItemStack q = gr.get(a).get(i); long o = offer(t, q); if (o <= 0) continue; CompoundTag c = stack(q); c.putLong("p", o); c.putInt("g", a); c.putInt("s", i); s.add(c); } n.put("sell", s); Net.to(p, "shop", n);
    }
    static void buy(ServerPlayer p, String id, int i, int n) {
        Trader t = ALL.get(id); if (t == null || i < 0 || i >= t.goods.size()) return; n = Math.max(1, Math.min(10, n)); Good g = t.goods.get(i); if (level(Trust.get(p, id)) < g.lvl) { send(p, id, false, "Тебе пока не продам", false); return; } if (!pay(p, g.price * n)) { send(p, id, false, "Не хватает денег", false); return; }
        int r = 0; for (int k = 0; k < n; k++) r = Math.max(r, give(p, g.item)); Trust.add(p, id, g.price * n); done(p, id, r == 0 ? "Куплено: " + name(g.item) : r == 1 ? "Не влезло в рюкзак — лежит в камере хранения" : "Нет места: вещи под ногами");
    }
    static void sell(ServerPlayer p, String id, int[] what) {
        Trader t = ALL.get(id); if (t == null) return; List<Grid> gr = grids(p); long sum = 0; int cnt = 0; for (int k = 0; k + 1 < what.length; k += 2) { int a = what[k], s = what[k + 1]; if (a < 0 || a >= gr.size() || s < 0 || s >= gr.get(a).size()) continue; ItemStack q = gr.get(a).get(s); long o = offer(t, q); if (o <= 0) continue; sum += o * q.getCount(); cnt++; gr.get(a).take(s, q.getCount()); } if (sum <= 0) { send(p, id, false, "", false); return; } cash(p, sum); Trust.add(p, id, sum); done(p, id, "Продано за " + Money.fmt(sum).replace("₽", "").trim() + " руб.");
    }
    static void heal(ServerPlayer p, String id) { Trader t = ALL.get(id); if (t == null || !t.heal) return; long c = healPrice(p); if (c == 0) { send(p, id, false, "Ты здоров. Иди работай", true); return; } if (!pay(p, c)) { send(p, id, false, "Не хватает денег", false); return; } p.setHealth(p.getMaxHealth()); for (MobEffectInstance e : List.copyOf(p.getActiveEffects())) if (e.getEffect().getCategory() == MobEffectCategory.HARMFUL) p.removeEffect(e.getEffect()); done(p, id, "Как новенький"); }
    static String name(ItemStack t) { return t.getHoverName().getString(); }
    private static void done(ServerPlayer p, String id, String msg) { p.playNotifySound(net.minecraft.sounds.SoundEvents.VILLAGER_WORK_CARTOGRAPHER, net.minecraft.sounds.SoundSource.PLAYERS, .7f, 1); Extra.settle(p); Extra.save(p); send(p, id, false, msg, true); }
}
