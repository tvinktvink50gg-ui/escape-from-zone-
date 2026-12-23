package ru.tvink.stalraid;

import java.lang.reflect.Method;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.*;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraftforge.event.entity.living.LivingDropsEvent;

/** Враги в рейде: мутанты (stalmut) и НПС (stalnpc). Точка срабатывает один раз за рейд, когда игроки подходят ближе 80 блоков */
public final class Foes {
    /** ид, название, сколько по умолчанию, с какой сложности встречается сам */
    public static final String[][] WHAT = {{"any", "Кто угодно", "3", "9"}, {"rat", "Крысы", "7", "1"}, {"blind_dog", "Слепые псы", "4", "1"}, {"flesh", "Плоти", "2", "1"}, {"boar", "Кабаны", "2", "1"}, {"deer", "Олени-мутанты", "2", "1"}, {"wolf", "Пси-волк", "1", "2"}, {"snork", "Снорки", "2", "2"}, {"bloodsucker", "Кровосос", "1", "3"}, {"controller", "Контролёр", "1", "3"}, {"chimera", "Химера", "1", "4"}, {"pseudogiant", "Псевдогигант", "1", "4"}, {"npc:scav", "Дикие", "3", "1"}, {"npc:raider", "Рейдеры", "4", "3"}, {"npc:sniper", "Снайпер", "1", "3"}, {"npc:boss", "Босс с охраной", "4", "3"}};
    public static String title(String id) { for (String[] w : WHAT) if (w[0].equals(id)) return w[1]; return null; } static int count(String id) { for (String[] w : WHAT) if (w[0].equals(id)) return Integer.parseInt(w[2]); return 1; }
    static String random(int diff, RandomSource r) { List<String> l = new ArrayList<>(); for (String[] w : WHAT) { int d = Integer.parseInt(w[3]); if (d <= diff && !w[0].startsWith("npc")) for (int i = 0; i < 5 - Math.min(4, d); i++) l.add(w[0]); } return l.get(r.nextInt(l.size())); }

    static void tick(MinecraftServer srv, Raids.Session s, ServerLevel w) {
        if (srv.getTickCount() % 20 != 7) return; List<ServerPlayer> ps = players(srv, s, w); if (ps.isEmpty()) return;
        for (RaidData.Pt f : s.loc.foes) { if (s.done.contains(f)) continue; double d = 1e9; for (ServerPlayer p : ps) d = Math.min(d, Math.hypot(p.getX() - f.p.getX(), p.getZ() - f.p.getZ())); if (d > 80 || !w.isLoaded(f.p)) continue; s.done.add(f); if (w.random.nextInt(100) < f.chance) spawn(w, s, f.what, f.p, f.n, f.r, ps); }
        if (s.loc.wander && srv.getTickCount() > s.wanderAt) { s.wanderAt = srv.getTickCount() + 20 * (240 + w.random.nextInt(200)); if (alive(w, s) < 26) near(w, s, ps, random(s.loc.diff, w.random), 45, 70); }
    }
    static List<ServerPlayer> players(MinecraftServer srv, Raids.Session s, ServerLevel w) { List<ServerPlayer> l = new ArrayList<>(); for (UUID u : s.run.keySet()) { ServerPlayer p = srv.getPlayerList().getPlayer(u); if (p != null && p.level() == w && p.isAlive()) l.add(p); } return l; }
    static String tag(Raids.Session s) { return "stalraid_" + s.id; }
    static int alive(ServerLevel w, Raids.Session s) { int n = 0; String t = tag(s); for (Entity e : w.getAllEntities()) if (e.getTags().contains(t) && e.isAlive()) n++; return n; }
    /** группа бродит недалеко от кого-нибудь из игроков, но не на виду */
    static boolean near(ServerLevel w, Raids.Session s, List<ServerPlayer> ps, String what, int min, int max) { ServerPlayer p = ps.get(w.random.nextInt(ps.size())); for (int i = 0; i < 14; i++) { double a = w.random.nextDouble() * 6.28, d = min + w.random.nextInt(max - min); int x = (int) (p.getX() + Math.cos(a) * d), z = (int) (p.getZ() + Math.sin(a) * d); if (!s.loc.inside(x, z, -4) || !w.isLoaded(new BlockPos(x, 64, z))) continue; BlockPos b = w.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, new BlockPos(x, 0, z)); if (!w.getFluidState(b.below()).isEmpty()) continue; boolean seen = false; for (ServerPlayer q : ps) seen |= q.distanceToSqr(b.getCenter()) < min * min * .7; if (seen) continue; spawn(w, s, what, b, count(what), 5, ps); return true; } return false; }

    static void spawn(ServerLevel w, Raids.Session s, String what, BlockPos at, int n, int rad, List<ServerPlayer> ps) {
        if (what.equals("any")) { what = random(s.loc.diff, w.random); n = count(what); } String squad = "raid" + Long.toString(w.random.nextLong() & 0xffffff, 36); int made = 0;
        for (int i = 0; i < n; i++) { BlockPos b = place(w, at, rad, ps); if (b == null) continue; Entity e = what.startsWith("npc:") ? npc(w, what.substring(4), squad, i, b) : BuiltInRegistries.ENTITY_TYPE.getOptional(new ResourceLocation("stalmut", what)).map(t -> t.create(w)).orElse(null); if (e == null) { StalRaid.LOG.warn("[рейды] нет такого врага: {}", what); return; } e.moveTo(b.getX() + .5, b.getY(), b.getZ() + .5, w.random.nextFloat() * 360, 0); e.addTag("stalraid_foe"); e.addTag(tag(s)); if (e instanceof Mob m) { m.setPersistenceRequired(); m.yBodyRot = m.yHeadRot = m.getYRot(); } w.addFreshEntity(e); made++; } StalRaid.LOG.info("[рейды] {}: {} × {} у {}", s.loc.name, title(what), made, at.toShortString());
    }
    static BlockPos place(ServerLevel w, BlockPos c, int r, List<ServerPlayer> ps) {
        for (int i = 0; i < 24; i++) { int x = c.getX() + (r <= 0 ? 0 : w.random.nextInt(r * 2 + 1) - r), z = c.getZ() + (r <= 0 ? 0 : w.random.nextInt(r * 2 + 1) - r); for (int dy = 0; dy < 10; dy++) for (int sg : new int[]{1, -1}) { BlockPos b = new BlockPos(x, c.getY() + dy * sg, z); if (Raids.free(w, b) && Raids.free(w, b.above()) && w.getBlockState(b.below()).isFaceSturdy(w, b.below(), net.minecraft.core.Direction.UP)) { boolean close = false; for (ServerPlayer p : ps) close |= p.distanceToSqr(b.getCenter()) < 16 * 16; if (!close || i > 18) return b; dy = 99; break; } } } return null;
    }
    static void clear(ServerLevel w, Raids.Session s) { List<Entity> l = new ArrayList<>(); String t = tag(s); for (Entity e : w.getAllEntities()) if (e.getTags().contains(t) || e.getTags().contains("stalraid_foe") && !e.isAlive()) l.add(e); l.forEach(Entity::discard); }

    // ------------------------------------------------------------------ НПС
    static final String[] G_SCAV = {"aks74u", "ppsh", "mossberg", "akm", "bizon", "r870", "pm", "vityaz"}, G_RAID = {"ak74m", "as_val", "saiga", "vityaz", "svd", "ak74m", "groza", "an94"}, G_SNIPER = {"svd", "vss"}, G_BOSS = {"pkp", "as_val", "ak12", "scar_l"};
    static final String[] N1 = {"Витёк", "Косой", "Лом", "Шнырь", "Гвоздь", "Борода", "Тихий", "Рыжий", "Сиплый", "Кабан", "Дед", "Фикса", "Чиж", "Батон", "Ржавый", "Моль"}, N2 = {"Барс", "Гром", "Север", "Клин", "Факир", "Сокол", "Утёс", "Метель", "Скат", "Ворон"}, NB = {"Полковник Сыч", "Мясник", "Хозяин", "Кардинал"};
    static String pick(String[] a, RandomSource r) { return a[r.nextInt(a.length)]; }
    static Entity npc(ServerLevel w, String kind, String squad, int i, BlockPos b) {
        EntityType<?> t = BuiltInRegistries.ENTITY_TYPE.getOptional(new ResourceLocation("stalnpc", "npc")).orElse(null); if (t == null || !(t.create(w) instanceof LivingEntity e)) return null; RandomSource r = w.random; boolean boss = kind.equals("boss") && i == 0, scav = kind.equals("scav"); String name = boss ? pick(NB, r) : scav ? pick(N1, r) : pick(N2, r); CompoundTag n = new CompoundTag(); e.saveWithoutId(n);
        n.putString("NpcSkin", scav ? "bandit" : boss ? "military" : "merc"); n.putBoolean("NpcSlim", false); n.putByte("NpcMode", (byte) 2); n.putBoolean("NpcStationary", kind.equals("sniper")); n.putString("NpcFaction", scav ? "Дикие" : "Рейдеры"); n.putString("NpcSquad", squad); n.putBoolean("NpcLeader", i == 0); n.putString("CustomName", Component.Serializer.toJson(Component.literal(name))); e.load(n);
        double hp = boss ? 70 : scav ? 20 : 32; if (e.getAttribute(Attributes.MAX_HEALTH) != null) e.getAttribute(Attributes.MAX_HEALTH).setBaseValue(hp); if (e.getAttribute(Attributes.ARMOR) != null) e.getAttribute(Attributes.ARMOR).setBaseValue(boss ? 14 : scav ? 3 : 9); e.setHealth((float) hp); e.getPersistentData().putString("stal_rank", boss ? "BOSS" : scav ? "SCAV" : kind.equals("sniper") ? "RAIDER" : r.nextInt(3) == 0 ? "FIGHTER" : "RAIDER"); e.getPersistentData().putString("raid_kind", boss ? "boss" : scav ? "scav" : "raider");
        e.setItemSlot(EquipmentSlot.MAINHAND, gun(boss ? pick(G_BOSS, r) : scav ? pick(G_SCAV, r) : kind.equals("sniper") ? pick(G_SNIPER, r) : pick(G_RAID, r))); String suit = "stalmil:" + (boss ? pick(new String[]{"heavy_1", "bastion", "karkas"}, r) : scav ? "bandit_" + (1 + r.nextInt(6)) : pick(new String[]{"merc_1", "merc_3", "merc_4", "taran", "heavy_green", "loner_6"}, r)); Item it = BuiltInRegistries.ITEM.get(new ResourceLocation(suit)); if (it instanceof Equipable q) e.setItemSlot(q.getEquipmentSlot(), new ItemStack(it)); return e;
    }
    static ItemStack gun(String id) { Item it = BuiltInRegistries.ITEM.get(new ResourceLocation("tacz", "modern_kinetic_gun")); if (it == Items.AIR) return ItemStack.EMPTY; ItemStack s = new ItemStack(it); CompoundTag t = s.getOrCreateTag(); t.putString("GunId", "zone:" + id); t.putString("GunFireMode", id.matches("svd|vss|mossberg|r870|saiga|pm") ? "SEMI" : "AUTO"); t.putInt("GunCurrentAmmoCount", 0); t.putBoolean("HasBulletInBarrel", true); return s; }
    static Method roll; static boolean looked;
    static ItemStack loot(String cat, RandomSource r) { if (!looked) { looked = true; try { roll = Class.forName("ru.tvink.stalloot.Tables").getMethod("roll", String.class, RandomSource.class); } catch (Throwable e) { StalRaid.LOG.info("[рейды] без stalloot: карманы у НПС пустые"); } } try { return roll == null ? ItemStack.EMPTY : (ItemStack) roll.invoke(null, cat, r); } catch (ReflectiveOperationException e) { return ItemStack.EMPTY; } }
    /** с убитого НПС: его пушка, карманы, патроны, иногда броня */
    static void drops(LivingDropsEvent e) {
        LivingEntity m = e.getEntity(); String k = m.getPersistentData().getString("raid_kind"); if (k.isEmpty() || m.level().isClientSide) return; RandomSource r = m.getRandom(); List<ItemStack> l = new ArrayList<>(); if (!m.getMainHandItem().isEmpty()) l.add(m.getMainHandItem().copy()); int pockets = k.equals("boss") ? 5 : k.equals("raider") ? 3 : 2; for (int i = 0; i < pockets; i++) l.add(loot(new String[]{"pockets", "ammo", "med", "food", "pockets"}[r.nextInt(5)], r)); l.add(loot("ammo", r)); if (k.equals("boss")) { l.add(loot("gold", r)); l.add(loot("vault", r)); l.add(loot("gold", r)); } if (r.nextInt(100) < (k.equals("boss") ? 70 : 18)) for (EquipmentSlot s : EquipmentSlot.values()) if (s.isArmor() && !m.getItemBySlot(s).isEmpty()) l.add(m.getItemBySlot(s).copy());
        for (ItemStack s : l) if (!s.isEmpty()) e.getDrops().add(new ItemEntity(m.level(), m.getX(), m.getY() + .3, m.getZ(), s));
    }

    // ------------------------------------------------------------------ расстановка сама
    static int auto(MinecraftServer s) { RaidData d = RaidData.get(s); int n = 0; for (RaidData.Loc l : d.locs.values()) if (l.hasArea()) n += auto(s.overworld(), l); d.setDirty(); Actions.sendAll(s); return n; }
    /** по площади: точка на каждые ~110×110 блоков, сильные — ближе к середине, НПС — у построек */
    static int auto(ServerLevel w, RaidData.Loc l) {
        l.foes.clear(); int step = 105, k = 0; RandomSource r = RandomSource.create(l.id.hashCode() * 31L + l.x0); double cx = (l.x0 + l.x1) / 2.0, cz = (l.z0 + l.z1) / 2.0; boolean boss = false;
        for (int x = l.x0 + step / 2; x < l.x1; x += step) for (int z = l.z0 + step / 2; z < l.z1; z += step) { if (k >= 30) return k; BlockPos b = Actions.top(w, new BlockPos(x + r.nextInt(50) - 25, 0, z + r.nextInt(50) - 25)); if (!w.getFluidState(b.below()).isEmpty()) continue; boolean near = false; for (RaidData.Pt q : l.spawns) near |= Math.hypot(q.p.getX() - b.getX(), q.p.getZ() - b.getZ()) < 50; for (RaidData.Pt q : l.exits) near |= Math.hypot(q.p.getX() - b.getX(), q.p.getZ() - b.getZ()) < 28; if (near || !l.inside(b.getX(), b.getZ(), -10)) continue; double mid = 1 - Math.max(Math.abs(b.getX() - cx) / (l.x1 - l.x0), Math.abs(b.getZ() - cz) / (l.z1 - l.z0)) * 2; RaidData.Pt q = new RaidData.Pt(); q.p = b; q.r = 9; if (r.nextInt(100) < 38) q.what = !boss && l.diff >= 3 && mid > .6 ? "npc:boss" : l.diff >= 3 && r.nextInt(100) < 45 ? "npc:raider" : "npc:scav"; else q.what = random(Math.max(1, (int) Math.round(l.diff * (.5 + mid * .7))), r); if (q.what.equals("npc:boss")) boss = true; q.n = count(q.what); q.chance = q.what.equals("npc:boss") ? 45 : 60 + r.nextInt(5) * 10; q.name = "Враги " + (l.foes.size() + 1); l.foes.add(q); k++; } return k;
    }
}
