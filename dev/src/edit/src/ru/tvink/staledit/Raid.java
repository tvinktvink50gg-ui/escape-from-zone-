package ru.tvink.staledit;

import java.util.*;
import java.util.function.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.*;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraftforge.fml.ModList;
import ru.tvink.stalraid.RaidData;

/** Связь со stalraid: высадки, выходы и враги внутри дома переезжают с ним; список мест для быстрого перехода */
final class Raid {
    static final boolean ON = ModList.get().isLoaded("stalraid");
    static int move(ServerLevel w, Predicate<BlockPos> in, UnaryOperator<BlockPos> f, int k, Rec.Op o) { return ON && w.dimension() == Level.OVERWORLD ? In.move(w, in, f, k, o) : 0; }
    static ListTag places(ServerLevel w) { return ON ? In.places(w) : new ListTag(); }
    static boolean raid(Level w) { return w.dimension().location().getNamespace().equals("stalraid"); }
    private static final class In {
        static int move(ServerLevel w, Predicate<BlockPos> in, UnaryOperator<BlockPos> f, int k, Rec.Op o) {
            RaidData d = RaidData.get(w.getServer()); int n = 0; for (RaidData.Loc l : d.locs.values()) for (List<RaidData.Pt> L : List.of(l.spawns, l.exits, l.foes)) for (RaidData.Pt p : L) {
                if (in.test(p.p)) { BlockPos a = p.p, b = f.apply(a); float y0 = p.yaw, y1 = y0 + 90 * k; p.p = b; p.yaw = y1; o.un.add(() -> { p.p = a; p.yaw = y0; d.setDirty(); }); o.re.add(() -> { p.p = b; p.yaw = y1; d.setDirty(); }); n++; }
                if (p.sw != null && in.test(p.sw)) { BlockPos a = p.sw, b = f.apply(a); p.sw = b; o.un.add(() -> { p.sw = a; d.setDirty(); }); o.re.add(() -> { p.sw = b; d.setDirty(); }); }
            } if (n > 0) d.setDirty(); return n;
        }
        static ListTag places(ServerLevel w) { ListTag t = new ListTag(); RaidData d = RaidData.get(w.getServer()); if (d.hasBase) t.add(place("База", d.base, d.baseYaw)); for (RaidData.Loc l : d.locs.values()) { if (!l.hasArea()) continue; RaidData.Pt p = l.spawns.isEmpty() ? null : l.spawns.get(0); t.add(place(l.name, new BlockPos((l.x0 + l.x1) / 2, Integer.MIN_VALUE, (l.z0 + l.z1) / 2), 0)); if (p != null) t.getCompound(t.size() - 1).putLong("s", p.p.asLong()); } return t; }
        static CompoundTag place(String n, BlockPos p, float yaw) { CompoundTag c = new CompoundTag(); c.putString("n", n); c.putInt("x", p.getX()); c.putInt("y", p.getY()); c.putInt("z", p.getZ()); c.putFloat("a", yaw); return c; }
    }
}
