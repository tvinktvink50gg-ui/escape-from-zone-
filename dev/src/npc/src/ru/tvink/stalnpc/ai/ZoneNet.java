package ru.tvink.stalnpc.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;
import net.minecraftforge.registries.ForgeRegistries;
import ru.tvink.stalnpc.NpcAccess;
import ru.tvink.stalnpc.NpcEntity;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;
import java.util.function.Supplier;

/**
 * Сеть меню «Зоны патруля»: сервер присылает список отрядов и зон (ListPkt), клиент — правки (EditPkt).
 * Править может тот же, кто настраивает НПС: творческий режим или оператор.
 */
@Mod.EventBusSubscriber(modid = "stalnpc", bus = Mod.EventBusSubscriber.Bus.MOD)
public final class ZoneNet {
    private ZoneNet() {}
    static final String V = "2";
    public static SimpleChannel CH;
    public static final String TOOL = "stalnpc:npc_tool";
    public static final String SEL = "stal_zone_squad";

    @SubscribeEvent
    public static void setup(FMLCommonSetupEvent e) {
        e.enqueueWork(() -> {
            CH = NetworkRegistry.newSimpleChannel(new ResourceLocation("stalnpc", "zones"), () -> V,
                    NetworkRegistry.acceptMissingOr(V), NetworkRegistry.acceptMissingOr(V));
            CH.registerMessage(0, ListPkt.class, ListPkt::write, ListPkt::read, ZoneNet::onList, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
            CH.registerMessage(1, EditPkt.class, EditPkt::write, EditPkt::read, ZoneNet::onEdit, Optional.of(NetworkDirection.PLAY_TO_SERVER));
            CH.registerMessage(3, SmokePkt.class, SmokePkt::write, SmokePkt::read, ZoneNet::onSmoke, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
            CH.registerMessage(4, AnimPkt.class, AnimPkt::write, AnimPkt::read, ZoneNet::onAnim, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
            CH.registerMessage(2, FlashPkt.class, FlashPkt::write, FlashPkt::read, ZoneNet::onFlash, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
        });
    }

    public static boolean isTool(ItemStack s) {
        if (s.isEmpty()) return false;
        ResourceLocation k = ForgeRegistries.ITEMS.getKey(s.getItem());
        return k != null && k.toString().equals(TOOL);
    }

    public static ItemStack heldTool(net.minecraft.world.entity.player.Player p) {
        if (isTool(p.getMainHandItem())) return p.getMainHandItem();
        if (isTool(p.getOffhandItem())) return p.getOffhandItem();
        return ItemStack.EMPTY;
    }

    public static String selected(net.minecraft.world.entity.player.Player p) {
        ItemStack s = heldTool(p);
        return s.isEmpty() || s.getTag() == null ? "" : s.getTag().getString(SEL);
    }

    // ============================================================================================ пакеты
    public static final class Entry {
        public String name; public boolean zone, here; public BlockPos center = BlockPos.ZERO; public int radius, members;
        public BlockPos camp;                                       // null — ночлега нет
        public final List<BlockPos> points = new ArrayList<>();
    }

    public static final class ListPkt {
        public boolean open;
        public String selected = "", status = "";
        public BlockPos me = BlockPos.ZERO;
        public final List<Entry> list = new ArrayList<>();
        public final float[] cfg = new float[ZoneOps.CFG.length];

        void write(FriendlyByteBuf b) {
            b.writeBoolean(open); b.writeUtf(selected); b.writeUtf(status); b.writeBlockPos(me);
            b.writeVarInt(list.size());
            for (Entry e : list) {
                b.writeUtf(e.name); b.writeBoolean(e.zone); b.writeBoolean(e.here); b.writeBlockPos(e.center);
                b.writeVarInt(e.radius); b.writeVarInt(e.members);
                b.writeVarInt(e.points.size()); for (BlockPos p : e.points) b.writeBlockPos(p);
                b.writeBoolean(e.camp != null); if (e.camp != null) b.writeBlockPos(e.camp);
            }
            for (float f : cfg) b.writeFloat(f);
        }
        static ListPkt read(FriendlyByteBuf b) {
            ListPkt p = new ListPkt();
            p.open = b.readBoolean(); p.selected = b.readUtf(); p.status = b.readUtf(); p.me = b.readBlockPos();
            int n = b.readVarInt();
            for (int i = 0; i < n; i++) {
                Entry e = new Entry();
                e.name = b.readUtf(); e.zone = b.readBoolean(); e.here = b.readBoolean(); e.center = b.readBlockPos();
                e.radius = b.readVarInt(); e.members = b.readVarInt();
                int m = b.readVarInt(); for (int j = 0; j < m; j++) e.points.add(b.readBlockPos());
                if (b.readBoolean()) e.camp = b.readBlockPos();
                p.list.add(e);
            }
            for (int i = 0; i < p.cfg.length; i++) p.cfg[i] = b.readFloat();
            return p;
        }
    }

    /** op: create(a=радиус) center radius(a) point delpoint(a=№) clear home(a=радиус) select cfg(squad=ключ, f) refresh */
    public static final class EditPkt {
        public String op, squad; public int a; public float f;
        public EditPkt(String op, String squad, int a, float f) { this.op = op; this.squad = squad == null ? "" : squad; this.a = a; this.f = f; }
        void write(FriendlyByteBuf b) { b.writeUtf(op); b.writeUtf(squad); b.writeVarInt(a); b.writeFloat(f); }
        static EditPkt read(FriendlyByteBuf b) { return new EditPkt(b.readUtf(64), b.readUtf(128), b.readVarInt(), b.readFloat()); }
    }

    // ============================================================================================ сервер
    public static void sendList(ServerPlayer p, boolean open, String status) {
        if (CH == null) return;
        ServerLevel lv = p.serverLevel();
        ListPkt k = new ListPkt();
        k.open = open; k.status = status == null ? "" : status; k.me = p.blockPosition(); k.selected = selected(p);
        String dim = lv.dimension().location().toString();
        Map<String, Entry> m = new TreeMap<>(String.CASE_INSENSITIVE_ORDER);
        for (var z : ZoneData.get(p.server).squads.entrySet()) {
            Entry e = new Entry(); Zone zn = z.getValue();
            e.name = z.getKey(); e.zone = true; e.here = zn.dim.equals(dim); e.center = zn.center; e.radius = zn.radius;
            e.points.addAll(zn.points); e.camp = zn.camp;
            if (e.here) e.members = ZoneData.members(lv, e.name, Vec3.atCenterOf(zn.center), zn.radius + 64).size();
            m.put(e.name, e);
        }
        for (NpcEntity n : lv.getEntitiesOfClass(NpcEntity.class, new AABB(p.blockPosition()).inflate(160, 64, 160))) {
            String s = n.getSquad();
            if (s == null || s.isEmpty() || m.containsKey(s)) { continue; }
            Entry e = new Entry(); e.name = s; e.here = true;
            e.members = ZoneData.members(lv, s, n.position(), 96).size();
            m.put(s, e);
        }
        k.list.addAll(m.values());
        for (int i = 0; i < ZoneOps.CFG.length; i++) k.cfg[i] = ZoneOps.cfgGet(ZoneOps.CFG[i]);
        CH.send(PacketDistributor.PLAYER.with(() -> p), k);
    }

    static void onEdit(EditPkt k, Supplier<NetworkEvent.Context> ctx) {
        ctx.get().enqueueWork(() -> {
            ServerPlayer p = ctx.get().getSender();
            if (p == null) return;
            if (!NpcAccess.canEdit(p)) { p.displayClientMessage(Component.literal("§cЗоны патруля правят только в творческом режиме или операторы"), true); return; }
            ServerLevel lv = p.serverLevel();
            String s = k.squad.trim();
            if (s.length() > 48) s = s.substring(0, 48);
            String msg = "";
            switch (k.op) {
                case "create" -> { if (!s.isEmpty()) { msg = ZoneOps.create(lv, s, p.blockPosition(), Math.max(4, Math.min(256, k.a))); select(p, s); } }
                case "center" -> msg = ZoneOps.center(lv, s, p.blockPosition());
                case "radius" -> msg = ZoneOps.radius(lv, s, k.a);
                case "point" -> msg = ZoneOps.point(lv, s, p.blockPosition());
                case "delpoint" -> msg = ZoneOps.delPoint(lv, s, k.a);
                case "clear" -> msg = ZoneOps.clear(lv, s);
                case "camp" -> msg = ZoneOps.camp(lv, s, p.blockPosition(), k.a == 1);
                case "home" -> msg = ZoneOps.home(lv, p.position(), Math.max(1, Math.min(64, k.a)));
                case "select" -> { select(p, s); msg = s.isEmpty() ? "" : "Выбран отряд «" + s + "»: Shift+ПКМ Настройщиком по земле — точка маршрута"; }
                case "cfg" -> { ZoneOps.cfgSet(s, k.f); msg = ""; }
                default -> {}
            }
            sendList(p, false, msg);
        });
        ctx.get().setPacketHandled(true);
    }

    static void select(ServerPlayer p, String s) {
        ItemStack t = heldTool(p);
        if (t.isEmpty()) return;
        if (s.isEmpty()) { if (t.getTag() != null) t.getTag().remove(SEL); }
        else t.getOrCreateTag().putString(SEL, s);
    }

    /** вспышка светошумовой: сила 0..1 и длительность — клиент рисует белый экран */
    public record FlashPkt(float k, int ticks) {
        void write(FriendlyByteBuf b) { b.writeFloat(k); b.writeVarInt(ticks); }
        static FlashPkt read(FriendlyByteBuf b) { return new FlashPkt(b.readFloat(), b.readVarInt()); }
    }

    /** что НПС делает телом (NpcPose.state/flags), в кого целится (−1 — просто куда смотрит), сколько тиков перезаряжается */
    public record AnimPkt(int id, int state, int flags, int target, int len) {
        void write(FriendlyByteBuf b) { b.writeVarInt(id); b.writeByte(state); b.writeByte(flags); b.writeVarInt(target + 1); b.writeByte(Math.min(120, len)); }
        static AnimPkt read(FriendlyByteBuf b) { return new AnimPkt(b.readVarInt(), b.readUnsignedByte(), b.readUnsignedByte(), b.readVarInt() - 1, b.readUnsignedByte()); }
    }
    static void anim(NpcEntity n, AnimPkt k) { if (CH != null) CH.send(PacketDistributor.TRACKING_ENTITY.with(() -> n), k); }
    static void anim(ServerPlayer p, AnimPkt k) { if (CH != null) CH.send(PacketDistributor.PLAYER.with(() -> p), k); }
    static void onAnim(AnimPkt k, Supplier<NetworkEvent.Context> ctx) {
        ctx.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalnpc.ai.client.NpcAnim.receive(k)));
        ctx.get().setPacketHandled(true);
    }

    /** дымовая завеса: клиент сам рисует облако частиц */
    public record SmokePkt(double x, double y, double z, float r, int ticks) {
        void write(FriendlyByteBuf b) { b.writeDouble(x); b.writeDouble(y); b.writeDouble(z); b.writeFloat(r); b.writeVarInt(ticks); }
        static SmokePkt read(FriendlyByteBuf b) { return new SmokePkt(b.readDouble(), b.readDouble(), b.readDouble(), b.readFloat(), b.readVarInt()); }
    }

    public static void smoke(ServerPlayer p, Vec3 c, float r, int ticks) {
        if (CH != null) CH.send(PacketDistributor.PLAYER.with(() -> p), new SmokePkt(c.x, c.y, c.z, r, ticks));
    }

    static void onSmoke(SmokePkt k, Supplier<NetworkEvent.Context> ctx) {
        ctx.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalnpc.ai.client.SmokeClient.add(k.x(), k.y(), k.z(), k.r(), k.ticks())));
        ctx.get().setPacketHandled(true);
    }

    public static void flash(ServerPlayer p, float k, int ticks) {
        if (CH != null) CH.send(PacketDistributor.PLAYER.with(() -> p), new FlashPkt(k, ticks));
    }

    static void onFlash(FlashPkt k, Supplier<NetworkEvent.Context> ctx) {
        ctx.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalnpc.ai.client.FlashOverlay.flash(k.k(), k.ticks())));
        ctx.get().setPacketHandled(true);
    }

    // ============================================================================================ клиент
    static void onList(ListPkt k, Supplier<NetworkEvent.Context> ctx) {
        ctx.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalnpc.ai.client.ZoneScreen.receive(k)));
        ctx.get().setPacketHandled(true);
    }

    public static void send(EditPkt k) { if (CH != null) CH.sendToServer(k); }
}
