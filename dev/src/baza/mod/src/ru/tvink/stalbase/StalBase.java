package ru.tvink.stalbase;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.commands.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.sounds.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.*;
import net.minecraftforge.event.entity.living.*;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.event.level.BlockEvent;
import net.minecraftforge.event.server.*;
import net.minecraftforge.eventbus.api.*;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import org.slf4j.*;
import ru.tvink.stalraid.*;

/** База «Депо»: кладёт карту в мир, расставляет торговцев, встречает новичков, раненых и вышедших из рейда, пускает в личные убежища. */
@Mod(StalBase.ID)
public final class StalBase {
    public static final String ID = "stalbase"; static final Logger LOG = LoggerFactory.getLogger("StalBase"); static final String VER = "1", REG = "r.25.0.mca"; private static boolean fresh;
    public StalBase() {
        Plan.load(); Net.init(); MinecraftForge.EVENT_BUS.register(this); DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> ru.tvink.stalbase.client.Look::init);
        Raids.HOME = (p, why) -> { if (!RaidData.get(p.server).hasBase || !home(p.server)) return null; double[][] v = Plan.POINTS.getOrDefault(why, Plan.POINTS.get("out")); Net.to(p, "fade", new CompoundTag()); return v[p.getRandom().nextInt(v.length)]; };
    }
    static void say(Player p, String s) { p.displayClientMessage(Component.literal("§8[§6База§8]§f " + s), false); }
    static boolean in(double x, double z) { int[] a = Plan.zone; return x >= a[0] && x <= a[2] && z >= a[1] && z <= a[3]; }
    /** база рейдов сейчас — наша (а не старая, возвращённая /base old) */
    static boolean home(MinecraftServer s) { RaidData d = RaidData.get(s); return in(d.base.getX(), d.base.getZ()); }

    // ------------------------------------------------------------------ карта в мире
    private static Path root(MinecraftServer s) { return s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize(); }
    private static Properties props(Path f) { Properties p = new Properties(); if (Files.exists(f)) try (var in = Files.newInputStream(f)) { p.load(in); } catch (IOException e) { LOG.error("[база]", e); } return p; }
    private static void store(Path f, Properties p) { try (var o = Files.newOutputStream(f)) { p.store(o, null); } catch (IOException e) { LOG.error("[база]", e); } }
    @SubscribeEvent(priority = EventPriority.HIGHEST) public void lay(ServerAboutToStartEvent e) {
        People.clear(); fresh = false; Path r = root(e.getServer()), f = r.resolve("stalbase.properties"); Properties p = props(f); String was = p.getProperty("map"); if (VER.equals(was)) return;
        try {
            Path back; int k = 1; do back = r.resolve("stalbase_backup").resolve((was == null ? "before" : "v" + was) + (k > 1 ? "_" + k : "")); while (Files.exists(back) && k++ < 999);
            for (String d : new String[]{"region", "entities", "poi"}) { Path t = r.resolve(d).resolve(REG); if (Files.exists(t)) { Path b = back.resolve(d).resolve(REG); Files.createDirectories(b.getParent()); Files.move(t, b, StandardCopyOption.REPLACE_EXISTING); } if (d.equals("region")) { Files.createDirectories(t.getParent()); try (InputStream in = Plan.res(REG)) { Files.copy(in, t); } } }
            p.setProperty("map", VER); store(f, p); fresh = true; LOG.info("[база] карта {} положена в мир", VER);
        } catch (IOException x) { LOG.error("[база] не смог положить карту", x); }
    }
    @SubscribeEvent public void started(ServerStartedEvent e) { Shop.load(); Path f = root(e.getServer()).resolve("stalbase.properties"); Properties p = props(f); if (!p.containsKey("base")) { RaidData d = RaidData.get(e.getServer()); p.setProperty("base", d.hasBase ? d.base.getX() + " " + d.base.getY() + " " + d.base.getZ() + " " + d.baseYaw + " " + d.bx0 + " " + d.bz0 + " " + d.bx1 + " " + d.bz1 + " " + d.locked : "нет"); store(f, p); ours(e.getServer()); } }
    /** сделать «Депо» базой рейдов и точкой появления мира */
    static void ours(MinecraftServer s) { RaidData d = RaidData.get(s); double[] v = Plan.POINTS.get("out")[0]; d.hasBase = true; d.locked = true; d.base = BlockPos.containing(v[0], v[1], v[2]); d.baseYaw = (float) v[3]; d.bx0 = Plan.zone[0]; d.bz0 = Plan.zone[1]; d.bx1 = Plan.zone[2]; d.bz1 = Plan.zone[3]; ((net.minecraft.world.level.saveddata.SavedData) d).setDirty(); double[] n = Plan.POINTS.get("new")[0]; s.overworld().setDefaultSpawnPos(BlockPos.containing(n[0], n[1], n[2]), (float) n[3]); LOG.info("[база] «Депо» — теперь база рейдов"); }

    // ------------------------------------------------------------------ игроки
    @SubscribeEvent(priority = EventPriority.LOW) public void login(PlayerEvent.PlayerLoggedInEvent e) {
        if (!(e.getEntity() instanceof ServerPlayer p)) return; marks(p); CompoundTag n = p.getPersistentData(); if (n.getBoolean("stalbase_seen")) return; n.putBoolean("stalbase_seen", true); if (p.isCreative() || p.isSpectator() || !home(p.server) || Raids.of(p.getUUID()) != null) return; Raids.toBase(p, "new"); say(p, "Это «Депо» — отсюда уходят в Зону и сюда возвращаются. Проводник Лис ждёт в цехе у доски: у него паёк для новичков");
    }
    @SubscribeEvent public void clone(PlayerEvent.Clone e) { for (String k : new String[]{"stalbase_seen", "stalbase_kit"}) if (e.getOriginal().getPersistentData().getBoolean(k)) e.getEntity().getPersistentData().putBoolean(k, true); }
    @SubscribeEvent public void moved(PlayerEvent.PlayerChangedDimensionEvent e) { if (e.getEntity() instanceof ServerPlayer p) marks(p); }
    @SubscribeEvent public void track(PlayerEvent.StartTracking e) { if (e.getEntity() instanceof ServerPlayer p) { Plan.Man m = People.of(e.getTarget()); if (m != null) Net.to(p, "man", People.info(m, e.getTarget())); } }
    @SubscribeEvent public void tick(TickEvent.ServerTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return; MinecraftServer s = e.getServer(); int t = s.getTickCount(); ServerLevel w = s.overworld(); boolean any = false; for (ServerPlayer p : w.players()) any |= in(p.getX(), p.getZ()); if (any) People.tick(w, t);
        ServerLevel h = s.getLevel(Shelter.DIM); if (h != null && t % 20 == 3) for (ServerPlayer p : List.copyOf(h.players())) if (p.getY() < Shelter.Y - 4 && !p.isCreative() && !p.isSpectator()) Shelter.enter(p);
    }
    static CompoundTag mark(Plan.Mark m) { CompoundTag c = new CompoundTag(); c.putString("do", m.act()); c.putString("id", m.id()); c.putString("t", m.text()); c.putString("h", m.hint()); c.putIntArray("b", m.b()); return c; }
    static void marks(ServerPlayer p) { if (p.level().dimension() == Shelter.DIM) { Shelter.marks(p); return; } CompoundTag n = new CompoundTag(); ListTag l = new ListTag(); if (p.level() == p.server.overworld()) for (Plan.Mark m : Plan.MARKS) l.add(mark(m)); n.put("l", l); Net.to(p, "marks", n); }
    static boolean near(ServerPlayer p, Plan.Man m) { return p.level() == p.server.overworld() && p.distanceToSqr(m.x(), m.y(), m.z()) < 64; }

    static void on(ServerPlayer p, String a, CompoundTag t) {
        String id = t.getString("id"); Plan.Man m = Plan.man(id);
        switch (a) {
            case "talk" -> { if (m == null || !near(p, m)) return; if (Shop.ALL.containsKey(id)) Shop.send(p, id, true, "", true); else if (id.equals("guide")) guide(p, true); else { CompoundTag n = new CompoundTag(); n.putString("name", m.name()); n.putString("say", Talk.say(id, p.getRandom())); Net.to(p, "say", n); } }
            case "buy" -> { if (m != null && near(p, m)) Shop.buy(p, id, t.getInt("i"), t.getInt("n")); }
            case "sell" -> { if (m != null && near(p, m)) Shop.sell(p, id, t.getIntArray("s")); }
            case "heal" -> { if (m != null && near(p, m)) Shop.heal(p, id); }
            case "barter" -> { if (m != null && near(p, m) && Shop.ALL.containsKey(id) && !Shop.ALL.get(id).barter.isEmpty()) p.server.getCommands().performPrefixedCommand(p.server.createCommandSourceStack().withSuppressedOutput(), "barter for " + p.getGameProfile().getName() + " " + Shop.ALL.get(id).barter); }
            case "raid" -> { if (m != null && near(p, m)) StalRaid.open(p); }
            case "kit" -> { if (m != null && near(p, m) && id.equals("guide")) kit(p); }
            case "shelter" -> { for (Plan.Mark k : Plan.MARKS) if (k.act().equals("shelter") && p.level() == p.server.overworld() && p.distanceToSqr((k.b()[0] + k.b()[3]) / 2., k.b()[1] + 1, (k.b()[2] + k.b()[5]) / 2.) < 81) { door(p); Net.to(p, "fade", new CompoundTag()); if (Shelter.enter(p)) door(p); return; } }
            case "leave" -> { if (p.level().dimension() == Shelter.DIM) { door(p); Raids.toBase(p, home(p.server) ? "door" : "back"); door(p); } }
        }
    }
    private static void door(ServerPlayer p) { p.playNotifySound(SoundEvents.IRON_DOOR_OPEN, SoundSource.BLOCKS, .8f, .55f); }
    private static void guide(ServerPlayer p, boolean open) { CompoundTag n = new CompoundTag(); n.putString("say", Talk.say("guide", p.getRandom())); n.putBoolean("kit", !p.getPersistentData().getBoolean("stalbase_kit")); n.putBoolean("open", open); Net.to(p, "guide", n); }
    private static void kit(ServerPlayer p) { var d = p.getPersistentData(); if (d.getBoolean("stalbase_kit")) return; d.putBoolean("stalbase_kit", true); int r = 0; for (String s : new String[]{"stalarmor:bag_sidor", "gun:zone:pm", "ammo:tacz:9mm:40", "stalarts:bandage 3", "stalarts:medkit", "stalkercubedr:bread", "stalkercubedr:tea"}) { var i = Shop.item(s); if (!i.isEmpty()) r = Math.max(r, Shop.give(p, i)); } Shop.cash(p, 15000); ru.stalker.stalinv.Extra.settle(p); ru.stalker.stalinv.Extra.save(p); say(p, r == 0 ? "Паёк у тебя в карманах: пистолет, патроны, бинты и 15 000 рублей на первое время" : "Паёк выдан. Что не влезло — в камере хранения у южной стены"); guide(p, false); }

    // ------------------------------------------------------------------ порядок на базе и в убежище
    static boolean shelter(Entity e) { return e.level().dimension() == Shelter.DIM; }
    @SubscribeEvent(priority = EventPriority.HIGH) public void hurt(LivingAttackEvent e) { LivingEntity v = e.getEntity(); if (v.level().isClientSide || e.getSource().is(net.minecraft.tags.DamageTypeTags.BYPASSES_INVULNERABILITY)) return; if (shelter(v) || v.getTags().contains(People.TAG)) e.setCanceled(true); }
    @SubscribeEvent public void broke(BlockEvent.BreakEvent e) { if (!e.getPlayer().isCreative() && shelter(e.getPlayer())) e.setCanceled(true); }
    @SubscribeEvent public void placed(BlockEvent.EntityPlaceEvent e) { if (e.getEntity() instanceof Player p && !p.isCreative() && shelter(p)) e.setCanceled(true); }
    /** у базы и в убежищах никто сам не заводится */
    @SubscribeEvent public void spawn(MobSpawnEvent.FinalizeSpawn e) { MobSpawnType t = e.getSpawnType(); if (t != MobSpawnType.NATURAL && t != MobSpawnType.CHUNK_GENERATION && t != MobSpawnType.PATROL && t != MobSpawnType.EVENT && t != MobSpawnType.REINFORCEMENT) return; ServerLevel w = e.getLevel().getLevel(); int[] a = Plan.zone; if (w.dimension() == Shelter.DIM || w == w.getServer().overworld() && e.getX() > a[0] - 60 && e.getX() < a[2] + 60 && e.getZ() > a[1] - 60 && e.getZ() < a[3] + 60) { e.setSpawnCancelled(true); e.setCanceled(true); } }

    @SubscribeEvent public void commands(RegisterCommandsEvent e) {
        e.getDispatcher().register(Commands.literal("base").requires(s -> s.hasPermission(2)).executes(c -> { Raids.toBase(c.getSource().getPlayerOrException(), "door"); return 1; })
            .then(Commands.literal("new").executes(c -> { ServerPlayer p = c.getSource().getPlayerOrException(); p.getPersistentData().remove("stalbase_kit"); Raids.toBase(p, "new"); return 1; })).then(Commands.literal("reload").executes(c -> { Shop.load(); c.getSource().sendSuccess(() -> Component.literal("Товары и цены перечитаны"), false); return 1; })).then(Commands.literal("talk").then(Commands.argument("кто", com.mojang.brigadier.arguments.StringArgumentType.word()).executes(c -> { ServerPlayer p = c.getSource().getPlayerOrException(); String id = com.mojang.brigadier.arguments.StringArgumentType.getString(c, "кто"); if (id.equals("guide")) guide(p, true); else Shop.send(p, id, true, "", true); return 1; }))).then(Commands.literal("shelter").executes(c -> Shelter.enter(c.getSource().getPlayerOrException()) ? 1 : 0))
            .then(Commands.literal("here").executes(c -> { ours(c.getSource().getServer()); c.getSource().sendSuccess(() -> Component.literal("База — «Депо»"), true); return 1; }))
            .then(Commands.literal("old").executes(c -> { MinecraftServer s = c.getSource().getServer(); String[] v = props(root(s).resolve("stalbase.properties")).getProperty("base", "нет").split(" "); if (v.length < 9) { c.getSource().sendFailure(Component.literal("Раньше базы не было")); return 0; } RaidData d = RaidData.get(s); d.base = new BlockPos(Integer.parseInt(v[0]), Integer.parseInt(v[1]), Integer.parseInt(v[2])); d.baseYaw = Float.parseFloat(v[3]); d.bx0 = Integer.parseInt(v[4]); d.bz0 = Integer.parseInt(v[5]); d.bx1 = Integer.parseInt(v[6]); d.bz1 = Integer.parseInt(v[7]); d.locked = Boolean.parseBoolean(v[8]); ((net.minecraft.world.level.saveddata.SavedData) d).setDirty(); c.getSource().sendSuccess(() -> Component.literal("Вернул прежнюю базу. Обратно — /base here"), true); return 1; })));
    }
}
