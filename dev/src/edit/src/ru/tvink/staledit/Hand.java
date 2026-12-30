package ru.tvink.staledit;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;

/** Блок, поставленный или сломанный рукой, — тоже правка */
public final class Hand {
    private static Rec.Op mine;
    public static void begin(ServerPlayer p, BlockPos b) { if (Rec.cur != null || !StalEdit.ON.containsKey(p.getUUID())) return; Rec.begin(p.serverLevel(), "Блок"); mine = Rec.cur; Rec.near(p.serverLevel(), b, 1); }
    public static void end(ServerPlayer p) { if (mine == null || Rec.cur != mine) return; mine = null; Session s = StalEdit.ON.get(p.getUUID()); if (s == null) { Rec.cur = null; return; } int n = s.undo.size(); Rec.end(s); if (s.undo.size() != n) Act.state(p, s); }
}
