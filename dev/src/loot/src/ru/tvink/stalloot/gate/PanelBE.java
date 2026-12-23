package ru.tvink.stalloot.gate;

import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.*;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

public class PanelBE extends BlockEntity {
    BlockPos off; public long pressed = -100;                                      // off — где шлюз относительно пульта; pressed — когда нажали (для движения кнопки, на клиенте)
    public PanelBE(BlockPos p, BlockState s) { super(Gates.PANEL_BE.get(), p, s); }
    public GateBE gate() { if (off == null || level == null) return null; BlockPos p = worldPosition.offset(off); return level.isLoaded(p) && level.getBlockEntity(p) instanceof GateBE g && g.isCore() ? g : null; }
    void link(GateBE g) { off = g == null ? null : g.getBlockPos().subtract(worldPosition); setChanged(); level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 2); }
    @Override protected void saveAdditional(CompoundTag n) { super.saveAdditional(n); if (off != null) n.putIntArray("gate", new int[]{off.getX(), off.getY(), off.getZ()}); }
    @Override public void load(CompoundTag n) { super.load(n); int[] a = n.getIntArray("gate"); off = a.length == 3 ? new BlockPos(a[0], a[1], a[2]) : null; }
    @Override public CompoundTag getUpdateTag() { return saveWithoutMetadata(); } @Override public Packet<ClientGamePacketListener> getUpdatePacket() { return ClientboundBlockEntityDataPacket.create(this); }
}
