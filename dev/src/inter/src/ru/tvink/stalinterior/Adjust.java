package ru.tvink.stalinterior;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.PacketDistributor;

import java.util.*;
import java.util.function.Supplier;

/** Окно точной установки свободного декора: двигать по пикселю, поворачивать, менять высоту; «Готово» / «Отмена». */
public final class Adjust {
    private Adjust() {}
    public static final float[] SY = {1f, 5f / 6f, 0.8f, 1.25f};
    public static final String[] SY_NAMES = {"как есть", "3 → 2.5", "2.5 → 2", "2 → 2.5"};

    static final class Pending { int id; boolean fresh; CompoundTag snap; Vec3 pos0; }
    static final Map<UUID, Pending> PEND = new HashMap<>();

    public static void start(ServerPlayer pl, DecorEntity e, boolean fresh) {
        Pending p = new Pending(); p.id = e.getId(); p.fresh = fresh; p.snap = e.pack(); p.pos0 = e.position();
        PEND.put(pl.getUUID(), p);
        Reg.NET.send(PacketDistributor.PLAYER.with(() -> pl), new Open(e.getId()));
    }

    static BlockState rotate(BlockState s) {
        for (Property<?> pr : s.getProperties())
            if (pr instanceof DirectionProperty dp) {
                Direction d = s.getValue(dp);
                if (d.getAxis().isHorizontal() && dp.getPossibleValues().contains(d.getClockWise())) return s.setValue(dp, d.getClockWise());
            }
        return s.rotate(net.minecraft.world.level.block.Rotation.CLOCKWISE_90);
    }

    static void op(ServerPlayer pl, int op, int a) {
        Pending p = PEND.get(pl.getUUID());
        if (p == null) return;
        if (!(pl.level().getEntity(p.id) instanceof DecorEntity e) || e.isRemoved()) { PEND.remove(pl.getUUID()); return; }
        if (pl.distanceToSqr(e) > 20 * 20) { PEND.remove(pl.getUUID()); return; }
        switch (op) {
            case 0 -> {
                Direction d = Direction.from3DDataValue(a >> 4); int step = a & 15;
                Vec3 n = e.position().add(d.getStepX() * step / 16.0, d.getStepY() * step / 16.0, d.getStepZ() * step / 16.0);
                if (n.distanceTo(p.pos0) > 6) { Tools.msg(pl, "Слишком далеко от места установки"); return; }
                e.setPos(n);
            }
            case 1 -> {
                for (int i = 0; i < e.st.size(); i++) {
                    e.st.set(i, rotate(e.st.get(i)));
                    BlockPos r = e.rel.get(i); e.rel.set(i, new BlockPos(-r.getZ(), r.getY(), r.getX()));
                }
                e.sync();
            }
            case 2 -> { e.sy = SY[Math.floorMod(a, SY.length)]; e.sync(); }
            case 3 -> PEND.remove(pl.getUUID());
            case 4 -> {
                PEND.remove(pl.getUUID());
                if (p.fresh) {
                    e.discard();
                    if (!pl.getAbilities().instabuild && !e.item.isEmpty() && !pl.getInventory().add(e.item.copy())) pl.drop(e.item.copy(), false);
                    Tools.msg(pl, "Установка отменена");
                } else { e.unpack(p.snap); e.sync(); e.setPos(p.pos0); Tools.msg(pl, "Изменения отменены"); }
            }
            default -> {}
        }
    }

    // ---- пакеты
    public record Open(int id) {
        static void enc(Open m, FriendlyByteBuf b) { b.writeVarInt(m.id); }
        static Open dec(FriendlyByteBuf b) { return new Open(b.readVarInt()); }
        static void handle(Open m, Supplier<NetworkEvent.Context> ctx) {
            ctx.get().enqueueWork(() -> net.minecraftforge.fml.DistExecutor.unsafeRunWhenOn(net.minecraftforge.api.distmarker.Dist.CLIENT,
                    () -> () -> ru.tvink.stalinterior.client.AdjustScreen.open(m.id)));
            ctx.get().setPacketHandled(true);
        }
    }

    public record Op(int op, int a) {
        static void enc(Op m, FriendlyByteBuf b) { b.writeVarInt(m.op); b.writeVarInt(m.a); }
        static Op dec(FriendlyByteBuf b) { return new Op(b.readVarInt(), b.readVarInt()); }
        static void handle(Op m, Supplier<NetworkEvent.Context> ctx) {
            ctx.get().enqueueWork(() -> { ServerPlayer p = ctx.get().getSender(); if (p != null) Adjust.op(p, m.op, m.a); });
            ctx.get().setPacketHandled(true);
        }
    }
}
