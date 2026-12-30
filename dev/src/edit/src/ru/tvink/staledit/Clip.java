package ru.tvink.staledit;

import io.netty.buffer.Unpooled;
import java.io.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/** Кусок мира в руках: блоки, их содержимое, вещи-сущности, замки. id −1 — этой клетки в куске нет */
public final class Clip {
    public int sx, sy, sz, by; public String name = ""; public final List<BlockState> pal = new ArrayList<>(); private final Map<BlockState, Integer> index = new HashMap<>(); public int[] id; public final Map<Integer, CompoundTag> be = new HashMap<>();
    record Ent(Vec3 at, CompoundTag t) { }
    final List<Ent> ents = new ArrayList<>(); ListTag rooms = new ListTag();
    /** откуда взято (для переноса): угол в мире */
    BlockPos from; public int count; /** столбики самого дома; null — все */ BitSet foot; boolean base(int x, int z) { return foot == null || foot.get(z * sx + x); }
    Clip() { }
    Clip(int x, int y, int z) { sx = x; sy = y; sz = z; id = new int[x * y * z]; Arrays.fill(id, -1); }
    public int i(int x, int y, int z) { return (y * sz + z) * sx + x; }
    public BlockState get(int x, int y, int z) { if (x < 0 || y < 0 || z < 0 || x >= sx || y >= sy || z >= sz) return null; int v = id[i(x, y, z)]; return v < 0 ? null : pal.get(v); }
    boolean has(BlockPos p) { return get(p.getX(), p.getY(), p.getZ()) != null; }
    void set(int x, int y, int z, BlockState s, CompoundTag t) { Integer v = index.get(s); if (v == null) { index.put(s, v = pal.size()); pal.add(s); } int q = i(x, y, z); id[q] = v; if (!s.isAir()) count++; if (t != null) be.put(q, t); }
    public int rx(int k) { return k % 2 == 0 ? sx : sz; } public int rz(int k) { return k % 2 == 0 ? sz : sx; }

    /** для призрака: блоки и NBT без содержимого ящиков */
    byte[] pack() throws IOException {
        CompoundTag t = new CompoundTag(); t.putIntArray("s", new int[]{sx, sy, sz, by}); t.putString("n", name); t.putIntArray("p", pal.stream().mapToInt(Block::getId).toArray()); FriendlyByteBuf b = new FriendlyByteBuf(Unpooled.buffer());
        for (int i = 0; i < id.length; ) { int j = i; while (j < id.length && id[j] == id[i]) j++; b.writeVarInt(id[i] + 1); b.writeVarInt(j - i); i = j; } byte[] a = new byte[b.readableBytes()]; b.readBytes(a); t.putByteArray("b", a);
        ListTag l = new ListTag(); be.forEach((i, n) -> { CompoundTag c = new CompoundTag(), m = n.copy(); m.remove("Items"); c.putInt("i", i); c.put("t", m); l.add(c); }); t.put("e", l); var o = new ByteArrayOutputStream(); NbtIo.writeCompressed(t, o); return o.toByteArray();
    }
    public static Clip unpack(byte[] a) throws IOException {
        CompoundTag t = NbtIo.readCompressed(new ByteArrayInputStream(a)); int[] s = t.getIntArray("s"); Clip c = new Clip(s[0], s[1], s[2]); c.by = s[3]; c.name = t.getString("n"); for (int v : t.getIntArray("p")) c.pal.add(Block.stateById(v)); FriendlyByteBuf b = new FriendlyByteBuf(Unpooled.wrappedBuffer(t.getByteArray("b"))); int i = 0; while (b.isReadable()) { int v = b.readVarInt() - 1, n = b.readVarInt(); Arrays.fill(c.id, i, i + n, v); if (v >= 0 && !c.pal.get(v).isAir()) c.count += n; i += n; } for (Tag q : t.getList("e", 10)) { CompoundTag e = (CompoundTag) q; c.be.put(e.getInt("i"), e.getCompound("t")); } return c;
    }
    /** постройка из каталога (формат структур игры) */
    static Clip of(CompoundTag t, int yoff, String name) {
        ListTag s = t.getList("size", 3); Clip c = new Clip(s.getInt(0), s.getInt(1), s.getInt(2)); c.by = -yoff; c.name = name; ListTag p = t.contains("palettes", 9) ? t.getList("palettes", 9).getList(0) : t.getList("palette", 10); BlockState[] a = new BlockState[p.size()]; for (int i = 0; i < a.length; i++) { a[i] = NbtUtils.readBlockState(BuiltInRegistries.BLOCK.asLookup(), p.getCompound(i)); if (a[i].is(Blocks.JIGSAW) || a[i].is(Blocks.STRUCTURE_BLOCK)) a[i] = Blocks.AIR.defaultBlockState(); }
        for (Tag q : t.getList("blocks", 10)) { CompoundTag b = (CompoundTag) q; ListTag o = b.getList("pos", 3); BlockState v = a[b.getInt("state")]; if (v.is(Blocks.STRUCTURE_VOID)) continue; c.set(o.getInt(0), o.getInt(1), o.getInt(2), v, b.contains("nbt") ? b.getCompound("nbt") : null); }
        for (Tag q : t.getList("entities", 10)) { CompoundTag b = (CompoundTag) q; ListTag o = b.getList("pos", 6); CompoundTag n = b.getCompound("nbt").copy(); n.remove("UUID"); c.ents.add(new Ent(new Vec3(o.getDouble(0), o.getDouble(1), o.getDouble(2)), n)); } return c;
    }
}
