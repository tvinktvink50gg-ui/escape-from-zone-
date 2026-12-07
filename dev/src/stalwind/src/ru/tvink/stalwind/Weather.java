package ru.tvink.stalwind;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

import java.util.HashMap;
import java.util.Map;
import java.util.function.Supplier;

/**
 * Серверная часть погоды. Ванильный дождь (идёт / не идёт, гроза) остаётся источником правды,
 * поверх него сервер раз в 20 тиков ведёт:
 *  - интенсивность 0..1 (морось ↔ обычный ↔ ливень), плавно ползущую к случайной цели; в грозу — ливень;
 *  - таймер капели после дождя: 3–4 минуты с момента окончания, сбрасывается, если дождь пошёл снова;
 * и рассылает это игрокам измерения одним маленьким пакетом. Ни одного перебора блоков на сервере.
 */
public final class Weather {
    private Weather() {}
    static final SimpleChannel NET = NetworkRegistry.newSimpleChannel(new ResourceLocation("stalwind", "weather"), () -> "1", v -> true, v -> true);
    private static final RandomSource R = RandomSource.create();

    static final class St { float inten = 0.4f, target = 0.4f; int next, dripLeft, dripTotal; boolean wasRain; }
    private static final Map<ResourceKey<Level>, St> STATE = new HashMap<>();

    static void register() { NET.registerMessage(0, Msg.class, Msg::enc, Msg::dec, Msg::handle); NET.registerMessage(1, Zones.ZMsg.class, Zones.ZMsg::enc, Zones.ZMsg::dec, Zones.ZMsg::handle); }

    static void serverTick(TickEvent.LevelTickEvent e) {
        if (e.phase != TickEvent.Phase.END || !(e.level instanceof ServerLevel sl) || sl.getGameTime() % 20 != 0) return;
        St s = STATE.computeIfAbsent(sl.dimension(), k -> new St());
        // Primal Winter в новом мире ставит «вечный снегопад» — возвращаем обычный цикл погоды
        if (sl.getLevelData() instanceof net.minecraft.world.level.storage.ServerLevelData d && d.isRaining() && d.getRainTime() > 1_000_000)
            sl.setWeatherParameters(0, 6000 + R.nextInt(6000), true, false);
        float rain = sl.getRainLevel(1f), thunder = sl.getThunderLevel(1f);
        if ((s.next -= 20) <= 0) {
            s.next = 400 + R.nextInt(1200);                 // смена режима раз в 20–80 с
            float x = R.nextFloat();
            s.target = thunder > 0.4f ? 0.8f + 0.2f * R.nextFloat()
                    : x < 0.35f ? 0.05f + 0.2f * R.nextFloat()   // морось
                    : x < 0.8f ? 0.3f + 0.35f * R.nextFloat()    // обычный
                    : 0.7f + 0.3f * R.nextFloat();               // ливень
        }
        s.inten += (s.target - s.inten) * 0.07f;             // ~0.0035 за тик — переход за полминуты-минуту
        if (rain > 0.2f) { s.wasRain = true; s.dripLeft = 0; }
        else if (s.wasRain) { s.wasRain = false; s.dripTotal = s.dripLeft = 3600 + R.nextInt(1201); }   // 3–4 минуты
        else if (s.dripLeft > 0) s.dripLeft = Math.max(0, s.dripLeft - 20);
        NET.send(PacketDistributor.DIMENSION.with(sl::dimension), new Msg(s.inten, rain, thunder, s.dripLeft, s.dripTotal));
    }

    public record Msg(float inten, float rain, float thunder, int dripLeft, int dripTotal) {
        static void enc(Msg m, FriendlyByteBuf b) { b.writeFloat(m.inten); b.writeFloat(m.rain); b.writeFloat(m.thunder); b.writeVarInt(m.dripLeft); b.writeVarInt(m.dripTotal); }
        static Msg dec(FriendlyByteBuf b) { return new Msg(b.readFloat(), b.readFloat(), b.readFloat(), b.readVarInt(), b.readVarInt()); }
        static void handle(Msg m, Supplier<NetworkEvent.Context> c) {
            c.get().enqueueWork(() -> net.minecraftforge.fml.DistExecutor.unsafeRunWhenOn(net.minecraftforge.api.distmarker.Dist.CLIENT, () -> () -> RainAudio.onServer(m)));
            c.get().setPacketHandled(true);
        }
    }
}
