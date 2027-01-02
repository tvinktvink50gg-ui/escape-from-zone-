package ru.tvink.stalquarry;

import com.google.gson.*;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.event.server.*;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.fml.common.Mod;
import org.slf4j.*;
import ru.tvink.stalraid.RaidData;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.Properties;

/** Кладёт карту карьера в основной мир до его открытия и записывает локацию рейда. */
@Mod("stalquarry")
public final class StalQuarry {
    private static final Logger LOG = LoggerFactory.getLogger("StalQuarry"); private static final String[] R = {"r.12.0.mca", "r.12.1.mca", "r.13.0.mca", "r.13.1.mca", "r.12.2.mca", "r.13.2.mca"}; private static JsonObject J;
    public StalQuarry() {
        try (var r = new InputStreamReader(res("raid.json"), StandardCharsets.UTF_8)) { J = JsonParser.parseReader(r).getAsJsonObject(); } catch (IOException e) { throw new RuntimeException(e); }
        MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, (ServerAboutToStartEvent e) -> map(e.getServer())); MinecraftForge.EVENT_BUS.addListener((ServerStartedEvent e) -> loc(e.getServer())); MinecraftForge.EVENT_BUS.addListener(StalQuarry::commands);
    }
    private static InputStream res(String n) { return StalQuarry.class.getResourceAsStream("/quarry/" + n); }
    private static Path root(MinecraftServer s) { return s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize(); }
    /** версия карты: другая в мире — старая уходит в stalquarry_backup, на её место новая */
    private static final String VER = "9"; private static boolean fresh;
    private static void map(MinecraftServer s) {
        fresh = false; Path root = root(s), f = root.resolve("stalquarry.properties"); Properties p = new Properties(); try { if (Files.exists(f)) try (var in = Files.newInputStream(f)) { p.load(in); } boolean had = !p.isEmpty(), redo = had && ("yes".equals(p.getProperty("redo")) || !VER.equals(p.getProperty("map"))); int n = 0; Path back = null;
            if (redo) { int k = 1; do back = root.resolve("stalquarry_backup").resolve("v" + p.getProperty("map", "0") + (k > 1 ? "_" + k : "")); while (Files.exists(back) && k++ < 999); }
            for (String d : new String[]{"region", "entities", "poi"}) for (String r : R) {
                Path t = root.resolve(d).resolve(r); if (Files.exists(t)) { if (!redo) continue; Path b = back.resolve(d).resolve(r); Files.createDirectories(b.getParent()); Files.move(t, b, StandardCopyOption.REPLACE_EXISTING); } else if (!redo && had && !d.equals("region")) continue;
                try (InputStream in = res(d + "/" + r)) { if (in == null) continue; Files.createDirectories(t.getParent()); Files.copy(in, t); n++; }
            }
            fresh = redo || !had && n > 0; if (n > 0) LOG.info("[карьер] карта {} положена в мир: файлов {}{}", VER, n, redo ? ", прежняя — в " + back : ""); p.setProperty("redo", "no"); if (redo || !had) p.setProperty("map", VER); try (var out = Files.newOutputStream(f)) { p.store(out, null); }
        } catch (IOException e) { LOG.error("[карьер] не смог положить карту", e); }
    }
    private static BlockPos pos(JsonElement e) { JsonArray a = e.getAsJsonArray(); return new BlockPos(a.get(0).getAsInt(), a.get(1).getAsInt(), a.get(2).getAsInt()); }
    private static void loc(MinecraftServer s) {
        RaidData d = RaidData.get(s); if (d.locs.containsKey("quarry") && !fresh) return; RaidData.Loc l = new RaidData.Loc(); l.id = "quarry"; l.name = J.get("name").getAsString(); l.desc = J.get("desc").getAsString(); l.diff = J.get("diff").getAsInt(); l.minutes = J.get("minutes").getAsInt(); l.join = J.get("join").getAsInt(); JsonArray a = J.getAsJsonArray("area"); l.x0 = a.get(0).getAsInt(); l.z0 = a.get(1).getAsInt(); l.x1 = a.get(2).getAsInt(); l.z1 = a.get(3).getAsInt();
        for (JsonElement e : J.getAsJsonArray("spawns")) { JsonObject o = e.getAsJsonObject(); RaidData.Pt q = new RaidData.Pt(); q.p = pos(o.get("p")); q.name = o.get("name").getAsString(); q.yaw = o.get("yaw").getAsFloat(); l.spawns.add(q); }
        for (JsonElement e : J.getAsJsonArray("exits")) { JsonObject o = e.getAsJsonObject(); RaidData.Pt q = new RaidData.Pt(); q.p = pos(o.get("p")); q.name = o.get("name").getAsString(); q.type = o.get("type").getAsString(); q.param = o.get("param").getAsInt(); if (o.has("r")) q.r = o.get("r").getAsInt(); l.exits.add(q); }
        for (JsonElement e : J.getAsJsonArray("foes")) { JsonObject o = e.getAsJsonObject(); RaidData.Pt q = new RaidData.Pt(); q.p = pos(o.get("p")); q.what = o.get("what").getAsString(); q.n = o.get("n").getAsInt(); q.chance = o.get("ch").getAsInt(); l.foes.add(q); }
        d.locs.put(l.id, l); ((net.minecraft.world.level.saveddata.SavedData) d).setDirty(); LOG.info("[карьер] локация рейда записана: высадок {}, выходов {}, врагов {}", l.spawns.size(), l.exits.size(), l.foes.size());
    }
    private static void commands(RegisterCommandsEvent e) {
        e.getDispatcher().register(Commands.literal("quarry").requires(s -> s.hasPermission(2)).executes(c -> { ServerPlayer p = c.getSource().getPlayerOrException(); BlockPos b = pos(J.get("tp")); p.teleportTo(c.getSource().getServer().overworld(), b.getX() + .5, b.getY(), b.getZ() + .5, -90, 0); return 1; })
            .then(Commands.literal("reset").executes(c -> { Path f = root(c.getSource().getServer()).resolve("stalquarry.properties"); Properties p = new Properties(); p.setProperty("redo", "yes"); p.setProperty("map", VER); try (var out = Files.newOutputStream(f)) { p.store(out, null); } catch (IOException x) { return 0; } c.getSource().sendSuccess(() -> Component.literal("Карьер будет положен заново при следующем запуске мира. Всё, что ты там менял, уйдёт в папку мира stalquarry_backup."), true); return 1; })));
    }
}
