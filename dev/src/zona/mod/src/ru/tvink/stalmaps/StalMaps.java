package ru.tvink.stalmaps;

import com.google.gson.*;
import com.mojang.brigadier.arguments.StringArgumentType;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.*;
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
import java.util.*;

/** Кладёт готовые карты (большая «Зона», лагерь) в основной мир до его открытия и записывает локации рейдов. Старую большую карту не трогает: только убирает её локации из списка рейдов (вернуть — /maps old). */
@Mod("stalmaps")
public final class StalMaps {
    private static final Logger LOG = LoggerFactory.getLogger("StalMaps"); private static JsonArray INDEX; private static final Set<String> FRESH = new HashSet<>();
    private static final Set<String> OLD = Set.of("Луговое", "Привал", "В/ч 12-07", "НИИ «Горизонт»", "Красный молот", "Лагерь учёных");
    public StalMaps() {
        INDEX = json("index.json").getAsJsonArray();
        MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, (ServerAboutToStartEvent e) -> { FRESH.clear(); for (JsonElement m : INDEX) map(e.getServer(), m.getAsJsonObject()); }); MinecraftForge.EVENT_BUS.addListener((ServerStartedEvent e) -> { for (JsonElement m : INDEX) locs(e.getServer(), m.getAsJsonObject()); }); MinecraftForge.EVENT_BUS.addListener(StalMaps::commands);
    }
    private static InputStream res(String n) { return StalMaps.class.getResourceAsStream("/maps/" + n); }
    private static JsonElement json(String n) { try (var r = new InputStreamReader(res(n), StandardCharsets.UTF_8)) { return JsonParser.parseReader(r); } catch (IOException e) { throw new RuntimeException(e); } }
    private static Path root(MinecraftServer s) { return s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize(); }
    private static String str(JsonObject o, String k) { return o.get(k).getAsString(); }
    private static Properties props(Path f) throws IOException { Properties p = new Properties(); if (Files.exists(f)) try (var in = Files.newInputStream(f)) { p.load(in); } return p; }
    private static void store(Path f, Properties p) throws IOException { try (var out = Files.newOutputStream(f)) { p.store(out, null); } }
    /** в файле stalmaps.properties — какая версия каждой карты лежит в мире; другая — прежние файлы уходят в stalmaps_backup, на их место новые */
    private static void map(MinecraftServer s, JsonObject m) {
        String id = str(m, "id"), ver = str(m, "ver"); Path root = root(s), f = root.resolve("stalmaps.properties");
        try {
            Properties p = props(f); String was = p.getProperty(id); if (ver.equals(was)) return; int n = 0; Path back = null; int k = 1;
            do back = root.resolve("stalmaps_backup").resolve(id + "_" + (was == null ? "before" : "v" + was) + (k > 1 ? "_" + k : "")); while (Files.exists(back) && k++ < 999);
            for (String d : new String[]{"region", "entities", "poi"}) for (JsonElement e : m.getAsJsonArray("regions")) {
                String r = e.getAsString(); Path t = root.resolve(d).resolve(r); if (Files.exists(t)) { Path b = back.resolve(d).resolve(r); Files.createDirectories(b.getParent()); Files.move(t, b, StandardCopyOption.REPLACE_EXISTING); }
                try (InputStream in = res(id + "/" + d + "/" + r)) { if (in == null) continue; Files.createDirectories(t.getParent()); Files.copy(in, t); n++; }
            }
            p.setProperty(id, ver); store(f, p); FRESH.add(id); LOG.info("[карты] {} {} положена в мир: файлов {}{}", id, ver, n, Files.exists(back) ? ", прежние — в " + back : "");
        } catch (IOException e) { LOG.error("[карты] не смог положить карту " + id, e); }
    }
    private static BlockPos pos(JsonElement e) { JsonArray a = e.getAsJsonArray(); return new BlockPos(a.get(0).getAsInt(), a.get(1).getAsInt(), a.get(2).getAsInt()); }
    private static void locs(MinecraftServer s, JsonObject m) {
        RaidData d = RaidData.get(s); String id = str(m, "id"); int n = 0;
        for (JsonElement e : json(id + "/raid.json").getAsJsonArray()) { JsonObject J = e.getAsJsonObject(); if (d.locs.containsKey(str(J, "id")) && !FRESH.contains(id)) continue; RaidData.Loc l = loc(J); d.locs.put(l.id, l); n++; }
        if (n > 0 && m.has("replaces")) old(s, d); if (n > 0) { ((net.minecraft.world.level.saveddata.SavedData) d).setDirty(); LOG.info("[карты] {}: записано локаций рейда {}", id, n); }
    }
    private static RaidData.Loc loc(JsonObject J) {
        RaidData.Loc l = new RaidData.Loc(); l.id = str(J, "id"); l.name = str(J, "name"); l.desc = str(J, "desc"); l.diff = J.get("diff").getAsInt(); l.minutes = J.get("minutes").getAsInt(); l.join = J.get("join").getAsInt(); JsonArray a = J.getAsJsonArray("area"); l.x0 = a.get(0).getAsInt(); l.z0 = a.get(1).getAsInt(); l.x1 = a.get(2).getAsInt(); l.z1 = a.get(3).getAsInt();
        for (JsonElement e : J.getAsJsonArray("spawns")) { JsonObject o = e.getAsJsonObject(); RaidData.Pt q = new RaidData.Pt(); q.p = pos(o.get("p")); q.name = str(o, "name"); q.yaw = o.get("yaw").getAsFloat(); l.spawns.add(q); }
        for (JsonElement e : J.getAsJsonArray("exits")) { JsonObject o = e.getAsJsonObject(); RaidData.Pt q = new RaidData.Pt(); q.p = pos(o.get("p")); q.name = str(o, "name"); q.type = str(o, "type"); q.param = o.get("param").getAsInt(); if (o.has("r")) q.r = o.get("r").getAsInt(); l.exits.add(q); }
        for (JsonElement e : J.getAsJsonArray("foes")) { JsonObject o = e.getAsJsonObject(); RaidData.Pt q = new RaidData.Pt(); q.p = pos(o.get("p")); q.what = str(o, "what"); q.n = o.get("n").getAsInt(); q.chance = o.get("ch").getAsInt(); l.foes.add(q); }
        return l;
    }
    /** локации старой карты 1800×1800 (−1024…1023) с заводскими названиями — в файл stalmaps_old.dat */
    private static void old(MinecraftServer s, RaidData d) {
        ListTag t = new ListTag(); for (Iterator<RaidData.Loc> i = d.locs.values().iterator(); i.hasNext(); ) { RaidData.Loc l = i.next(); if (OLD.contains(l.name) && l.x0 >= -1100 && l.x1 <= 1100 && l.z0 >= -1100 && l.z1 <= 1100) { t.add(l.save(true)); i.remove(); } }
        if (t.isEmpty()) return; try { CompoundTag c = new CompoundTag(); c.put("locs", t); NbtIo.writeCompressed(c, root(s).resolve("stalmaps_old.dat").toFile()); LOG.info("[карты] старых локаций убрано из рейдов: {} (вернуть — /maps old)", t.size()); } catch (IOException e) { LOG.error("[карты] не смог сохранить старые локации", e); for (Tag q : t) { RaidData.Loc l = RaidData.Loc.load((CompoundTag) q); d.locs.put(l.id, l); } }
    }
    private static void commands(RegisterCommandsEvent e) {
        var go = Commands.literal("go"); var reset = Commands.literal("reset");
        for (JsonElement m : INDEX) {
            String id = str(m.getAsJsonObject(), "id"); reset.then(Commands.literal(id).executes(c -> { Path f = root(c.getSource().getServer()).resolve("stalmaps.properties"); try { Properties p = props(f); p.setProperty(id, "0"); store(f, p); } catch (IOException x) { return 0; } c.getSource().sendSuccess(() -> Component.literal("Карта «" + str(m.getAsJsonObject(), "name") + "» будет положена заново при следующем запуске мира. Всё, что ты там менял, уйдёт в папку мира stalmaps_backup."), true); return 1; }));
            for (JsonElement l : json(id + "/raid.json").getAsJsonArray()) { JsonObject J = l.getAsJsonObject(); go.then(Commands.literal(str(J, "id").replaceFirst("^z_", "")).executes(c -> { ServerPlayer p = c.getSource().getPlayerOrException(); BlockPos b = pos(J.get("tp")); p.teleportTo(c.getSource().getServer().overworld(), b.getX() + .5, b.getY(), b.getZ() + .5, 0, 0); return 1; })); }
        }
        e.getDispatcher().register(Commands.literal("maps").requires(s -> s.hasPermission(2)).then(go).then(reset).then(Commands.literal("old").executes(c -> {
            MinecraftServer s = c.getSource().getServer(); File f = root(s).resolve("stalmaps_old.dat").toFile(); if (!f.exists()) { c.getSource().sendFailure(Component.literal("Старых локаций нет")); return 0; } RaidData d = RaidData.get(s); int n = 0;
            try { for (Tag q : NbtIo.readCompressed(f).getList("locs", 10)) { RaidData.Loc l = RaidData.Loc.load((CompoundTag) q); if (d.locs.putIfAbsent(l.id, l) == null) n++; } } catch (IOException x) { return 0; }
            ((net.minecraft.world.level.saveddata.SavedData) d).setDirty(); int k = n; c.getSource().sendSuccess(() -> Component.literal("Возвращено старых локаций: " + k), true); return n; })));
    }
}
