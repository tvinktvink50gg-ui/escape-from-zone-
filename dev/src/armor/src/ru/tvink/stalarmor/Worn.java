package ru.tvink.stalarmor;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;
import ru.stalker.stalinv.Extra;

import java.util.Map;
import java.util.WeakHashMap;
import java.util.concurrent.ConcurrentHashMap;

/** Какой броник надет: у игрока — ячейка stalinv, у НПС — его данные. Клиенты узнают по пакету. */
public final class Worn {
    private static final SimpleChannel NET = NetworkRegistry.newSimpleChannel(new ResourceLocation("stalarmor", "main"), () -> "1", v -> true, v -> true);
    private static final String KEY = "stalarmor";
    /** клиент: номер существа → ид броника */
    private static final Map<Integer, String> SEEN = new ConcurrentHashMap<>();
    private static final Map<Player, String> LAST = new WeakHashMap<>();

    record Pkt(int id, String vest) {
        void write(FriendlyByteBuf b) { b.writeVarInt(id); b.writeUtf(vest); }
        static Pkt read(FriendlyByteBuf b) { return new Pkt(b.readVarInt(), b.readUtf()); }
    }
    static void init() { NET.registerMessage(0, Pkt.class, Pkt::write, Pkt::read, (p, c) -> { c.get().enqueueWork(() -> { if (p.vest.isEmpty()) SEEN.remove(p.id); else SEEN.put(p.id, p.vest); }); c.get().setPacketHandled(true); }); }

    static boolean npc(Entity e) { return EntityType.getKey(e.getType()).getNamespace().equals("stalnpc"); }
    /** сервер: сам броник (менять на месте, потом save) */
    public static ItemStack get(LivingEntity e) {
        if (e instanceof Player p) { ItemStack s = Extra.get(p).getItem(Extra.VEST); return s.getItem() instanceof VestItem ? s : ItemStack.EMPTY; }
        CompoundTag t = e.getPersistentData(); return t.contains(KEY, 10) ? ItemStack.of(t.getCompound(KEY)) : ItemStack.EMPTY;
    }
    static void save(LivingEntity e, ItemStack s) {
        if (e instanceof Player p) { Extra.get(p).setItem(Extra.VEST, s); return; }
        if (s.isEmpty()) e.getPersistentData().put(KEY, new CompoundTag()); else e.getPersistentData().put(KEY, s.save(new CompoundTag()));
        NET.send(PacketDistributor.TRACKING_ENTITY.with(() -> e), new Pkt(e.getId(), id(s)));
    }
    static boolean asked(LivingEntity e) { return e.getPersistentData().contains(KEY, 10); }
    private static String id(ItemStack s) { return s.getItem() instanceof VestItem v ? v.v.id() : ""; }
    /** клиент */
    public static String seen(Entity e) { return SEEN.get(e.getId()); }
    public static void forget() { SEEN.clear(); }

    @SubscribeEvent public void track(PlayerEvent.StartTracking e) {
        if (!(e.getEntity() instanceof ServerPlayer to) || !(e.getTarget() instanceof LivingEntity l) || !(l instanceof Player) && !npc(l)) return;
        NET.send(PacketDistributor.PLAYER.with(() -> to), new Pkt(l.getId(), id(get(l))));
    }
    @SubscribeEvent public void tick(TickEvent.PlayerTickEvent e) {
        if (e.phase != TickEvent.Phase.END || !(e.player instanceof ServerPlayer p) || p.tickCount % 8 != 0) return;
        String now = id(get(p)); if (p.tickCount % 200 != 0 && now.equals(LAST.get(p))) return;
        LAST.put(p, now); NET.send(PacketDistributor.TRACKING_ENTITY_AND_SELF.with(() -> p), new Pkt(p.getId(), now));
    }
}
