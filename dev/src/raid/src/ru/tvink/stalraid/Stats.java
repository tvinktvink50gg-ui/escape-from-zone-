package ru.tvink.stalraid;

import com.google.gson.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Container;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.living.*;
import net.minecraftforge.eventbus.api.*;
import net.minecraftforge.fml.loading.FMLPaths;

/** Что было за рейд: убитые, урон, путь, что вынес и сколько это стоит */
public final class Stats {
    final Map<String, Integer> kills = new LinkedHashMap<>(); final Map<String, Integer> had = new HashMap<>(); float dealt, taken; double walked, far; int heads, players; Vec3 last; String by; long byAt;
    Stats(ServerPlayer p) { items(p).forEach(s -> had.merge(key(s), s.getCount(), Integer::sum)); last = null; }
    static Stats of(Entity e) { if (!(e instanceof ServerPlayer p)) return null; Raids.Runner r = Raids.runner(p.getUUID()); return r == null ? null : r.stat; }
    static void damage(LivingDamageEvent e) { Stats a = of(e.getEntity()), b = of(e.getSource().getEntity()); if (a != null) { a.taken += Math.min(e.getAmount(), e.getEntity().getHealth()); if (e.getSource().getEntity() instanceof LivingEntity q && q != e.getEntity()) { a.by = who(q, e.getEntity()); a.byAt = q.level().getGameTime(); } } if (b != null && b != a) b.dealt += Math.min(e.getAmount(), e.getEntity().getHealth()); }
    static void killed(LivingDeathEvent e) { Stats s = of(e.getSource().getEntity()); if (s == null || e.getEntity() == e.getSource().getEntity()) return; if (EntityType.getKey(e.getEntity().getType()).getNamespace().equals("stalmut") && ghost(e.getEntity())) return; s.kills.merge(e.getEntity() instanceof Player ? "Сталкер " + e.getEntity().getName().getString() : EntityType.getKey(e.getEntity().getType()).getNamespace().equals("stalnpc") ? kind(e.getEntity()) : e.getEntity().getType().getDescription().getString(), 1, Integer::sum); if (e.getEntity() instanceof Player) s.players++; s.far = Math.max(s.far, e.getEntity().distanceTo(e.getSource().getEntity())); }
    static String who(LivingEntity q, Entity p) { String s = q.getName().getString(); if (EntityType.getKey(q.getType()).getNamespace().equals("stalnpc")) s += " (" + kind(q).toLowerCase(Locale.ROOT) + ")"; if (!q.getMainHandItem().isEmpty()) s += " · " + q.getMainHandItem().getHoverName().getString(); return s + " · " + (int) q.distanceTo(p) + " м"; }
    static String kind(LivingEntity e) { return switch (e.getPersistentData().getString("raid_kind")) { case "scav" -> "Дикий"; case "raider" -> "Рейдер"; case "boss" -> e.getName().getString(); default -> "НПС"; }; }
    static boolean ghost(Entity e) { try { return (boolean) e.getClass().getMethod("ghost").invoke(e); } catch (ReflectiveOperationException x) { return false; } }
    void move(ServerPlayer p) { Vec3 q = p.position(); if (last != null && last.distanceToSqr(q) < 400) walked += last.distanceTo(q); last = q; }
    /** попадания в голову — из TACZ */
    @SuppressWarnings("unchecked") static void init() { try { Class<Event> c = (Class<Event>) Class.forName("com.tacz.guns.api.event.common.EntityKillByGunEvent"); Method who = c.getMethod("getAttacker"), head = c.getMethod("isHeadShot"); MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, c, e -> { try { Stats s = of((Entity) who.invoke(e)); if (s != null && !((LivingEntity) who.invoke(e)).level().isClientSide && (boolean) head.invoke(e)) s.heads++; } catch (ReflectiveOperationException ignored) { } }); } catch (Throwable ignored) { } }

    static Method extra; static boolean looked;
    /** всё, что на игроке, вместе с рюкзаком stalinv */
    static List<ItemStack> items(Player p) {
        List<ItemStack> l = new ArrayList<>(); var v = p.getInventory(); for (int i = 0; i < v.getContainerSize(); i++) if (!v.getItem(i).isEmpty()) l.add(v.getItem(i)); if (!looked) { looked = true; try { extra = Class.forName("ru.stalker.stalinv.Extra").getMethod("get", Player.class); } catch (Throwable ignored) { } }
        if (extra != null) try { Container c = (Container) extra.invoke(null, p); for (int i = 0; i < c.getContainerSize(); i++) if (!c.getItem(i).isEmpty()) l.add(c.getItem(i)); } catch (ReflectiveOperationException ignored) { } return l;
    }
    static String key(ItemStack s) { String k = BuiltInRegistries.ITEM.getKey(s.getItem()).toString(); if (s.hasTag()) for (String t : new String[]{"GunId", "AmmoId", "AttachmentId", "key"}) if (s.getTag().contains(t)) return k + "|" + s.getTag().getString(t); return k; }

    // ------------------------------------------------------------------ цены: config/stalraid-prices.json, остальное — по виду предмета
    static Map<String, Long> prices;
    public static long price(ItemStack s) {
        if (prices == null) { prices = new HashMap<>(); Path f = FMLPaths.CONFIGDIR.get().resolve("stalraid-prices.json"); try { if (!Files.exists(f)) { JsonObject o = new JsonObject(); o.addProperty("_info", "Цена в рублях за штуку для экрана итогов: ид предмета, для пушек и патронов — их ид (zone:pkp, tacz:545x39)"); String[] d = {"zone:pkp 95000", "zone:as_val 70000", "zone:vss 66000", "zone:svd 60000", "zone:ak12 52000", "zone:scar_l 58000", "zone:an94 48000", "zone:groza 50000", "zone:ak74m 32000", "zone:aks74u 21000", "zone:akm 28000", "zone:saiga 26000", "zone:vityaz 25000", "zone:bizon 19000", "zone:ppsh 15000", "zone:r870 17000", "zone:mossberg 14000", "zone:pm 5000", "zone:tt33 5500", "zone:deagle 24000", "stalarts:bandage 600", "stalarts:medkit 3000", "stalarts:army_medkit 7000", "stalarts:science_medkit 12000", "stalarts:antirad 1800", "tacz:762x54 90", "zone:9x39 130", "tacz:308 95"}; for (String q : d) o.addProperty(q.split(" ")[0], Integer.parseInt(q.split(" ")[1])); Files.writeString(f, new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(o)); } for (var e : JsonParser.parseString(Files.readString(f)).getAsJsonObject().entrySet()) if (e.getValue().getAsJsonPrimitive().isNumber()) prices.put(e.getKey(), e.getValue().getAsLong()); } catch (Exception e) { StalRaid.LOG.error("[рейды] stalraid-prices.json", e); } }
        long m = Cash.of(s); if (m > 0) return m; String id = BuiltInRegistries.ITEM.getKey(s.getItem()).toString(); if (s.hasTag()) for (String t : new String[]{"GunId", "AmmoId", "AttachmentId"}) if (s.getTag().contains(t)) id = s.getTag().getString(t); Long p = prices.get(id); if (p != null) return p; try { return s.getItem().getClass().getField("price").getInt(s.getItem()); } catch (ReflectiveOperationException ignored) { }
        if (s.hasTag() && s.getTag().contains("GunId")) return 26000; if (s.hasTag() && s.getTag().contains("AmmoId")) return 45; if (s.hasTag() && s.getTag().contains("AttachmentId")) return 9000; return id.startsWith("stalmil:") ? 28000 : id.startsWith("stalarts:") ? 9000 : id.startsWith("stalkercubedr:") ? 700 : 100;
    }

    CompoundTag finish(ServerPlayer p, Raids.Session s, String how, DamageSource src) {
        CompoundTag t = new CompoundTag(); t.putString("how", how); t.putString("loc", s.loc.name); t.putBoolean("pvp", s.pvp); t.putInt("sec", (p.server.getTickCount() - s.start) / 20); t.putFloat("dealt", dealt); t.putFloat("taken", taken); t.putInt("walk", (int) walked); t.putInt("far", (int) far); t.putInt("heads", heads); ListTag k = new ListTag(); int all = 0; for (var e : kills.entrySet()) { CompoundTag c = new CompoundTag(); c.putString("n", e.getKey()); c.putInt("c", e.getValue()); k.add(c); all += e.getValue(); } t.put("kills", k); t.putInt("all", all);
        if (src != null) { String m = src.getMsgId(); t.putString("by", src.getEntity() instanceof LivingEntity q && q != p ? who(q, p) : s.blowT >= Events.WARN && Events.exposure(p.serverLevel(), p) > 0 ? "выброс" : by != null && p.level().getGameTime() - byAt < 2400 ? by : m.contains("out") ? "граница локации" : m.contains("fall") ? "падение" : m.contains("magic") ? "Зона" : "ранения"); }
        Map<String, ItemStack> kind = new LinkedHashMap<>(); Map<String, Integer> now = new HashMap<>(); for (ItemStack q : items(p)) { kind.putIfAbsent(key(q), q); now.merge(key(q), q.getCount(), Integer::sum); } List<CompoundTag> got = new ArrayList<>(); long sum = 0; for (var e : now.entrySet()) { int n = e.getValue() - had.getOrDefault(e.getKey(), 0); if (n <= 0) continue; ItemStack q = kind.get(e.getKey()); long v = price(q) * n; sum += v; CompoundTag c = new CompoundTag(); c.put("i", q.copyWithCount(1).save(new CompoundTag())); c.putInt("n", n); c.putLong("v", v); got.add(c); } got.sort((a, b) -> Long.compare(b.getLong("v"), a.getLong("v"))); ListTag l = new ListTag(); for (int i = 0; i < got.size() && i < 60; i++) l.add(got.get(i)); t.put("got", l); t.putLong("sum", sum); boolean out = how.equals("out");
        CompoundTag me = p.getPersistentData().getCompound("stalraid_stat"); me.putInt("raids", me.getInt("raids") + 1); if (out) { me.putInt("out", me.getInt("out") + 1); me.putInt("row", me.getInt("row") + 1); me.putLong("money", me.getLong("money") + sum); if (sum > me.getLong("best")) { me.putLong("best", sum); t.putBoolean("record", true); } } else me.putInt("row", 0); me.putInt("kills", me.getInt("kills") + all); p.getPersistentData().put("stalraid_stat", me); t.put("me", me.copy()); return t;
    }
}
