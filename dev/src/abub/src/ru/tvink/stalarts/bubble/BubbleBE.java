package ru.tvink.stalarts.bubble;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

import java.util.List;

/** Пузырь: хранит точку выхода; сервер раз в 5 тиков ищет, кто внутри сферы, и переносит. */
public class BubbleBE extends BlockEntity {
    public static final java.util.Set<BubbleBE> CLIENT = java.util.Collections.newSetFromMap(new java.util.concurrent.ConcurrentHashMap<>());
    BlockPos target;
    static final java.util.Map<Entity, Long> CD = new java.util.WeakHashMap<>();
    public BubbleBE(BlockPos p, BlockState s) { super(Bubble.BE.get(), p, s); }

    public BlockPos target() { return target; }
    void setTarget(BlockPos t) { target = t; setChanged(); if (level != null) level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 3); }

    static void serverTick(Level lv, BlockPos p, BlockState s, BubbleBE be) {
        if (be.target == null || ((lv.getGameTime() + p.hashCode()) % 5) != 0) return;
        double cx = p.getX() + 0.5, cy = p.getY() + 0.5 + Bubble.LIFT, cz = p.getZ() + 0.5, rr = Bubble.R - 0.2;
        // радиус пульсирует 0.8–1.3: ловим по среднему 1.0
        List<Entity> in = lv.getEntitiesOfClass(Entity.class, new AABB(cx - rr, cy - rr, cz - rr, cx + rr, cy + rr, cz + rr),
                e -> e.isAlive() && !e.isSpectator() && !e.isPassenger() && e.getBoundingBox().getCenter().distanceToSqr(cx, cy, cz) < rr * rr);
        if (in.isEmpty()) return;
        ServerLevel sl = (ServerLevel) lv; long now = lv.getGameTime();
        double tx = be.target.getX() + 0.5, ty = be.target.getY(), tz = be.target.getZ() + 0.5;
        for (int i = 0; i < in.size(); i++) {
            Entity e = in.get(i);
            Long cd = CD.get(e);
            if (cd != null && cd > now) continue;
            CD.put(e, now + 60);
            sl.playSound(null, cx, cy, cz, SoundEvents.ENDERMAN_TELEPORT, SoundSource.BLOCKS, 0.8f, 0.6f);
            if (e instanceof ServerPlayer sp) sp.connection.teleport(tx, ty, tz, sp.getYRot(), sp.getXRot());
            else e.teleportTo(tx, ty, tz);
            e.setDeltaMovement(0, 0, 0); e.fallDistance = 0;
            sl.playSound(null, tx, ty, tz, SoundEvents.ENDERMAN_TELEPORT, SoundSource.BLOCKS, 0.8f, 0.8f);
        }
    }

    public void onLoad() { if (level != null && level.isClientSide) CLIENT.add(this); }
    @Override public void setRemoved() { super.setRemoved(); CLIENT.remove(this); }
    public void onChunkUnloaded() { CLIENT.remove(this); }

    @Override protected void saveAdditional(CompoundTag t) { super.saveAdditional(t); if (target != null) t.putLong("to", target.asLong()); }
    @Override public void load(CompoundTag t) { super.load(t); target = t.contains("to") ? BlockPos.of(t.getLong("to")) : null; }
    @Override public CompoundTag getUpdateTag() { return saveWithoutMetadata(); }
    @Override public Packet<ClientGamePacketListener> getUpdatePacket() { return ClientboundBlockEntityDataPacket.create(this); }
    public AABB getRenderBoundingBox() { return new AABB(worldPosition).inflate(3.5, 6, 3.5); }
}
