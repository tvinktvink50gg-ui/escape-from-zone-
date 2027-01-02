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
    private static final SimpleChannel NET = NetworkRegistry.newSimpleChannel(new ResourceLocation("stalarmor", "main"), () -> "4", v -> true, v -> true);
    /** что надето на существе: ид или "" */
    public record Set(String vest, String mask, String helmet, String rig, String bag) { static final Set NONE = new Set("", "", "", "", ""); boolean empty() { return vest.isEmpty() && rig.isEmpty() && mask.isEmpty() && helmet.isEmpty() && bag.isEmpty(); } }
    static final String VEST = "stalarmor", MASK = "stalarmor_mask", HELMET = "stalarmor_helmet", RIG = "stalarmor_rig", BAG = "stalarmor_bag"; private static final String CORPSE = "stalarmor_corpse";
    /** клиент: номер существа → снаряжение */
    private static final Map<Integer, Set> SEEN = new ConcurrentHashMap<>();
    private static final Map<Player, Set> LAST = new WeakHashMap<>();

    record Pkt(int id, Set s) {
        void write(FriendlyByteBuf b) { b.writeVarInt(id); b.writeUtf(s.vest); b.writeUtf(s.mask); b.writeUtf(s.helmet); b.writeUtf(s.rig); b.writeUtf(s.bag); }
        static Pkt read(FriendlyByteBuf b) { return new Pkt(b.readVarInt(), new Set(b.readUtf(), b.readUtf(), b.readUtf(), b.readUtf(), b.readUtf())); }
    }
    static void init() { NET.registerMessage(0, Pkt.class, Pkt::write, Pkt::read, (p, c) -> { c.get().enqueueWork(() -> { if (p.s.empty()) SEEN.remove(p.id); else SEEN.put(p.id, p.s); }); c.get().setPacketHandled(true); }); }

    static boolean npc(Entity e) { return EntityType.getKey(e.getType()).getNamespace().equals("stalnpc"); }
    private static int slot(String key) { return key.equals(VEST) ? Extra.VEST : key.equals(MASK) ? Extra.MASK : key.equals(RIG) ? Extra.RIG : key.equals(BAG) ? Extra.PACK : Extra.HELMET; }
    /** сервер: сама вещь (менять на месте, потом save) */
    static ItemStack get(LivingEntity e, String key) {
        if (e instanceof Player p) { ItemStack s = Extra.get(p).getItem(slot(key)); return s.getItem() instanceof VestItem || s.getItem() instanceof GearItem || s.getItem() instanceof BagItem ? s : ItemStack.EMPTY; }
        CompoundTag t = e.getPersistentData(); return t.contains(key, 10) ? ItemStack.of(t.getCompound(key)) : ItemStack.EMPTY;
    }
    public static ItemStack get(LivingEntity e) { return get(e, VEST); }
    static void save(LivingEntity e, String key, ItemStack s) {
        if (e instanceof Player p) { Extra.get(p).setItem(slot(key), s); return; }
        e.getPersistentData().put(key, s.isEmpty() ? new CompoundTag() : s.save(new CompoundTag())); NET.send(PacketDistributor.TRACKING_ENTITY.with(() -> e), new Pkt(e.getId(), set(e)));
    }
    static void save(LivingEntity e, ItemStack s) { save(e, VEST, s); }
    static boolean asked(LivingEntity e, String key) { return e.getPersistentData().contains(key, 10); }
    private static String id(ItemStack s) { return s.getItem() instanceof VestItem v ? v.v.id() : s.getItem() instanceof GearItem g ? g.g.id() : s.getItem() instanceof BagItem b ? b.b.id() : ""; }
    static Set set(LivingEntity e) { return new Set(id(get(e, VEST)), id(get(e, MASK)), id(get(e, HELMET)), id(get(e, RIG)), id(get(e, BAG))); }
    /** клиент */
    public static Set seen(Entity e) { return SEEN.get(e.getId()); }
    public static void forget() { SEEN.clear(); }

    @SubscribeEvent public void track(PlayerEvent.StartTracking e) {
        if (!(e.getEntity() instanceof ServerPlayer to)) return; Entity t = e.getTarget(); Set s;
        if (t instanceof LivingEntity l && (l instanceof Player || npc(l))) s = set(l); else if (corpse(t)) { CompoundTag c = t.getPersistentData().getCompound(CORPSE); s = new Set(c.getString("v"), c.getString("m"), c.getString("h"), c.getString("r"), c.getString("b")); if (s.empty()) return; } else return;
        NET.send(PacketDistributor.PLAYER.with(() -> to), new Pkt(t.getId(), s));
    }
    @SubscribeEvent public void tick(TickEvent.PlayerTickEvent e) {
        if (e.phase != TickEvent.Phase.END || !(e.player instanceof ServerPlayer p) || p.tickCount % 8 != 0) return;
        Set now = set(p); if (p.tickCount % 200 != 0 && now.equals(LAST.get(p))) return;
        LAST.put(p, now); NET.send(PacketDistributor.TRACKING_ENTITY_AND_SELF.with(() -> p), new Pkt(p.getId(), now));
    }

    // ------------------------------------------------------------ тело лежит в том, в чём погиб
    private static boolean corpse(Entity e) { return EntityType.getKey(e.getType()).toString().equals("corpse:corpse"); }
    private record Death(net.minecraft.world.phys.Vec3 at, long time, Set s) {}
    private static final java.util.List<Death> DEATHS = new java.util.ArrayList<>();
    @SubscribeEvent(priority = net.minecraftforge.eventbus.api.EventPriority.HIGHEST) public void death(net.minecraftforge.event.entity.living.LivingDeathEvent e) {
        LivingEntity l = e.getEntity(); if (l.level().isClientSide || !(l instanceof Player) && !npc(l)) return; Set s = set(l); long t = l.level().getGameTime(); DEATHS.removeIf(d -> Math.abs(t - d.time) > 100); if (!s.empty()) DEATHS.add(new Death(l.position(), t, s));
    }
    @SubscribeEvent public void lies(net.minecraftforge.event.entity.EntityJoinLevelEvent e) {
        Entity c = e.getEntity(); if (e.getLevel().isClientSide || !corpse(c) || c.getPersistentData().contains(CORPSE) || e.loadedFromDisk()) return; long t = c.level().getGameTime(); Death b = null;
        for (Death d : DEATHS) if (Math.abs(t - d.time) <= 60 && d.at.distanceToSqr(c.position()) < 6 && (b == null || d.at.distanceToSqr(c.position()) < b.at.distanceToSqr(c.position()))) b = d;
        if (b == null) return; DEATHS.remove(b); CompoundTag n = new CompoundTag(); n.putString("v", b.s.vest); n.putString("m", b.s.mask); n.putString("h", b.s.helmet); n.putString("r", b.s.rig); n.putString("b", b.s.bag); c.getPersistentData().put(CORPSE, n);
    }
}
