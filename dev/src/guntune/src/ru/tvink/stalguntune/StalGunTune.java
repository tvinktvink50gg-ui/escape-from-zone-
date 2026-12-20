package ru.tvink.stalguntune;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.tacz.guns.api.TimelessAPI;
import com.tacz.guns.api.item.IGun;
import com.tacz.guns.resource.index.CommonGunIndex;
import com.tacz.guns.resource.modifier.AttachmentPropertyManager;
import com.tacz.guns.resource.pojo.data.gun.GunData;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.OnDatapackSyncEvent;
import net.minecraftforge.event.server.ServerStartedEvent;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLPaths;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;
import org.slf4j.LoggerFactory;
import org.slf4j.Logger;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.Supplier;

/** Настройка пушек TACZ прямо в игре (творческий режим). Сервер хранит значения в config/stalguntune.json и рассылает клиентам. */
@Mod("stalguntune")
public class StalGunTune {
    static final Logger LOG = LoggerFactory.getLogger("stalguntune");
    static final SimpleChannel CH = NetworkRegistry.newSimpleChannel(new ResourceLocation("stalguntune", "main"), () -> "1", v -> true, v -> true);
    static final Map<String, float[]> TUNED = new LinkedHashMap<>(), ORIG = new LinkedHashMap<>();
    static final Path FILE = FMLPaths.CONFIGDIR.get().resolve("stalguntune.json");

    /** op: 0 — применить, 1 — сбросить к паку; клиенту: v — значения, orig — значения пака. */
    public record Tune(String gun, byte op, float[] v) {}
    public record Sync(String gun, float[] v, float[] orig) {}

    public StalGunTune() {
        CH.registerMessage(0, Tune.class, (m, b) -> { b.writeUtf(m.gun()); b.writeByte(m.op()); wf(b, m.v()); },
                b -> new Tune(b.readUtf(), b.readByte(), rf(b)), StalGunTune::onTune);
        CH.registerMessage(1, Sync.class, (m, b) -> { b.writeUtf(m.gun()); wf(b, m.v()); wf(b, m.orig()); },
                b -> new Sync(b.readUtf(), rf(b), rf(b)), StalGunTune::onSync);
        MinecraftForge.EVENT_BUS.addListener((ServerStartedEvent e) -> { load(); reapply(); });
        MinecraftForge.EVENT_BUS.addListener(StalGunTune::onDatapack);
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> TuneClient::init);
    }

    static void wf(net.minecraft.network.FriendlyByteBuf b, float[] v) { for (int i = 0; i < Values.N; i++) b.writeFloat(v == null ? 0 : v[i]); }
    static float[] rf(net.minecraft.network.FriendlyByteBuf b) { float[] v = new float[Values.N]; for (int i = 0; i < Values.N; i++) v[i] = b.readFloat(); return v; }

    static GunData server(String gun) {
        return TimelessAPI.getCommonGunIndex(new ResourceLocation(gun)).map(CommonGunIndex::getGunData).orElse(null);
    }

    /** все копии данных пушки (у TACZ их может быть несколько: индекс сервера, общий менеджер, индекс клиента) */
    static java.util.List<GunData> all(String gun, GunData... more) {
        java.util.List<GunData> l = new java.util.ArrayList<>();
        java.util.function.Consumer<GunData> add = d -> { if (d != null && l.stream().noneMatch(e -> e == d)) l.add(d); };
        add.accept(server(gun));
        try { var gi = com.tacz.guns.resource.CommonAssetsManager.get().getGunIndex(new ResourceLocation(gun)); if (gi != null) add.accept(gi.getGunData()); } catch (Throwable ignored) {}
        try {
            var idx = TimelessAPI.getCommonGunIndex(new ResourceLocation(gun)).orElse(null);
            if (idx != null) add.accept(com.tacz.guns.resource.CommonAssetsManager.get().getGunData(idx.getPojo().getData()));
        } catch (Throwable ignored) {}
        for (GunData d : more) add.accept(d);
        return l;
    }

    static void onTune(Tune m, Supplier<NetworkEvent.Context> c) {
        ServerPlayer p = c.get().getSender();
        c.get().enqueueWork(() -> {
            if (p == null) return;
            MinecraftServer s = p.getServer();
            if (!p.isCreative() || (s != null && s.isDedicatedServer() && !p.hasPermissions(2))) {
                p.sendSystemMessage(Component.literal("Настройка оружия — только в творческом режиме (и оператору на сервере)")); return;
            }
            GunData d = server(m.gun());
            if (d == null) return;
            ORIG.computeIfAbsent(m.gun(), k -> Values.read(d));
            float[] v = m.op() == 1 ? ORIG.get(m.gun()).clone() : m.v();
            if (m.op() == 1) TUNED.remove(m.gun()); else TUNED.put(m.gun(), v.clone());
            for (GunData x : all(m.gun())) Values.apply(x, v);
            save(); refresh(s);
            CH.send(PacketDistributor.ALL.noArg(), new Sync(m.gun(), v, ORIG.get(m.gun())));
            LOG.info("{} {}: {}", p.getScoreboardName(), m.op() == 1 ? "сбросил" : "настроил", m.gun());
        });
        c.get().setPacketHandled(true);
    }

    static void onSync(Sync m, Supplier<NetworkEvent.Context> c) {
        c.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> TuneClient.sync(m.gun(), m.v(), m.orig())));
        c.get().setPacketHandled(true);
    }

    /** После перезагрузки паков (вход игрока, /reload, tacz reload на сервере) — вернуть свои значения и разослать. */
    static void onDatapack(OnDatapackSyncEvent e) {
        reapply();
        for (var en : TUNED.entrySet()) {
            Sync m = new Sync(en.getKey(), en.getValue(), ORIG.getOrDefault(en.getKey(), en.getValue()));
            if (e.getPlayer() != null) CH.send(PacketDistributor.PLAYER.with(e::getPlayer), m); else CH.send(PacketDistributor.ALL.noArg(), m);
        }
    }

    static void reapply() {
        for (var en : TUNED.entrySet()) {
            GunData d = server(en.getKey());
            if (d == null) continue;
            float[] cur = Values.read(d);
            if (!Values.same(cur, en.getValue())) { ORIG.put(en.getKey(), cur); for (GunData x : all(en.getKey())) Values.apply(x, en.getValue()); }
        }
    }

    /** Пересчитать кэш свойств TACZ у всех, кто держит пушку. */
    static void refresh(MinecraftServer s) {
        if (s == null) return;
        for (ServerPlayer pl : s.getPlayerList().getPlayers())
            if (IGun.getIGunOrNull(pl.getMainHandItem()) != null) AttachmentPropertyManager.postChangeEvent(pl, pl.getMainHandItem());
    }

    static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();

    static void save() {
        try {
            JsonObject o = new JsonObject(), t = new JsonObject(), g = new JsonObject();
            o.addProperty("_", "урон (ближний, спад по дальности — в той же пропорции), выстр./мин (не больше 1200), отдача вверх, отдача вбок, разброс от бедра, разброс в прицеле, пробитие брони 0..1, множитель в голову, скорость пули");
            TUNED.forEach((k, v) -> t.add(k, GSON.toJsonTree(v)));
            ORIG.forEach((k, v) -> { if (TUNED.containsKey(k)) g.add(k, GSON.toJsonTree(v)); });
            o.add("tuned", t); o.add("pack", g);
            Files.writeString(FILE, GSON.toJson(o), StandardCharsets.UTF_8);
        } catch (Exception e) { LOG.error("не записать {}", FILE, e); }
    }

    static void load() {
        TUNED.clear();
        try {
            if (!Files.exists(FILE)) return;
            JsonObject o = JsonParser.parseString(Files.readString(FILE, StandardCharsets.UTF_8)).getAsJsonObject();
            if (o.has("tuned")) o.getAsJsonObject("tuned").entrySet().forEach(en -> {
                float[] a = GSON.fromJson(en.getValue(), float[].class);
                if (a.length < Values.N) { GunData d = server(en.getKey()); float[] b = d != null ? Values.read(d) : new float[Values.N]; System.arraycopy(a, 0, b, 0, a.length); a = b; }
                TUNED.put(en.getKey(), a);
            });
        } catch (Exception e) { LOG.error("не прочитать {}", FILE, e); }
    }
}
