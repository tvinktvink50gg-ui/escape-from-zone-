package ru.tvink.staldecor;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.*;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.*;
import net.minecraftforge.client.model.data.*;

public final class DecorBE extends BlockEntity {
    /** что рисует клетка */
    public record Look(Geo.Key key, long cell, long[] miss) {}
    public static final ModelProperty<Look> LOOK = new ModelProperty<>(); private static final long[] NO = new long[0];
    public Geo.Key key = new Geo.Key("", 0, 0, 0, 0); int cx, cy, cz; long[] miss = NO; private VoxelShape shape;
    public DecorBE(BlockPos p, BlockState s) { super(StalDecor.BE.get(), p, s); }
    public BlockPos main() { return worldPosition.offset(-cx, -cy, -cz); } public boolean isMain() { return cx == 0 && cy == 0 && cz == 0; } boolean ok() { return StalDecor.ALL.containsKey(key.id()); }
    boolean soft() { var t = StalDecor.ALL.get(key.id()); return t == null || t.soft(); }
    void set(Geo.Key k, int x, int y, int z, long[] m) { key = k; cx = x; cy = y; cz = z; miss = m == null ? NO : m; shape = null; setChanged(); if (level != null) level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 2); }
    public VoxelShape shape() {
        if (shape != null) return shape; if (!ok()) return Shapes.empty(); long c = Geo.cell(cx, cy, cz); Geo.Form f = Geo.form(key); if (f.cache.get(c) instanceof VoxelShape v) return shape = v; VoxelShape s = Shapes.empty(); for (float[] b : f.boxes(c)) s = Shapes.joinUnoptimized(s, Shapes.box(b[0], b[1], b[2], b[3], b[4], b[5]), BooleanOp.OR); f.cache.put(c, s = s.optimize()); return shape = s;
    }
    /** вся вещь: коробка в мире */
    public AABB bounds() { Geo.Mesh m = Geo.mesh(key); Geo.Form f = Geo.form(key); BlockPos o = main(); AABB a = null; for (float x : new float[]{m.x0, m.x1}) for (float z : new float[]{m.z0, m.z1}) { double X = o.getX() + f.x(x, z), Z = o.getZ() + f.z(x, z); AABB q = new AABB(X, o.getY() + m.y0 + f.dy, Z, X, o.getY() + m.y1 + f.dy, Z); a = a == null ? q : a.minmax(q); } return a; }
    @Override protected void saveAdditional(CompoundTag t) { t.putString("i", key.id()); t.putByte("a", (byte) key.yaw()); if (key.ox() != 0 || key.oy() != 0 || key.oz() != 0) t.putByteArray("o", new byte[]{(byte) key.ox(), (byte) key.oy(), (byte) key.oz()}); if (key.b() != 0) t.putInt("b", key.b()); if (!isMain()) t.putByteArray("c", new byte[]{(byte) cx, (byte) cy, (byte) cz}); if (miss.length > 0) t.putLongArray("m", miss); }
    @Override public void load(CompoundTag t) { super.load(t); byte[] o = t.getByteArray("o"), c = t.getByteArray("c"); key = new Geo.Key(t.getString("i"), t.getByte("a"), o.length == 3 ? o[0] : 0, o.length == 3 ? o[1] : 0, o.length == 3 ? o[2] : 0, t.getInt("b")); cx = c.length == 3 ? c[0] : 0; cy = c.length == 3 ? c[1] : 0; cz = c.length == 3 ? c[2] : 0; miss = t.getLongArray("m"); shape = null; }
    @Override public CompoundTag getUpdateTag() { CompoundTag t = new CompoundTag(); saveAdditional(t); return t; }
    @Override public Packet<ClientGamePacketListener> getUpdatePacket() { return ClientboundBlockEntityDataPacket.create(this); }
    @Override public void onDataPacket(Connection n, ClientboundBlockEntityDataPacket p) { if (p.getTag() == null) return; load(p.getTag()); requestModelDataUpdate(); if (level != null) level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 8); }
    /** чанк пришёл целиком: его и так соберут — не просить перерисовку на каждую клетку (у экскаватора их 15 тысяч) */
    @Override public void handleUpdateTag(CompoundTag t) { load(t); requestModelDataUpdate(); }
    @Override public ModelData getModelData() { return ok() ? ModelData.builder().with(LOOK, new Look(key, Geo.cell(cx, cy, cz), miss)).build() : ModelData.EMPTY; }
}
