package ru.tvink.stalinterior;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.client.model.data.ModelData;
import net.minecraftforge.client.model.data.ModelProperty;

/** Хранит «оригинальный» блок для тонкой стены и сдвинутого декора, плюс смещение в пикселях. */
public class MimicBE extends BlockEntity {
    public static final ModelProperty<BlockState> MIMIC = new ModelProperty<>();
    public static final ModelProperty<int[]> OFFSET = new ModelProperty<>();
    public static final ModelProperty<float[]> SCALE = new ModelProperty<>();
    public static final int AUTO = -999;
    public BlockState mimic = Blocks.STONE.defaultBlockState();
    public int ox, oy, oz;
    /** растяжение по высоте и опорная высота (px от низа клетки, AUTO — низ модели) */
    public float sy = 1f; public int py = AUTO;
    public boolean trivial() { return ox == 0 && oy == 0 && oz == 0 && Math.abs(sy - 1f) < 1e-4; }

    public MimicBE(BlockPos p, BlockState s) { super(Reg.MIMIC_BE.get(), p, s); }

    public void set(BlockState m, int x, int y, int z) { set(m, x, y, z, sy, py); }
    public void set(BlockState m, int x, int y, int z, float s, int piv) {
        mimic = m; ox = x; oy = y; oz = z; sy = s; py = piv; setChanged();
        if (level != null) level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 3);
    }

    @Override public void load(CompoundTag t) {
        super.load(t);
        if (t.contains("mimic")) mimic = NbtUtils.readBlockState(BuiltInRegistries.BLOCK.asLookup(), t.getCompound("mimic"));
        ox = t.getInt("ox"); oy = t.getInt("oy"); oz = t.getInt("oz");
        sy = t.contains("sy") ? t.getFloat("sy") : 1f; py = t.contains("py") ? t.getInt("py") : AUTO;
        if (level != null && level.isClientSide) {
            ((net.minecraftforge.common.extensions.IForgeBlockEntity) (Object) this).requestModelDataUpdate();
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 8);
        }
    }

    @Override protected void saveAdditional(CompoundTag t) {
        super.saveAdditional(t);
        t.put("mimic", NbtUtils.writeBlockState(mimic));
        t.putInt("ox", ox); t.putInt("oy", oy); t.putInt("oz", oz); t.putFloat("sy", sy); t.putInt("py", py);
    }

    @Override public CompoundTag getUpdateTag() { return saveWithoutMetadata(); }
    @Override public Packet<ClientGamePacketListener> getUpdatePacket() { return ClientboundBlockEntityDataPacket.create(this); }
    public void onDataPacket(Connection c, ClientboundBlockEntityDataPacket p) { if (p.getTag() != null) load(p.getTag()); }

    public ModelData getModelData() {
        return ModelData.builder().with(MIMIC, mimic).with(OFFSET, new int[]{ox, oy, oz}).with(SCALE, new float[]{sy, py}).build();
    }
}
