package ru.tvink.stalloot;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.syncher.*;
import net.minecraft.server.level.*;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.*;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.network.NetworkHooks;
import ru.stalker.stalinv.Extra;

/** Предмет, который лежит на земле или стоит на полке. С категорией — это точка добычи: сама выбирает, что положить, и обновляется */
public class LootEntity extends Entity {
    static final EntityDataAccessor<ItemStack> ITEM = SynchedEntityData.defineId(LootEntity.class, EntityDataSerializers.ITEM_STACK); static final EntityDataAccessor<String> CAT = SynchedEntityData.defineId(LootEntity.class, EntityDataSerializers.STRING); static final EntityDataAccessor<Integer> CHANCE = SynchedEntityData.defineId(LootEntity.class, EntityDataSerializers.INT);
    long epoch = Long.MIN_VALUE; int age; boolean keep;
    public LootEntity(EntityType<?> t, Level l) { super(t, l); }
    static LootEntity of(ServerLevel w, double x, double y, double z, ItemStack t, float yaw) { LootEntity e = LootMod.LOOSE.get().create(w); e.setPos(x, y, z); e.setYRot(yaw); e.yRotO = yaw; e.item(t); return e; }
    @Override protected void defineSynchedData() { entityData.define(ITEM, ItemStack.EMPTY); entityData.define(CAT, ""); entityData.define(CHANCE, 60); }
    public ItemStack item() { return entityData.get(ITEM); } void item(ItemStack t) { entityData.set(ITEM, t); refreshDimensions(); }
    public String cat() { return entityData.get(CAT); } public int chance() { return entityData.get(CHANCE); } boolean spot() { return !cat().isEmpty(); }
    @Override public void onSyncedDataUpdated(EntityDataAccessor<?> k) { super.onSyncedDataUpdated(k); if (k.equals(ITEM)) refreshDimensions(); }
    @Override public EntityDimensions getDimensions(Pose p) { if (item().getItem() instanceof LootItem i) return EntityDimensions.fixed(Math.max(.22f, Math.max(i.dim[0], i.dim[2]) * .9f), Math.max(.14f, i.dim[1])); return EntityDimensions.fixed(.45f, .16f); }

    @Override public void tick() {
        super.tick(); if (!spot() && !isNoGravity()) { Vec3 v = getDeltaMovement(); if (!onGround() || v.horizontalDistanceSqr() > 1e-5) { setDeltaMovement(v.add(0, isInWater() ? -.01 : -.04, 0)); move(MoverType.SELF, getDeltaMovement()); double f = onGround() ? .55 : .98; setDeltaMovement(getDeltaMovement().multiply(f, .98, f)); } }
        if (level().isClientSide) return; if (getY() < level().getMinBuildHeight() - 20) { discard(); return; }
        if (!spot()) { if (item().isEmpty() || !keep && ++age > 20 * 60 * 40) discard(); return; }
        if (tickCount % 40 == 1) { long e = Epoch.of((ServerLevel) level(), blockPosition()); if (e != epoch && (epoch == Long.MIN_VALUE || level().getNearestPlayer(this, 24) == null || Epoch.raid(level()))) { epoch = e; reroll(); if (random.nextInt(3) == 0) setYRot(random.nextFloat() * 360); } }
    }
    void reroll() { ItemStack k = Keys.luck(cat(), random); item(!k.isEmpty() ? k : random.nextInt(100) < chance() ? Tables.roll(cat(), random) : ItemStack.EMPTY); }
    @Override public InteractionResult interact(Player p, InteractionHand h) {
        if (h != InteractionHand.MAIN_HAND || item().isEmpty() || p.isSpectator()) return InteractionResult.PASS; if (p.getMainHandItem().is(LootMod.TOOL.get())) return InteractionResult.PASS; if (level().isClientSide) return InteractionResult.SUCCESS;
        ItemStack t = item().copy(), r = p.isCreative() ? p.getInventory().add(t.copy()) ? ItemStack.EMPTY : t : Extra.give(p, t); if (r.getCount() == t.getCount()) { p.displayClientMessage(net.minecraft.network.chat.Component.literal("В рюкзаке нет места"), true); return InteractionResult.CONSUME; }
        level().playSound(null, blockPosition(), SoundEvents.ARMOR_EQUIP_LEATHER, SoundSource_, .6f, 1.1f); p.swing(h, true); item(r); if (r.isEmpty() && !spot()) discard(); return InteractionResult.CONSUME;
    }
    private static final net.minecraft.sounds.SoundSource SoundSource_ = net.minecraft.sounds.SoundSource.PLAYERS;
    /** убрать точку: ЛКМ планшетом-раскладчиком в творческом режиме (или по простому предмету) */
    @Override public boolean hurt(DamageSource s, float a) { if (!level().isClientSide && s.getEntity() instanceof ServerPlayer p && p.isCreative() && (p.getMainHandItem().is(LootMod.TOOL.get()) || !spot())) { discard(); return true; } return false; }
    @Override public boolean skipAttackInteraction(Entity e) { return !(e instanceof Player p && p.isCreative()); }
    @Override public boolean isPickable() { return !isRemoved() && (!item().isEmpty() || spot()); }
    @Override public boolean isAttackable() { return true; }
    @Override public ItemStack getPickResult() { return item().copy(); }
    @Override protected void readAdditionalSaveData(CompoundTag t) { entityData.set(CAT, t.getString("cat")); entityData.set(CHANCE, t.contains("chance") ? t.getInt("chance") : 60); item(ItemStack.of(t.getCompound("item"))); epoch = t.contains("epoch") ? t.getLong("epoch") : Long.MIN_VALUE; age = t.getInt("age"); keep = t.getBoolean("keep"); }
    @Override protected void addAdditionalSaveData(CompoundTag t) { t.putString("cat", cat()); t.putInt("chance", chance()); t.put("item", item().save(new CompoundTag())); t.putLong("epoch", epoch); t.putInt("age", age); t.putBoolean("keep", keep); }
    @Override public Packet<ClientGamePacketListener> getAddEntityPacket() { return NetworkHooks.getEntitySpawningPacket(this); }
}
