package ru.tvink.stalprops;

import net.minecraft.core.*;
import net.minecraft.nbt.*;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.*;
import net.minecraft.server.level.*;
import net.minecraft.util.*;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.phys.*;
import net.minecraft.world.phys.shapes.*;
import net.minecraftforge.client.model.data.*;
import ru.tvink.staldecor.Fine;
import java.util.*;

/** Клетка с мелочами, поставленными точно: у каждой свой сдвиг и поворот, в одной клетке их может быть несколько. */
public final class Free extends BaseEntityBlock {
    public static final int MAX = 16;
    /** вещь: ид, вид, поворот (2,5°), начало (низ, середина) от угла клетки в 1/16 */
    public record One(String id, int kind, int yaw, int x, int y, int z) {
        CompoundTag tag() { CompoundTag t = new CompoundTag(); t.putString("i", id); t.putIntArray("p", new int[]{kind, yaw, x, y, z}); return t; }
        static One of(CompoundTag t) { int[] a = t.getIntArray("p"); return a.length < 5 || !StalProps.PROPS.containsKey(t.getString("i")) ? null : new One(t.getString("i"), a[0], a[1], a[2], a[3], a[4]); }
        StalProps.Prop prop() { return StalProps.PROPS.get(id); }
        /** коробки в клетке, блоки */
        List<AABB> boxes() {
            List<AABB> o = new ArrayList<>(); double t = Math.toRadians(yaw * 2.5), c = Math.cos(t), s = Math.sin(t), k = yaw % 36 == 0 ? 1 : .88; for (double[] b : prop().boxes) { double cx = (b[0] + b[3]) / 2 - 8, cz = (b[2] + b[5]) / 2 - 8, hx = (b[3] - b[0]) / 2, hz = (b[5] - b[2]) / 2, X = cx * c + cz * s + x, Z = -cx * s + cz * c + z, HX = (Math.abs(hx * c) + Math.abs(hz * s)) * k, HZ = (Math.abs(hx * s) + Math.abs(hz * c)) * k; o.add(new AABB((X - HX) / 16, (y + b[1]) / 16., (Z - HZ) / 16, (X + HX) / 16, (y + b[4]) / 16., (Z + HZ) / 16)); } return o;
        }
    }
    public static final class BE extends BlockEntity {
        public static final ModelProperty<List<One>> LIST = new ModelProperty<>(); public final List<One> list = new ArrayList<>(); private VoxelShape all, hard;
        public BE(BlockPos p, BlockState s) { super(StalProps.FREE_BE.get(), p, s); }
        private VoxelShape shape(boolean solid) { VoxelShape v = Shapes.empty(); for (One o : list) if (!solid || !o.prop().nocol) for (AABB b : o.boxes()) v = Shapes.or(v, Shapes.create(b)); return v; }
        VoxelShape all() { return all == null ? all = shape(false) : all; } VoxelShape hard() { return hard == null ? hard = shape(true) : hard; }
        void changed() { all = hard = null; setChanged(); if (level != null) level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 3); }
        /** ближайшая к точке вещь */
        One near(Vec3 v) { One r = null; double best = 1e9; Vec3 q = v.subtract(worldPosition.getX(), worldPosition.getY(), worldPosition.getZ()); for (One o : list) for (AABB b : o.boxes()) { double d = b.inflate(.03).contains(q) ? b.getSize() * .01 : 1 + b.distanceToSqr(q); if (d < best) { best = d; r = o; } } return r; }
        @Override protected void saveAdditional(CompoundTag t) { ListTag l = new ListTag(); for (One o : list) l.add(o.tag()); t.put("l", l); }
        @Override public void load(CompoundTag t) { super.load(t); list.clear(); for (Tag q : t.getList("l", 10)) { One o = One.of((CompoundTag) q); if (o != null) list.add(o); } all = hard = null; if (level != null && level.isClientSide) { requestModelDataUpdate(); level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 8); } }
        @Override public CompoundTag getUpdateTag() { CompoundTag t = new CompoundTag(); saveAdditional(t); return t; }
        @Override public Packet<ClientGamePacketListener> getUpdatePacket() { return ClientboundBlockEntityDataPacket.create(this); }
        @Override public void onDataPacket(Connection n, ClientboundBlockEntityDataPacket p) { if (p.getTag() != null) load(p.getTag()); }
        @Override public ModelData getModelData() { return ModelData.builder().with(LIST, List.copyOf(list)).build(); }
    }
    Free(Properties p) { super(p); }
    @Override public BlockEntity newBlockEntity(BlockPos p, BlockState s) { return new BE(p, s); }
    @Override public RenderShape getRenderShape(BlockState s) { return RenderShape.MODEL; }
    @Override public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return l.getBlockEntity(p) instanceof BE b ? b.all() : Shapes.empty(); }
    @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return l.getBlockEntity(p) instanceof BE b ? b.hard() : Shapes.empty(); }
    @Override public VoxelShape getVisualShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) { return Shapes.empty(); }
    @Override public VoxelShape getOcclusionShape(BlockState s, BlockGetter l, BlockPos p) { return Shapes.empty(); }
    @Override public boolean propagatesSkylightDown(BlockState s, BlockGetter l, BlockPos p) { return true; }
    @Override public int getLightBlock(BlockState s, BlockGetter l, BlockPos p) { return 0; }
    @Override public float getShadeBrightness(BlockState s, BlockGetter l, BlockPos p) { return 1; }
    @Override public boolean isPathfindable(BlockState s, BlockGetter l, BlockPos p, PathComputationType t) { return l.getBlockEntity(p) instanceof BE b && b.hard().isEmpty(); }
    @Override public PushReaction getPistonPushReaction(BlockState s) { return PushReaction.BLOCK; }
    @Override public List<ItemStack> getDrops(BlockState s, LootParams.Builder b) { List<ItemStack> l = new ArrayList<>(); if (b.getOptionalParameter(net.minecraft.world.level.storage.loot.parameters.LootContextParams.BLOCK_ENTITY) instanceof BE e) for (One o : e.list) l.add(new ItemStack(o.prop())); return l; }
    @Override public ItemStack getCloneItemStack(BlockState s, HitResult h, BlockGetter l, BlockPos p, net.minecraft.world.entity.player.Player u) { One o = l.getBlockEntity(p) instanceof BE b ? b.near(h.getLocation()) : null; return o == null ? ItemStack.EMPTY : new ItemStack(o.prop()); }

    /** поставить: начало вещи в мире, 1/16 блока */
    static boolean put(ServerLevel l, String id, int x, int y, int z, int yaw, int kind) {
        BlockPos at = Fine.free(x, y, z, q -> l.getBlockEntity(q) instanceof BE b && b.list.size() < MAX || l.getBlockState(q).canBeReplaced()); if (at == null) return false; if (!(l.getBlockEntity(at) instanceof BE)) l.setBlock(at, StalProps.FREE.get().defaultBlockState(), 3);
        if (!(l.getBlockEntity(at) instanceof BE b)) return false; b.list.add(new One(id, kind, yaw, x - at.getX() * 16, y - at.getY() * 16, z - at.getZ() * 16)); b.changed(); return true;
    }
    static boolean remove(ServerLevel l, BlockPos p, One o) { if (!(l.getBlockEntity(p) instanceof BE b) || !b.list.remove(o)) return false; if (b.list.isEmpty()) l.removeBlock(p, false); else b.changed(); return true; }
    /** снять вещь: точную или обычную, стоящую по сетке */
    static Fine.Took take(ServerLevel l, BlockPos p, Vec3 hit) {
        int X = p.getX() * 16, Y = p.getY() * 16, Z = p.getZ() * 16; if (l.getBlockEntity(p) instanceof BE b) { One o = b.near(hit); return o != null && remove(l, p, o) ? new Fine.Took(new ItemStack(o.prop()), X + o.x, Y + o.y, Z + o.z, o.yaw, o.kind) : null; }
        BlockState s = l.getBlockState(p); if (!(s.getBlock() instanceof StalProps.Prop q)) return null; int r = s.getValue(StalProps.ROT), n = q.kinds, k = n < 2 ? 0 : Math.abs((int) RandomSource.create(s.getSeed(p)).nextLong()) % n, dx = 0, dz = 0;
        if (s.hasProperty(StalProps.WallProp.INSET) && s.getValue(StalProps.WallProp.INSET) && r % 4 == 0) { Direction d = new Direction[]{Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST}[r / 4]; dx = d.getStepX() * 13; dz = d.getStepZ() * 13; }
        l.setBlock(p, s.getFluidState().createLegacyBlock(), 3); return new Fine.Took(new ItemStack(q), X + 8 + dx, Y, Z + 8 + dz, Math.floorMod(-9 * r, Fine.TURN), k);
    }
}
