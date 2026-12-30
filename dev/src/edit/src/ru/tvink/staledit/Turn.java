package ru.tvink.staledit;

import java.util.*;
import net.minecraft.core.*;
import net.minecraft.nbt.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.Vec3;

/** Поворот на четверти по часовой стрелке: места, блоки и наш декор, у которого поворот лежит в NBT */
public final class Turn {
    public static int x(int k, int x, int z, int sx, int sz) { return switch (k) { case 1 -> sz - 1 - z; case 2 -> sx - 1 - x; case 3 -> z; default -> x; }; }
    public static int z(int k, int x, int z, int sx, int sz) { return switch (k) { case 1 -> x; case 2 -> sz - 1 - z; case 3 -> sx - 1 - x; default -> z; }; }
    static Vec3 at(int k, Vec3 v, int sx, int sz) { return switch (k) { case 1 -> new Vec3(sz - v.z, v.y, v.x); case 2 -> new Vec3(sx - v.x, v.y, sz - v.z); case 3 -> new Vec3(v.z, v.y, sx - v.x); default -> v; }; }

    static BlockState state(BlockState s, int k) {
        if (k == 0) return s; BlockState r = s; try { r = s.rotate(Rotation.values()[k]); } catch (Exception e) { r = s; } if (r != s) return r;
        for (Property<?> p : s.getProperties()) {                                            // блок сам поворачиваться не умеет — крутим его свойства
            if (p instanceof DirectionProperty d) { Direction f = s.getValue(d); if (f.getAxis().isHorizontal()) { for (int i = 0; i < k; i++) f = f.getClockWise(); if (d.getPossibleValues().contains(f)) r = r.setValue(d, f); } }
            else if (p == BlockStateProperties.HORIZONTAL_AXIS || p == BlockStateProperties.AXIS) { @SuppressWarnings("unchecked") Property<Direction.Axis> a = (Property<Direction.Axis>) p; Direction.Axis v = s.getValue(a); if (k % 2 == 1 && v != Direction.Axis.Y) r = r.setValue(a, v == Direction.Axis.X ? Direction.Axis.Z : Direction.Axis.X); }
        }
        BooleanProperty[] b = {BlockStateProperties.NORTH, BlockStateProperties.EAST, BlockStateProperties.SOUTH, BlockStateProperties.WEST}; if (Arrays.stream(b).allMatch(s::hasProperty)) for (int i = 0; i < 4; i++) r = r.setValue(b[(i + k) % 4], s.getValue(b[i])); return r;
    }
    /** NBT блока: вещи staldecor и мелочи stalprops хранят поворот и сдвиг сами */
    static CompoundTag nbt(CompoundTag t, int k) {
        if (k == 0) return t; String id = t.getString("id");
        if (id.startsWith("staldecor:") && t.contains("i")) {
            t = t.copy(); t.putByte("a", (byte) Math.floorMod(t.getByte("a") - 18 * k, 72)); for (String q : new String[]{"o", "c"}) { byte[] a = t.getByteArray(q); if (a.length == 3) t.putByteArray(q, new byte[]{(byte) rx(k, a[0], a[2]), a[1], (byte) rz(k, a[0], a[2])}); }
            long[] m = t.getLongArray("m"); if (m.length > 0) { long[] n = new long[m.length]; for (int i = 0; i < n.length; i++) { long c = m[i]; int x = (int) (c << 4 >> 44), z = (int) (c << 24 >> 44); n[i] = (rx(k, x, z) & 0xFFFFFL) << 40 | (rz(k, x, z) & 0xFFFFFL) << 20 | (c & 0xFFFFFL); } t.putLongArray("m", n); }
        } else if (id.startsWith("stalprops:") && t.contains("l")) {
            t = t.copy(); for (Tag q : t.getList("l", 10)) { CompoundTag c = (CompoundTag) q; int[] a = c.getIntArray("p"); if (a.length < 5) continue; int x = a[2] - 8, z = a[4] - 8; c.putIntArray("p", new int[]{a[0], Math.floorMod(a[1] - 36 * k, 144), rx(k, x, z) + 8, a[3], rz(k, x, z) + 8}); }
        }
        return t;
    }
    static int rx(int k, int x, int z) { return switch (k) { case 1 -> -z; case 2 -> -x; case 3 -> z; default -> x; }; }
    static int rz(int k, int x, int z) { return switch (k) { case 1 -> x; case 2 -> -z; case 3 -> -x; default -> z; }; }
}
