package ru.tvink.stalpoly;

import com.tacz.guns.api.TimelessAPI;
import com.tacz.guns.api.item.builder.AmmoItemBuilder;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.Equipable;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;
import ru.stalker.stalinv.Extra;
import ru.stalker.stalinv.Sizes;

import java.util.*;

/** Всё, что умеет меню полигона */
final class Act {
    static final Set<UUID> GOD = new HashSet<>(); static final String FOE = "poly_foe";
    static void say(ServerPlayer p, String s) { p.displayClientMessage(Component.literal("§8[§6Полигон§8]§f " + s), false); }
    static Item item(String id) { return BuiltInRegistries.ITEM.get(new ResourceLocation(id)); }

    static void run(ServerPlayer p, String a, CompoundTag t) {
        int i = a.indexOf(':'); String k = i < 0 ? a : a.substring(0, i), v = i < 0 ? "" : a.substring(i + 1); int n = Math.max(1, Math.min(12, t.contains("n") ? t.getInt("n") : 1)); double dist = t.contains("d") ? t.getInt("d") : 12;
        try {
            switch (k) {
                case "gun" -> gun(p, v); case "ammo" -> ammo(p, p.getMainHandItem(), 120); case "wear" -> wear(p, new ItemStack(item(v))); case "give" -> { ItemStack s = new ItemStack(item(v)); s.setCount(Math.min(s.getMaxStackSize(), t.getBoolean("stack") ? 64 : 1)); Extra.give(p, s); }
                case "go" -> go(p, v); case "foe" -> foe(p, v, n, dist, t.getBoolean("still")); case "clear" -> clear(p);
                case "heal" -> { p.setHealth(p.getMaxHealth()); p.getFoodData().setFoodLevel(20); p.getFoodData().setSaturation(20); p.removeAllEffects(); p.clearFire(); say(p, "Здоров и сыт"); }
                case "god" -> { boolean on = GOD.add(p.getUUID()); if (!on) GOD.remove(p.getUUID()); say(p, on ? "Бессмертие включено" : "Бессмертие выключено"); }
                case "mode" -> { boolean c = p.gameMode.getGameModeForPlayer() == GameType.CREATIVE; p.setGameMode(c ? GameType.SURVIVAL : GameType.CREATIVE); say(p, c ? "Выживание: патроны тратятся, урон настоящий" : "Творческий: патроны бесконечные"); }
                case "strip" -> { Extra.loseAll(p); for (EquipmentSlot s : EquipmentSlot.values()) p.setItemSlot(s, ItemStack.EMPTY); Extra.save(p); say(p, "Карманы пусты"); }
                case "day" -> p.serverLevel().getServer().overworld().setDayTime(6000); case "night" -> p.serverLevel().getServer().overworld().setDayTime(18000); case "dusk" -> p.serverLevel().getServer().overworld().setDayTime(12800);
                case "rain" -> p.server.overworld().setWeatherParameters(0, 12000, true, false); case "sun" -> p.server.overworld().setWeatherParameters(12000, 0, false, false);
                case "cmd" -> p.server.getCommands().performPrefixedCommand(p.createCommandSourceStack().withPermission(2).withSuppressedOutput(), v);
                case "show" -> { int c = Build.show(p.server, v); go(p, "show"); say(p, "Выставка: " + v + " — блоков " + c + ". F3+B покажет хитбоксы существ, а рамка блока — его границы"); }
                case "rebuild" -> { Build.make(p.server, true); go(p, "hub"); say(p, "Полигон построен заново"); }
                default -> say(p, "не знаю «" + a + "»");
            }
        } catch (Exception e) { StalPoly.LOG.error("[полигон] {}", a, e); say(p, "§cНе вышло: " + e); }
    }

    // ------------------------------------------------------------------ вещи
    static void gun(ServerPlayer p, String id) {
        ItemStack s = new ItemStack(item("tacz:modern_kinetic_gun")); if (s.isEmpty()) return; var ix = TimelessAPI.getCommonGunIndex(new ResourceLocation(id)); int mag = ix.map(x -> x.getGunData().getAmmoAmount()).orElse(30); String mode = ix.map(x -> x.getGunData().getFireModeSet().isEmpty() ? "SEMI" : x.getGunData().getFireModeSet().get(0).name()).orElse("AUTO");
        CompoundTag t = s.getOrCreateTag(); t.putString("GunId", id); t.putString("GunFireMode", mode); t.putInt("GunCurrentAmmoCount", mag); t.putBoolean("HasBulletInBarrel", true);
        boolean pistol = ix.map(x -> x.getType().equals("pistol")).orElse(false); int slot = pistol ? 2 : p.getInventory().selected == 1 ? 1 : 0; ItemStack old = p.getInventory().getItem(slot); p.getInventory().setItem(slot, s); p.getInventory().selected = slot; p.connection.send(new net.minecraft.network.protocol.game.ClientboundSetCarriedItemPacket(slot)); if (!old.isEmpty() && !old.is(s.getItem())) Extra.give(p, old);
        if (!p.isCreative()) ammo(p, s, mag * 4);
    }
    static void ammo(ServerPlayer p, ItemStack gun, int n) {
        String id = gun.getOrCreateTag().getString("GunId"); if (id.isEmpty()) { say(p, "Возьми пушку в руки"); return; } var ix = TimelessAPI.getCommonGunIndex(new ResourceLocation(id)); if (ix.isEmpty()) return; ItemStack one = AmmoItemBuilder.create().setId(ix.get().getGunData().getAmmoId()).setCount(1).build(); int max = Math.max(1, one.getMaxStackSize());
        while (n > 0) { ItemStack s = one.copy(); s.setCount(Math.min(max, n)); n -= s.getCount(); if (!Extra.give(p, s).isEmpty()) { say(p, "В рюкзаке нет места"); break; } }
    }
    /** сразу надеть: костюм, броник, шлем, маску */
    static void wear(ServerPlayer p, ItemStack s) {
        if (s.isEmpty()) return; int x = Sizes.slot(s, "vest") ? Extra.VEST : Sizes.slot(s, "rig") ? Extra.RIG : Sizes.slot(s, "helmet") ? Extra.HELMET : Sizes.slot(s, "mask") ? Extra.MASK : -1;
        if (x >= 0) { Extra.get(p).setItem(x, s); Extra.settle(p); Extra.save(p); } else if (s.getItem() instanceof Equipable q && q.getEquipmentSlot().isArmor()) p.setItemSlot(q.getEquipmentSlot(), s); else { Extra.give(p, s); return; } p.inventoryMenu.broadcastChanges();
    }

    // ------------------------------------------------------------------ враги
    static final String[] G_SCAV = {"aks74u", "ppsh", "mossberg", "akm", "bizon", "pm"}, G_RAID = {"ak74m", "as_val", "vityaz", "groza", "an94", "hk416"}, G_BOSS = {"pkp", "as_val", "scarh"};
    static Entity npc(ServerLevel w, String kind, String gun, String suit, boolean still, int i, String squad) {
        EntityType<?> t = BuiltInRegistries.ENTITY_TYPE.getOptional(new ResourceLocation("stalnpc", "npc")).orElse(null); if (t == null || !(t.create(w) instanceof Mob e)) return null; var r = w.random; boolean friend = kind.equals("friend"), boss = kind.equals("boss") && i == 0, scav = kind.equals("scav"); CompoundTag n = new CompoundTag(); e.saveWithoutId(n);
        n.putString("NpcSkin", scav ? "bandit" : boss ? "military" : "merc"); n.putBoolean("NpcSlim", false); n.putByte("NpcMode", (byte) (friend || still ? 0 : 2)); n.putBoolean("NpcStationary", still || kind.equals("sniper")); n.putString("NpcFaction", friend ? "Друзья" : scav ? "Дикие" : "Рейдеры"); n.putString("NpcSquad", squad); n.putBoolean("NpcLeader", i == 0); if (still) n.putBoolean("NoAI", true); e.load(n);
        double hp = boss ? 70 : scav ? 20 : 32; if (e.getAttribute(Attributes.MAX_HEALTH) != null) e.getAttribute(Attributes.MAX_HEALTH).setBaseValue(hp); e.setHealth((float) hp); e.getPersistentData().putString("stal_rank", boss ? "BOSS" : scav ? "SCAV" : "RAIDER");
        String g = !gun.isEmpty() ? gun : kind.equals("sniper") ? "svd" : boss ? G_BOSS[r.nextInt(3)] : scav ? G_SCAV[r.nextInt(6)] : G_RAID[r.nextInt(6)]; ItemStack s = new ItemStack(item("tacz:modern_kinetic_gun")); CompoundTag q = s.getOrCreateTag(); q.putString("GunId", "zone:" + g); q.putString("GunFireMode", g.matches("svd|vss|mossberg|pm") ? "SEMI" : "AUTO"); q.putInt("GunCurrentAmmoCount", 0); q.putBoolean("HasBulletInBarrel", true); e.setItemSlot(EquipmentSlot.MAINHAND, s);
        String su = !suit.isEmpty() ? suit : "stalmil:" + (boss ? "bastion" : scav ? "bandit_" + (1 + r.nextInt(6)) : friend ? "loner_" + (1 + r.nextInt(6)) : "merc_" + (1 + r.nextInt(4))); if (item(su) != Items.AIR) e.setItemSlot(EquipmentSlot.CHEST, new ItemStack(item(su))); e.setPersistenceRequired(); return e;
    }
    static void foe(ServerPlayer p, String what, int n, double d, boolean still) {
        ServerLevel w = p.serverLevel(); Vec3 f = p.getLookAngle().multiply(1, 0, 1); f = f.lengthSqr() < 1e-4 ? new Vec3(0, 0, -1) : f.normalize(); Vec3 side = new Vec3(-f.z, 0, f.x), c = p.position().add(f.scale(d)); String squad = "poly" + w.random.nextInt(99999); int made = 0;
        for (int i = 0; i < n; i++) {
            Vec3 v = c.add(side.scale((i - (n - 1) / 2.0) * 1.8)); BlockPos b = BlockPos.containing(v); for (int y = 0; y < 6 && !w.getBlockState(b).getCollisionShape(w, b).isEmpty(); y++) b = b.above(); for (int y = 0; y < 8 && w.getBlockState(b.below()).getCollisionShape(w, b.below()).isEmpty(); y++) b = b.below();
            Entity e = what.startsWith("npc_") ? npc(w, what.substring(4), "", "", still, i, squad) : BuiltInRegistries.ENTITY_TYPE.getOptional(new ResourceLocation("stalmut", what)).map(t -> t.create(w)).orElse(null); if (e == null) { say(p, "Нет такого: " + what); return; }
            e.moveTo(v.x, b.getY(), v.z, p.getYRot() + 180, 0); e.addTag(FOE); if (still) e.addTag(StalPoly.DUMMY); if (e instanceof Mob m) { m.setPersistenceRequired(); m.setNoAi(still); m.yBodyRot = m.yHeadRot = m.getYRot(); } w.addFreshEntity(e); made++;
        } say(p, "Поставлено: " + made);
    }
    static void clear(ServerPlayer p) { List<Entity> l = new ArrayList<>(); for (Entity e : p.serverLevel().getAllEntities()) if (e.getTags().contains(FOE) || e instanceof net.minecraft.world.entity.item.ItemEntity || e.getClass().getName().toLowerCase().contains("corpse")) l.add(e); l.forEach(Entity::discard); say(p, "Убрано: " + l.size()); }

    // ------------------------------------------------------------------ места
    static final Map<UUID, Object[]> BACK = new HashMap<>();
    static void go(ServerPlayer p, String v) {
        if (v.equals("back")) { Object[] b = BACK.get(p.getUUID()); if (b == null) { ServerLevel o = p.server.overworld(); BlockPos s = o.getSharedSpawnPos(); p.teleportTo(o, s.getX() + .5, s.getY(), s.getZ() + .5, 0, 0); return; } Vec3 a = (Vec3) b[1]; p.teleportTo((ServerLevel) b[0], a.x, a.y, a.z, (float) b[2], 0); return; }
        ServerLevel w = p.server.getLevel(StalPoly.RANGE); if (w == null) { say(p, "Мир полигона появится после перезапуска мира"); return; } if (p.level() != w) BACK.put(p.getUUID(), new Object[]{p.serverLevel(), p.position(), p.getYRot()}); Build.make(p.server, false); double[] q = Build.PLACES.getOrDefault(v, Build.PLACES.get("hub")); p.teleportTo(w, q[0], Build.Y + q[1], q[2], (float) q[3], 0);
    }
}
