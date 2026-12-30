package ru.tvink.staldecor;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.*;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

import java.util.*;
import java.util.function.*;

/** Вещь, которую ставят точно в прицел. Место — начало вещи в мире (низ, середина) в 1/16 блока, поворот — шаги по 2,5° (0 — лицом на юг). Клиент считает место и показывает призрак, сервер проверяет и ставит. */
public interface Fine {
    /** коробка вещи при нулевом повороте, 1/16 блока от начала: x0, y0, z0, x1, y1, z1; спина — к z0 */
    float[] box(ItemStack s);
    /** вешается на стену: середина — в прицел, спина — к стене */
    default boolean hangs() { return false; }
    /** обычно ставится по сетке (мешки, бордюры), точно — только по клавише */
    default boolean grid() { return false; }
    /** сколько у вещи видов */
    default int kinds() { return 1; }
    boolean put(ServerLevel l, ServerPlayer p, ItemStack s, int x, int y, int z, int yaw, int kind);

    /** взятая из мира вещь */
    record Took(ItemStack stack, int x, int y, int z, int yaw, int kind) {
        CompoundTag tag() { CompoundTag t = new CompoundTag(); t.put("s", stack.save(new CompoundTag())); t.putIntArray("p", new int[]{x, y, z, yaw, kind}); return t; }
        public static Took of(CompoundTag t) { int[] a = t.getIntArray("p"); return a.length < 5 ? null : new Took(ItemStack.of(t.getCompound("s")), a[0], a[1], a[2], a[3], a[4]); }
    }
    interface Grab { Took take(ServerLevel l, BlockPos p, Vec3 hit); }
    List<Grab> GRABS = new ArrayList<>();
    int TURN = 144;
    /** редактор карты (staledit) записывает установку для «Отменить» */
    interface Around { void run(ServerPlayer p, BlockPos at, Runnable r); }
    Around[] AROUND = {null};
    static void around(ServerPlayer p, BlockPos at, Runnable r) { if (AROUND[0] == null) r.run(); else AROUND[0].run(p, at, r); }

    /** ближайшая к точке подходящая клетка: сама, потом соседи */
    static BlockPos free(double x, double y, double z, Predicate<BlockPos> ok) {
        BlockPos o = BlockPos.containing(x / 16, y / 16 + .02, z / 16); if (ok.test(o)) return o; List<BlockPos> l = new ArrayList<>(); for (BlockPos q : BlockPos.betweenClosed(o.offset(-2, -1, -2), o.offset(2, 2, 2))) l.add(q.immutable()); l.sort(Comparator.comparingDouble(q -> q.distToCenterSqr(x / 16, y / 16 + .4, z / 16))); for (BlockPos q : l) if (ok.test(q)) return q; return null;
    }

    record Put(int x, int y, int z, int yaw, int kind) {
        void write(FriendlyByteBuf b) { b.writeInt(x).writeInt(y).writeInt(z).writeByte(yaw).writeByte(kind); }
        static Put read(FriendlyByteBuf b) { return new Put(b.readInt(), b.readInt(), b.readInt(), b.readUnsignedByte() % TURN, b.readUnsignedByte()); }
        void run(ServerPlayer p) { around(p, BlockPos.containing(x / 16., y / 16., z / 16.), () -> run0(p)); }
        private void run0(ServerPlayer p) {
            if (!may(p, new Vec3(x / 16., y / 16., z / 16.))) return; ItemStack h = p.getMainHandItem(); Took t = Mover.held(h); ItemStack s = t == null ? h : t.stack(); if (!(s.getItem() instanceof Fine f)) return;
            if (!f.put(p.serverLevel(), p, s, x, y, z, yaw, Math.floorMod(kind, f.kinds()))) { p.displayClientMessage(Component.literal("Здесь нет ни одной свободной клетки"), true); return; }
            if (t != null) h.removeTagKey("hold"); p.serverLevel().playSound(null, x / 16., y / 16., z / 16., net.minecraft.sounds.SoundEvents.WOOD_PLACE, net.minecraft.sounds.SoundSource.BLOCKS, .7f, 1);
        }
    }
    /** how: 0 — взять, 1 — убрать совсем, 2 — вернуть взятое на место */
    record Take(BlockPos at, Vec3 hit, int how) {
        void write(FriendlyByteBuf b) { b.writeBlockPos(at).writeDouble(hit.x).writeDouble(hit.y).writeDouble(hit.z).writeByte(how); }
        static Take read(FriendlyByteBuf b) { return new Take(b.readBlockPos(), new Vec3(b.readDouble(), b.readDouble(), b.readDouble()), b.readByte()); }
        void run(ServerPlayer p) { around(p, at, () -> run0(p)); }
        private void run0(ServerPlayer p) {
            ItemStack h = p.getMainHandItem(); if (!(h.getItem() instanceof Mover) || !p.getAbilities().instabuild) return; ServerLevel l = p.serverLevel(); Took t = Mover.held(h);
            if (how == 2) { if (t != null && t.stack().getItem() instanceof Fine f && f.put(l, p, t.stack(), t.x(), t.y(), t.z(), t.yaw(), t.kind())) h.removeTagKey("hold"); return; }
            if (t != null || !may(p, Vec3.atCenterOf(at))) return; for (Grab g : GRABS) { Took k = g.take(l, at, hit); if (k == null) continue; if (how == 0) h.getOrCreateTag().put("hold", k.tag()); l.playSound(null, at, net.minecraft.sounds.SoundEvents.ITEM_PICKUP, net.minecraft.sounds.SoundSource.BLOCKS, .5f, .8f); return; }
            p.displayClientMessage(Component.literal("Это не наш декор"), true);
        }
    }
    private static boolean may(ServerPlayer p, Vec3 v) { return p.getAbilities().instabuild && p.getEyePosition().distanceTo(v) < Math.max(16, p.getBlockReach() + 4) && p.serverLevel().isLoaded(BlockPos.containing(v)); }
}
