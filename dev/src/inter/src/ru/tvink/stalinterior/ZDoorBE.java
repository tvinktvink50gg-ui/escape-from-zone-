package ru.tvink.stalinterior;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.PacketDistributor;

import java.util.function.Supplier;

public class ZDoorBE extends BlockEntity {
    public boolean open;
    public float angle, prevAngle;
    /** материал вставки над дверью (закрывает просвет до потолка), null — пусто, можно ставить маленькие блоки */
    public BlockState top;

    public void setTop(BlockState st) {
        top = st; setChanged();
        if (level != null) level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 3);
    }

    public ZDoorBE(BlockPos p, BlockState s) { super(Reg.DOOR_BE.get(), p, s); }

    void toggle() {
        open = !open;
        setChanged();
        if (level instanceof ServerLevel sl) {
            Reg.NET.send(PacketDistributor.TRACKING_CHUNK.with(() -> sl.getChunkAt(worldPosition)), new Msg(worldPosition, open));
            level.playSound(null, worldPosition.above(), open ? SoundEvents.WOODEN_DOOR_OPEN : SoundEvents.WOODEN_DOOR_CLOSE, SoundSource.BLOCKS, 1f, 0.9f + level.random.nextFloat() * 0.1f);
        }
    }

    void clientTick() {
        prevAngle = angle;
        float t = open ? 90f : 0f;
        if (angle < t) angle = Math.min(t, angle + 11f);
        else if (angle > t) angle = Math.max(t, angle - 11f);
    }

    @Override public void load(CompoundTag t) {
        super.load(t); open = t.getBoolean("open");
        top = t.contains("top") ? net.minecraft.nbt.NbtUtils.readBlockState(net.minecraft.core.registries.BuiltInRegistries.BLOCK.asLookup(), t.getCompound("top")) : null;
        if (top != null && top.isAir()) top = null;
    }
    @Override protected void saveAdditional(CompoundTag t) { super.saveAdditional(t); t.putBoolean("open", open); if (top != null) t.put("top", net.minecraft.nbt.NbtUtils.writeBlockState(top)); }
    @Override public CompoundTag getUpdateTag() { CompoundTag t = super.getUpdateTag(); saveAdditional(t); return t; }
    public void handleUpdateTag(CompoundTag t) { load(t); angle = prevAngle = open ? 90 : 0; }
    @Override public net.minecraft.network.protocol.Packet<net.minecraft.network.protocol.game.ClientGamePacketListener> getUpdatePacket() {
        return net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket.create(this);
    }
    public void onDataPacket(net.minecraft.network.Connection net, net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket pkt) {
        boolean o = open; CompoundTag t = pkt.getTag(); if (t != null) load(t); open = o;   // положение створки шлёт Msg
    }

    public AABB getRenderBoundingBox() { return new AABB(worldPosition.offset(-1, 0, -1), worldPosition.offset(2, 3, 2)); }

    public record Msg(BlockPos pos, boolean open) {
        static void enc(Msg m, FriendlyByteBuf b) { b.writeBlockPos(m.pos); b.writeBoolean(m.open); }
        static Msg dec(FriendlyByteBuf b) { return new Msg(b.readBlockPos(), b.readBoolean()); }
        static void handle(Msg m, Supplier<NetworkEvent.Context> c) {
            c.get().enqueueWork(() -> net.minecraftforge.fml.DistExecutor.unsafeRunWhenOn(net.minecraftforge.api.distmarker.Dist.CLIENT, () -> () -> {
                var lv = net.minecraft.client.Minecraft.getInstance().level;
                if (lv != null && lv.getBlockEntity(m.pos) instanceof ZDoorBE be) be.open = m.open;
            }));
            c.get().setPacketHandled(true);
        }
    }
}
