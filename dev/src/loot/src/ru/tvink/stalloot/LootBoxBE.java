package ru.tvink.stalloot;

import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.*;
import net.minecraft.server.level.*;
import net.minecraft.sounds.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.inventory.*;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.entity.BaseContainerBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import ru.stalker.stalinv.*;

public class LootBoxBE extends BaseContainerBlockEntity {
    NonNullList<ItemStack> items = NonNullList.withSize(27, ItemStack.EMPTY); long epoch = Long.MIN_VALUE; boolean rolled, searched; int openers; String cat = "";
    public boolean isOpen, isEmptied;                                       // видно игрокам
    public float open, open0, emp, emp0, shake; public int ticks; boolean first = true;                       // плавность на клиенте
    public LootBoxBE(BlockPos p, BlockState s) { super(LootMod.BE.get(), p, s); }
    String cat() { return Tables.CATS.containsKey(cat) ? cat : box().cat; }
    /** чем наполнять вместо обычного (закрытая комната); полный ящик пересобирается заново */
    void cat(String c) { if (c.equals(cat)) return; cat = c.equals(box().cat) ? "" : c; if (openers == 0) { items.replaceAll(x -> ItemStack.EMPTY); rolled = searched = isEmptied = false; Box.forget(this); sync(); } setChanged(); }
    LootBox box() { return (LootBox) getBlockState().getBlock(); }

    /** раз в 2 с проверяем, не пора ли наполниться заново */
    void server() {
        if (level.getGameTime() % 40 != Math.floorMod(worldPosition.hashCode(), 40) || openers > 0) return; long e = Epoch.of((ServerLevel) level, worldPosition); if (e == epoch) return; if (epoch != Long.MIN_VALUE && !Epoch.raid(level) && level.getNearestPlayer(worldPosition.getX(), worldPosition.getY(), worldPosition.getZ(), 24, false) != null) return;
        epoch = e; if (rolled || isEmptied) { items.replaceAll(x -> ItemStack.EMPTY); rolled = searched = false; Box.forget(this); isEmptied = false; sync(); } setChanged();
    }
    void open(ServerPlayer p) {
        if (!rolled) { rolled = true; searched = false; Box.forget(this); Tables.fill(this, cat(), box().slots, level.random); setChanged(); } if (p.isCreative()) { p.openMenu(this); return; }
        Box b = Box.loot(this, box().name, !searched, () -> { searched = true; setChanged(); }); b.tickle = () -> level.blockEvent(worldPosition, getBlockState().getBlock(), 1, 0); Net2.open(p, b);
    }
    void sync() { level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 3); }
    void look() { boolean o = openers > 0, m = rolled && isEmpty(); if (o == isOpen && m == isEmptied) return; if (o != isOpen) play(o); isOpen = o; isEmptied = m; sync(); }
    private void play(boolean o) {
        SoundEvent s = switch (box().sound) { case "cloth" -> SoundEvents.WOOL_PLACE; case "zip" -> SoundEvents.BUNDLE_DROP_CONTENTS; case "drawer" -> o ? SoundEvents.BARREL_OPEN : SoundEvents.BARREL_CLOSE; case "wood" -> o ? SoundEvents.CHEST_OPEN : SoundEvents.CHEST_CLOSE; case "safe" -> o ? SoundEvents.IRON_DOOR_OPEN : SoundEvents.IRON_DOOR_CLOSE; case "fridge" -> o ? SoundEvents.SHULKER_BOX_OPEN : SoundEvents.SHULKER_BOX_CLOSE; default -> o ? SoundEvents.IRON_TRAPDOOR_OPEN : SoundEvents.IRON_TRAPDOOR_CLOSE; };
        level.playSound(null, worldPosition, s, SoundSource.BLOCKS, .55f, (box().sound.equals("safe") ? .65f : .9f) + level.random.nextFloat() * .15f);
    }
    @Override public void startOpen(Player p) { if (!p.isSpectator()) { openers++; look(); } } @Override public void stopOpen(Player p) { if (!p.isSpectator()) { openers = Math.max(0, openers - 1); look(); } }
    @Override public void setChanged() { super.setChanged(); if (level != null && !level.isClientSide && openers > 0) look(); }
    @Override public boolean triggerEvent(int a, int b) { if (a == 1) { shake = 1; return true; } return super.triggerEvent(a, b); }
    void client() { open0 = open; emp0 = emp; ticks++; float o = isOpen || isEmptied ? 1 : 0, e = isEmptied ? 1 : 0; if (first) { open = open0 = o; emp = emp0 = e; first = false; } open += Math.signum(o - open) * Math.min(Math.abs(o - open), .075f); emp += Math.signum(e - emp) * Math.min(Math.abs(e - emp), .085f); shake = Math.max(isOpen ? .25f : 0, shake * .9f); }

    @Override public int getContainerSize() { return 27; } @Override public boolean isEmpty() { return items.stream().allMatch(ItemStack::isEmpty); } @Override public ItemStack getItem(int i) { return items.get(i); }
    @Override public ItemStack removeItem(int i, int n) { ItemStack t = ContainerHelper.removeItem(items, i, n); setChanged(); return t; } @Override public ItemStack removeItemNoUpdate(int i) { return ContainerHelper.takeItem(items, i); }
    @Override public void setItem(int i, ItemStack t) { items.set(i, t); setChanged(); } @Override public boolean stillValid(Player p) { return Container.stillValidBlockEntity(this, p); } @Override public void clearContent() { items.clear(); }
    @Override protected Component getDefaultName() { return Component.literal(box().name); } @Override protected AbstractContainerMenu createMenu(int id, Inventory v) { return ChestMenu.threeRows(id, v, this); }
    @Override public void load(CompoundTag t) { super.load(t); isOpen = t.getBoolean("o"); isEmptied = t.getBoolean("e"); if (t.contains("Items") || t.contains("epoch")) { items = NonNullList.withSize(27, ItemStack.EMPTY); ContainerHelper.loadAllItems(t, items); epoch = t.getLong("epoch"); rolled = t.getBoolean("rolled"); searched = t.getBoolean("searched"); cat = t.getString("cat"); } }
    @Override protected void saveAdditional(CompoundTag t) { super.saveAdditional(t); ContainerHelper.saveAllItems(t, items); t.putLong("epoch", epoch); t.putBoolean("rolled", rolled); t.putBoolean("searched", searched); t.putString("cat", cat); t.putBoolean("e", isEmptied); }
    @Override public CompoundTag getUpdateTag() { CompoundTag t = new CompoundTag(); t.putBoolean("o", isOpen); t.putBoolean("e", isEmptied); return t; } @Override public Packet<ClientGamePacketListener> getUpdatePacket() { return ClientboundBlockEntityDataPacket.create(this); }
    @Override public AABB getRenderBoundingBox() { return new AABB(worldPosition).inflate(1.2).expandTowards(0, 1.2, 0); }
}
