package ru.tvink.stalraid.client;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.nbt.*;
import ru.tvink.stalraid.*;

/** Всё, что прислал сервер. */
public final class ClientData {
    public static CompoundTag lobby = new CompoundTag(), raid, hold, out, end; public static RaidData edit = new RaidData(); public static final Map<String, CompoundTag> meta = new HashMap<>();
    public static String err = ""; public static long errAt, raidAt, holdAt, endAt, enterAt, listUntil; public static String sel = ""; public static boolean selExit, selFoe; public static CompoundTag blow, mark; public static long blowAt; public static int selPt = -1; public static boolean hasEdit;

    public static void on(String a, CompoundTag t) {
        Minecraft mc = Minecraft.getInstance(); long now = System.currentTimeMillis();
        switch (a) {
            case "map": lobby = t; break;
            case "open": mc.setScreen(new MapScreen()); break;
            case "err": err = t.getString("m"); errAt = now; break;
            case "edit": edit = RaidData.read(t); meta.clear(); for (Tag q : t.getList("locs", 10)) meta.put(((CompoundTag) q).getString("id"), (CompoundTag) q); hasEdit = true; if (!sel.isEmpty() && !edit.locs.containsKey(sel)) { sel = ""; selPt = -1; } break;
            case "e_sel": sel = t.getString("loc"); selExit = t.getBoolean("exit"); selFoe = t.getBoolean("foe"); selPt = t.contains("i") ? t.getInt("i") : -1; if (mc.screen instanceof EditorScreen s) s.dirty = true; break;
            case "e_open": mc.setScreen(new EditorScreen()); break;
            case "raid": if (t.getBoolean("fresh")) { enterAt = now; listUntil = now + 14000; end = null; out = null; hold = null; blow = mark = null; if (mc.screen instanceof MapScreen) mc.setScreen(null); } raid = t; raidAt = now; break;
            case "hold": hold = t.contains("name") ? t : null; holdAt = now; break;
            case "out": out = t.contains("s") ? t : null; break;
            case "blow": blow = t.contains("phase") ? t : null; blowAt = now; break;
            case "heli": Heli.start(t); break;
            case "mark": mark = t; break;
            case "stat": blow = mark = null; mc.setScreen(new EndScreen(t.getCompound("stat"))); break;
            case "end": blow = mark = null; Heli.stop(); raid = null; hold = null; out = null; if (t.contains("title")) { end = t; endAt = now; if (t.contains("stat")) { end = null; mc.setScreen(new EndScreen(t.getCompound("stat"))); } } break;
        }
    }
    public static void reset() { raid = hold = out = end = blow = mark = null; Heli.stop(); lobby = new CompoundTag(); edit = new RaidData(); meta.clear(); hasEdit = false; sel = ""; selPt = -1; }
    static RaidData.Loc loc() { return edit.locs.get(sel); }
    static List<RaidData.Pt> pts(RaidData.Loc l) { return selFoe ? l.foes : selExit ? l.exits : l.spawns; }
    static RaidData.Pt pt() { RaidData.Loc l = loc(); if (l == null || selPt < 0) return null; List<RaidData.Pt> q = pts(l); return selPt < q.size() ? q.get(selPt) : null; }
    static int leftTicks() { return raid == null ? 0 : Math.max(0, raid.getInt("left") - (int) ((System.currentTimeMillis() - raidAt) / 50)); }
}
