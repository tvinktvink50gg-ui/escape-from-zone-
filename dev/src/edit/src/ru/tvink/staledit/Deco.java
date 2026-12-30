package ru.tvink.staledit;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraftforge.fml.ModList;
import ru.tvink.staldecor.*;

/** Связь со staldecor: вещь стоит во многих клетках — берём её целиком */
final class Deco {
    static final boolean ON = ModList.get().isLoaded("staldecor");
    static Set<BlockPos> cells(Level w, BlockPos p) { return ON ? In.cells(w, p) : null; }
    static boolean fence(Level w, BlockPos p) { return ON && In.fence(w, p); }
    static void hook() { if (ON) try { In.hook(); } catch (LinkageError e) { StalEdit.LOG.warn("[редактор] старый staldecor: отмена установки декора не работает"); } }
    private static final class In {
        static Set<BlockPos> cells(Level w, BlockPos p) { if (!(w.getBlockEntity(p) instanceof DecorBE d)) return null; BlockPos o = d.main(); Set<BlockPos> r = new LinkedHashSet<>(); r.add(p.immutable()); for (long c : Geo.form(d.key).cells) { BlockPos q = o.offset(Geo.cx(c), Geo.cy(c), Geo.cz(c)); if (w.getBlockEntity(q) instanceof DecorBE e && e.key.equals(d.key) && e.main().equals(o)) r.add(q); } if (w.getBlockEntity(o) instanceof DecorBE e && e.key.equals(d.key)) r.add(o); return r; }
        static boolean fence(Level w, BlockPos p) { return w.getBlockEntity(p) instanceof DecorBE d && (d.key.b() != 0 || d.key.id().matches(".*(fence|zabor|guard|barrier|rail|pole|wire|pipe|teplo|gate).*")); }
        static void hook() { Fine.AROUND[0] = (p, at, r) -> { Session s = StalEdit.ON.get(p.getUUID()); if (s == null || Rec.cur != null) { r.run(); return; } Rec.begin(p.serverLevel(), "Декор"); try { Rec.near(p.serverLevel(), at, 3); r.run(); } finally { Rec.end(s); } }; }
    }
}
