package ru.tvink.stalbase.client;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.*;
import net.minecraft.nbt.*;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.*;
import net.minecraftforge.client.event.*;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.*;
import ru.tvink.stalbase.Net;

/** На что смотрит игрок на базе: человек, гермодверь, ниша. Подпись у прицела, ПКМ — действие; фраза собеседника; затемнение при переходе. */
public final class Look {
    record Man(int e, String id, String name, String role) { }
    record Mark(String act, String id, String text, String hint, AABB b) { }
    static final Map<Integer, Man> MEN = new HashMap<>(); static final List<Mark> MARKS = new ArrayList<>(); static Man man; static Mark mark; static float show; static long fade, said; static String who = "", say = "", top = "", low = "";
    public static void init() { MinecraftForge.EVENT_BUS.register(new Look()); }
    public static void on(String a, CompoundTag t) {
        Minecraft mc = Minecraft.getInstance();
        switch (a) {
            case "man" -> MEN.put(t.getInt("e"), new Man(t.getInt("e"), t.getString("id"), t.getString("name"), t.getString("role")));
            case "marks" -> { MARKS.clear(); for (Tag q : t.getList("l", 10)) { CompoundTag c = (CompoundTag) q; int[] b = c.getIntArray("b"); MARKS.add(new Mark(c.getString("do"), c.getString("id"), c.getString("t"), c.getString("h"), new AABB(b[0], b[1], b[2], b[3] + 1, b[4] + 1, b[5] + 1))); } }
            case "fade" -> fade = System.currentTimeMillis();
            case "say" -> { who = t.getString("name"); say = t.getString("say"); said = System.currentTimeMillis(); }
            case "shop" -> { if (mc.screen instanceof ShopScreen s && s.id.equals(t.getString("id"))) s.data(t); else if (t.getBoolean("open")) mc.setScreen(new ShopScreen(t)); }
            case "guide" -> { if (mc.screen instanceof GuideScreen s) s.data(t); else if (t.getBoolean("open")) mc.setScreen(new GuideScreen(t)); }
        }
    }
    static Entity entity(String id) { Minecraft mc = Minecraft.getInstance(); if (mc.level != null) for (Man m : MEN.values()) if (m.id.equals(id)) { Entity e = mc.level.getEntity(m.e); if (e != null && e.isAlive()) return e; } return null; }
    /** прилавок перед торговцем взгляду не мешает: человек берётся, если между глазами и его головой чисто */
    private static void pick() {
        man = null; mark = null; Minecraft mc = Minecraft.getInstance(); if (mc.player == null || mc.level == null || mc.screen != null || mc.player.isSpectator()) return; Vec3 eye = mc.player.getEyePosition(), dir = mc.player.getViewVector(1), end = eye.add(dir.scale(6)); double wall = mc.level.clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, mc.player)).getLocation().distanceTo(eye), best = 99;
        for (Man m : MEN.values()) { Entity e = mc.level.getEntity(m.e); if (e == null || !e.isAlive() || e.distanceToSqr(mc.player) > 49) continue; var h = e.getBoundingBox().inflate(.2).clip(eye, end); if (h.isEmpty()) continue; double d = h.get().distanceTo(eye); if (d >= best || d > wall + .1 && mc.level.clip(new ClipContext(eye, e.getEyePosition(), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, mc.player)).getType() != HitResult.Type.MISS) continue; best = d; man = m; }
        if (man != null) return; for (Mark m : MARKS) { if (m.b.contains(eye) && m.act.equals("label")) continue; var h = m.b.clip(eye, end); double d = m.b.contains(eye) ? 0 : h.map(v -> v.distanceTo(eye)).orElse(99.); if (d > (m.act.equals("label") ? 4.5 : 5) || d >= best || d > wall + .7) continue; best = d; mark = m; }
        if (mark != null && mark.act.equals("npc")) for (Man m : MEN.values()) if (m.id.equals(mark.id)) { man = m; mark = null; break; }
    }
    @SubscribeEvent public void tick(TickEvent.ClientTickEvent e) { if (e.phase != TickEvent.Phase.END) return; Minecraft mc = Minecraft.getInstance(); if (mc.level == null) { MEN.clear(); MARKS.clear(); man = null; mark = null; return; } if (MEN.isEmpty() && MARKS.isEmpty()) { man = null; mark = null; } else pick(); boolean on = man != null || mark != null; show = Mth.clamp(show + (on ? .25f : -.2f), 0, 1); if (man != null) { top = man.name; low = man.role.isEmpty() ? "ПКМ — поговорить" : man.role + "  ·  ПКМ — поговорить"; } else if (mark != null) { top = mark.text; low = mark.hint; } }
    @SubscribeEvent(priority = EventPriority.HIGHEST) public void use(InputEvent.InteractionKeyMappingTriggered e) {
        if (!e.isUseItem()) return; Minecraft mc = Minecraft.getInstance(); pick(); CompoundTag t = new CompoundTag(); if (man != null) { t.putString("id", man.id); Net.send("talk", t); } else if (mark != null && (mark.act.equals("shelter") || mark.act.equals("leave"))) Net.send(mark.act, t); else return; e.setCanceled(true); e.setSwingHand(false); mc.player.swing(net.minecraft.world.InteractionHand.MAIN_HAND);
    }
    /** имя показывает наша подпись — стандартную табличку над головой прячем */
    @SubscribeEvent public void tag(RenderNameTagEvent e) { if (MEN.containsKey(e.getEntity().getId())) e.setResult(Event.Result.DENY); }
    @SubscribeEvent public void hud(RenderGuiEvent.Post e) {
        Minecraft mc = Minecraft.getInstance(); GuiGraphics g = e.getGuiGraphics(); int W = g.guiWidth(), H = g.guiHeight(); long now = System.currentTimeMillis();
        if (show > .02f && mc.screen == null && !mc.options.hideGui && !top.isEmpty()) { int a = (int) (show * 255), y = H / 2 + 22, w = Math.max(Kit.w(top, Kit.BOLD), Kit.w(low, Kit.UI)) + 20, x = W / 2 - w / 2; g.fill(x, y, x + w, y + 28, (int) (show * 150) << 24 | 0x0B0D0E); g.fill(x, y, x + 2, y + 28, a << 24 | 0xD9A441); if (a > 8) { Kit.mid(g, top, W / 2 + 1, y + 5, a << 24 | 0xE4E1D6, Kit.BOLD); Kit.mid(g, low, W / 2 + 1, y + 16, a << 24 | 0xA3A79E, Kit.UI); } }
        float s = (now - said) / 1000f, d = 2.2f + say.length() * .055f; if (!say.isEmpty() && s < d + .5f && mc.screen == null) { float k = Mth.clamp(Math.min(s * 5, (d + .5f - s) * 2), 0, 1); int a = (int) (k * 255); if (a > 8) { var l = Kit.font().split(Kit.t(say, Kit.UI), Math.min(300, W - 60)); int h = 18 + l.size() * 11, w = 0; for (var q : l) w = Math.max(w, Kit.font().width(q)); w = Math.max(w, Kit.w(who, Kit.BOLD)) + 24; int x = W / 2 - w / 2, y = H - 96 - h; g.fill(x, y, x + w, y + h, (int) (k * 190) << 24 | 0x0B0D0E); Kit.mid(g, who, W / 2, y + 5, a << 24 | 0xD9A441, Kit.BOLD); int ty = y + 16; for (var q : l) { g.drawString(Kit.font(), q, W / 2 - Kit.font().width(q) / 2, ty, a << 24 | 0xE4E1D6, false); ty += 11; } } }
        float f = (now - fade) / 1000f; if (f < 1.5f) { float k = f < .5f ? 1 : 1 - (f - .5f); g.pose().pushPose(); g.pose().translate(0, 0, 400); g.fill(0, 0, W, H, (int) (k * 255) << 24); g.pose().popPose(); }
    }
}
