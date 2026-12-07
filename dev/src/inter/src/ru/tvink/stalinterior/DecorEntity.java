package ru.tvink.stalinterior;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundAddEntityPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;

import java.util.ArrayList;
import java.util.List;

/**
 * Свободно стоящий декор: модель блока (или нескольких — дверь из двух половин), не занимающая клеток мира.
 * Поэтому вокруг можно строить мини-блоками LittleTiles. Ломается одним ударом, двери открываются по ПКМ.
 */
public class DecorEntity extends Entity {
    static final EntityDataAccessor<CompoundTag> DATA = SynchedEntityData.defineId(DecorEntity.class, EntityDataSerializers.COMPOUND_TAG);
    public final List<BlockPos> rel = new ArrayList<>();
    public final List<BlockState> st = new ArrayList<>();
    public float sy = 1f;
    public ItemStack item = ItemStack.EMPTY;
    AABB local = new AABB(0, 0, 0, 1, 1, 1);
    boolean solid;
    public float pivot;
    public int ver;

    public DecorEntity(EntityType<?> t, Level l) { super(t, l); noPhysics = true; }

    @Override protected void defineSynchedData() { entityData.define(DATA, new CompoundTag()); }

    public CompoundTag pack() {
        CompoundTag t = new CompoundTag(); ListTag l = new ListTag();
        for (int i = 0; i < st.size(); i++) {
            CompoundTag c = new CompoundTag(); BlockPos r = rel.get(i);
            c.putInt("x", r.getX()); c.putInt("y", r.getY()); c.putInt("z", r.getZ());
            c.put("s", NbtUtils.writeBlockState(st.get(i))); l.add(c);
        }
        t.put("p", l); t.putFloat("sy", sy);
        return t;
    }

    public void unpack(CompoundTag t) {
        rel.clear(); st.clear();
        ListTag l = t.getList("p", Tag.TAG_COMPOUND);
        for (int i = 0; i < l.size(); i++) {
            CompoundTag c = l.getCompound(i);
            rel.add(new BlockPos(c.getInt("x"), c.getInt("y"), c.getInt("z")));
            st.add(NbtUtils.readBlockState(BuiltInRegistries.BLOCK.asLookup(), c.getCompound("s")));
        }
        sy = t.contains("sy") ? t.getFloat("sy") : 1f;
        recalc();
    }

    /** после изменения частей — синхронизация и пересчёт рамки */
    public void sync() { recalc(); entityData.set(DATA, pack()); setBoundingBox(makeBoundingBox()); }

    static VoxelShape shape(BlockState s, boolean col) {
        try { return col ? s.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO) : s.getShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO); }
        catch (Throwable t) { return net.minecraft.world.phys.shapes.Shapes.block(); }
    }

    void recalc() {
        ver++;
        AABB u = null; solid = false;
        for (int i = 0; i < st.size(); i++) {
            VoxelShape sh = shape(st.get(i), false);
            if (sh.isEmpty()) sh = net.minecraft.world.phys.shapes.Shapes.block();
            AABB b = sh.bounds().move(rel.get(i));
            u = u == null ? b : u.minmax(b);
            if (!shape(st.get(i), true).isEmpty()) solid = true;
        }
        if (u == null) u = new AABB(0.25, 0, 0.25, 0.75, 0.5, 0.75);
        pivot = (float) u.minY;
        local = new AABB(u.minX, pivot + (u.minY - pivot) * sy, u.minZ, u.maxX, pivot + (u.maxY - pivot) * sy, u.maxZ);
    }

    @Override protected AABB makeBoundingBox() { return local == null ? super.makeBoundingBox() : local.move(position()); }

    @Override public void onSyncedDataUpdated(EntityDataAccessor<?> k) {
        super.onSyncedDataUpdated(k);
        if (DATA.equals(k)) { unpack(entityData.get(DATA)); setBoundingBox(makeBoundingBox()); }
    }

    @Override protected void readAdditionalSaveData(CompoundTag t) {
        unpack(t.getCompound("decor"));
        item = ItemStack.of(t.getCompound("item"));
        entityData.set(DATA, pack());
    }
    @Override protected void addAdditionalSaveData(CompoundTag t) { t.put("decor", pack()); t.put("item", item.save(new CompoundTag())); }

    @Override public Packet<ClientGamePacketListener> getAddEntityPacket() { return new ClientboundAddEntityPacket(this); }

    @Override public void tick() { /* статичный: ничего не делаем */ }
    @Override public boolean isPickable() { return true; }
    @Override public boolean isPushable() { return false; }
    @Override public boolean canBeCollidedWith() { return solid; }
    @Override public boolean isIgnoringBlockTriggers() { return true; }
    @Override public Vec3 getLightProbePosition(float pt) { return getBoundingBox().getCenter(); }
    @Override public ItemStack getPickResult() { return item.isEmpty() ? ItemStack.EMPTY : item.copyWithCount(1); }

    /** удар игрока — сразу снести и вернуть предмет */
    @Override public boolean hurt(DamageSource src, float amount) {
        if (level().isClientSide || isRemoved()) return true;
        if (!(src.getEntity() instanceof Player p)) return false;
        // ломается только ударом рукой/инструментом вблизи: пули, снаряды, взрывы и стрельба — не ломают
        if (src.getDirectEntity() != p || src.is(net.minecraft.tags.DamageTypeTags.IS_PROJECTILE) || src.is(net.minecraft.tags.DamageTypeTags.IS_EXPLOSION)) return false;
        if (p.distanceToSqr(this) > 36) return false;
        net.minecraft.resources.ResourceLocation held = net.minecraftforge.registries.ForgeRegistries.ITEMS.getKey(p.getMainHandItem().getItem());
        if (held != null && held.getNamespace().startsWith("tacz")) return false;
        if (!p.getAbilities().instabuild && !item.isEmpty()) spawnAtLocation(item.copyWithCount(1), 0.2f);
        if (!st.isEmpty()) {
            var snd = st.get(0).getSoundType();
            level().playSound(null, getBoundingBox().getCenter().x, getBoundingBox().getCenter().y, getBoundingBox().getCenter().z, snd.getBreakSound(), SoundSource.BLOCKS, 1f, snd.getPitch());
        }
        discard();
        return true;
    }

    @Override public InteractionResult interact(Player p, InteractionHand h) {
        if (h != InteractionHand.MAIN_HAND) return InteractionResult.PASS;
        if (p.isShiftKeyDown()) {
            if (!level().isClientSide && p instanceof ServerPlayer sp) Adjust.start(sp, this, false);
            return InteractionResult.sidedSuccess(level().isClientSide);
        }
        if (level().isClientSide) return InteractionResult.SUCCESS;
        boolean changed = false;
        for (int i = 0; i < st.size(); i++) {
            BlockState n = toggle(st.get(i));
            if (n != null) { st.set(i, n); changed = true; }
        }
        if (changed) {
            sync();
            boolean open = st.get(0).hasProperty(BlockStateProperties.OPEN) ? st.get(0).getValue(BlockStateProperties.OPEN) : BuiltInRegistries.BLOCK.getKey(st.get(0).getBlock()).getPath().contains("open");
            Vec3 c = getBoundingBox().getCenter();
            level().playSound(null, c.x, c.y, c.z, open ? SoundEvents.WOODEN_DOOR_OPEN : SoundEvents.WOODEN_DOOR_CLOSE, SoundSource.BLOCKS, 1f, 1f);
            return InteractionResult.CONSUME;
        }
        return InteractionResult.PASS;
    }

    /** открыть/закрыть: свойство OPEN или пара блоков «...zakr...» / «...open...» (двери SBM) */
    static BlockState toggle(BlockState s) {
        if (s.hasProperty(BlockStateProperties.OPEN)) return s.cycle(BlockStateProperties.OPEN);
        ResourceLocation id = BuiltInRegistries.BLOCK.getKey(s.getBlock());
        String p = id.getPath();
        List<String> c = new ArrayList<>();
        if (p.contains("zakr")) c.add(p.replace("zakr", "open"));
        if (p.contains("open")) { c.add(p.replace("open", "zakr")); c.add(p.replace("open", "")); }
        else c.add(p.replaceFirst("([lr]?)(_\\d+)?$", "open$1$2"));
        for (String n : c) {
            ResourceLocation r = new ResourceLocation(id.getNamespace(), n);
            if (n.equals(p) || !BuiltInRegistries.BLOCK.containsKey(r)) continue;
            Block b = BuiltInRegistries.BLOCK.get(r);
            BlockState ns = b.defaultBlockState();
            for (Property<?> pr : s.getProperties()) ns = copy(s, ns, pr);
            return ns;
        }
        return null;
    }

    static <T extends Comparable<T>> BlockState copy(BlockState from, BlockState to, Property<T> p) {
        return to.hasProperty(p) ? to.setValue(p, from.getValue(p)) : to;
    }
}
