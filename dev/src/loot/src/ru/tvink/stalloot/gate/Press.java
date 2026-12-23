package ru.tvink.stalloot.gate;

import java.util.*;
import net.minecraft.core.*;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.*;
import net.minecraft.sounds.*;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import ru.tvink.stalloot.*;

/** Нажатие на пульт и настройка шлюза */
public final class Press {
    static class Job { PanelBE p; int t, at, max; String kind; } static final Map<UUID, Job> JOBS = new HashMap<>();
    static void say(ServerPlayer p, String s) { p.displayClientMessage(Component.literal(s), true); }
    static void play(PanelBE e, String s, float v) { e.getLevel().playSound(null, e.getBlockPos(), Gates.snd(s), SoundSource.BLOCKS, v, 1); }
    static void use(ServerPlayer p, PanelBE e) {
        if (JOBS.containsKey(p.getUUID())) return; GateBE g = e.gate(); if (g == null && p.isCreative() && (g = near(p.level(), e.getBlockPos(), null, 24)) != null) e.link(g); if (g == null) { say(p, "§eПульт ни к чему не подключён"); return; } if (g.moving()) return; String kind = "button", item = "";
        if (!g.key.isEmpty() && !g.open() && !p.isCreative()) { String[] k = Rooms.keyOf(p, g.key); if (k == null) { say(p, "§cКлюча к этому шлюзу не существует"); play(e, "gate_deny", .8f); return; } if (k[2].isEmpty()) { say(p, "§cНужен «" + k[0] + "»"); play(e, "gate_deny", .8f); return; } kind = k[1].equals("card") ? "card" : "key"; item = "key_" + k[1]; }
        Job j = new Job(); j.p = e; j.kind = kind; j.max = kind.equals("button") ? 18 : kind.equals("card") ? 38 : 46; j.at = kind.equals("button") ? 8 : (int) (j.max * .7); JOBS.put(p.getUUID(), j); Rooms.reach(p, kind, item, e.getBlockPos(), j.max);
    }
    @SubscribeEvent public static void tick(TickEvent.ServerTickEvent e) {
        if (e.phase != TickEvent.Phase.END || JOBS.isEmpty()) return;
        for (var it = JOBS.entrySet().iterator(); it.hasNext(); ) {
            var x = it.next(); Job j = x.getValue(); ServerPlayer p = e.getServer().getPlayerList().getPlayer(x.getKey()); if (p == null || !p.isAlive() || j.p.isRemoved() || p.level() != j.p.getLevel() || p.distanceToSqr(Vec3.atCenterOf(j.p.getBlockPos())) > 16) { if (p != null) Rooms.reach(p, "", "", BlockPos.ZERO, 0); it.remove(); continue; } j.t++; float k = j.t / (float) j.max; if (!j.kind.equals("button")) Rooms.sounds(j.p.getLevel(), j.p.getBlockPos(), j.kind, j.t, j.max);
            if (j.t == j.at) { GateBE g = j.p.gate(); if (g != null && !g.moving()) { boolean pay = !j.kind.equals("button"); if (pay && !Rooms.spend(p, g.key)) { it.remove(); continue; } play(j.p, pay ? "card_ok" : "gate_press", 1); g.toggle(); LootMod.LOG.info("[шлюзы] {} {} «{}»", p.getGameProfile().getName(), g.open() ? "открывает" : "закрывает", g.name); } } if (j.t >= j.max) it.remove();
        }
    }
    @SubscribeEvent public static void stop(net.minecraftforge.event.server.ServerStoppedEvent e) { JOBS.clear(); }

    // ------------------------------------------------------------------ настройка
    static List<GateBE> all(Level l, BlockPos p, int r) { List<GateBE> o = new ArrayList<>(); for (int x = p.getX() - r >> 4; x <= p.getX() + r >> 4; x++) for (int z = p.getZ() - r >> 4; z <= p.getZ() + r >> 4; z++) if (l.hasChunk(x, z)) for (var b : ((LevelChunk) l.getChunk(x, z)).getBlockEntities().values()) if (b instanceof GateBE g && g.isCore() && g.getBlockPos().distSqr(p) <= r * r) o.add(g); o.sort(Comparator.comparingDouble(g -> g.getBlockPos().distSqr(p))); return o; }
    static GateBE near(Level l, BlockPos p, GateBE after, int r) { List<GateBE> a = all(l, p, r); return a.isEmpty() ? null : after == null ? a.get(0) : a.get((a.indexOf(after) + 1) % a.size()); }
    static void edit(ServerPlayer p, GateBE g, PanelBE e) {
        CompoundTag n = new CompoundTag(); if (e != null) { n.putLong("panel", e.getBlockPos().asLong()); n.putInt("near", all(p.level(), e.getBlockPos(), 64).size()); } if (g != null) { n.putLong("gate", g.getBlockPos().asLong()); n.putString("name", g.name); n.putString("key", g.key); n.putInt("auto", g.auto); n.putBoolean("siren", g.siren); n.putBoolean("open", g.open()); if (e != null) n.putInt("dist", (int) Math.sqrt(g.getBlockPos().distSqr(e.getBlockPos()))); } n.put("keys", Rooms.keyList()); Rooms.send(p, "gate", n);
    }
    public static void run(ServerPlayer p, String a, CompoundTag t) {
        if (!p.isCreative() || !p.hasPermissions(2)) return; Level l = p.level(); PanelBE e = t.contains("panel") && l.isLoaded(BlockPos.of(t.getLong("panel"))) && l.getBlockEntity(BlockPos.of(t.getLong("panel"))) instanceof PanelBE q ? q : null; GateBE g = t.contains("gate") && l.isLoaded(BlockPos.of(t.getLong("gate"))) && l.getBlockEntity(BlockPos.of(t.getLong("gate"))) instanceof GateBE q && q.isCore() ? q : null;
        switch (a) {
            case "g_set": if (g != null) { String s = t.getString("name").trim(); g.name = s.isEmpty() ? "Шлюз" : s.substring(0, Math.min(32, s.length())); g.key = t.getString("key"); g.auto = Math.max(0, Math.min(600, t.getInt("auto"))); g.siren = t.getBoolean("siren"); g.sync(); } return;
            case "g_test": if (g != null) g.toggle(); return;
            case "g_key": if (g != null) { g.key = Rooms.newKey(g.name, t.getString("kind")); g.sync(); } break;
            case "g_give": if (g != null && !g.key.isEmpty()) Rooms.giveKey(p, g.key); return;
            case "g_link": if (e != null) { g = near(l, e.getBlockPos(), e.gate(), 64); e.link(g); } break;
            default: return;
        } edit(p, g, e);
    }
}
