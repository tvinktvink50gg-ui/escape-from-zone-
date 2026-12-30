package ru.tvink.staledit;

import java.util.function.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.*;
import net.minecraft.server.level.*;
import net.minecraft.world.level.Level;
import net.minecraftforge.fml.ModList;
import ru.tvink.stalloot.EditApi;

/** Связь со stalloot: замки переезжают вместе с домом, ключ — одним щелчком */
final class Locks {
    static final boolean ON = ModList.get().isLoaded("stalloot") && has();
    private static boolean has() { try { Class.forName("ru.tvink.stalloot.EditApi"); return true; } catch (Throwable t) { StalEdit.LOG.warn("[редактор] старый stalloot: ключи настраиваются только его инструментом"); return false; } }
    private static boolean here(ServerLevel w) { return ON && w.dimension() == Level.OVERWORLD; }
    static ListTag in(ServerLevel w, Predicate<BlockPos> p) { return here(w) ? EditApi.in(w.getServer(), p) : new ListTag(); }
    static void drop(ServerLevel w, ListTag l) { if (here(w)) EditApi.drop(w.getServer(), l); }
    static ListTag put(ServerLevel w, ListTag l, UnaryOperator<BlockPos> f, boolean move) { return here(w) ? EditApi.put(w.getServer(), l, f, move) : new ListTag(); }
    static String lock(ServerPlayer p, BlockPos b, String how) { return ON ? switch (how) { case "un" -> EditApi.unlock(p, b); case "take" -> EditApi.take(p, b); case "open" -> { EditApi.open(p, b); yield ""; } default -> EditApi.lock(p, b); } : "§cНужен свежий stalloot"; }
    static void cycle(ServerPlayer p, int d) { if (ON) EditApi.cycle(p, d); }
}
