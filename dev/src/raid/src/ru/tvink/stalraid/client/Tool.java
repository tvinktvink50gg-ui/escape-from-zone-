package ru.tvink.stalraid.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import java.util.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.*;
import net.minecraft.client.renderer.*;
import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.*;
import org.joml.Matrix4f;
import ru.tvink.stalraid.*;

/** Планшет рейдов в руке: метки в мире, инструменты, постановка точек. */
public final class Tool {
    static final String[] LOC = {"Высадка", "Выход", "Граница: угол 1", "Граница: угол 2", "Рубильник к выходу", "Враги"}, BASE = {"Точка базы (где стою)", "Мирная зона: угол 1", "Мирная зона: угол 2"};
    static int mode, foe; static boolean asked;
    static boolean held() { Player p = Minecraft.getInstance().player; return p != null && (p.getMainHandItem().is(StalRaid.TABLET.get()) || p.getOffhandItem().is(StalRaid.TABLET.get())); }
    static String[] modes() { return ClientData.loc() == null ? BASE : LOC; }
    static CompoundTag tag() { CompoundTag t = new CompoundTag(); t.putString("loc", ClientData.sel); return t; }
    static void cycle(int d) { int n = modes().length; mode = ((mode + d) % n + n) % n; }
    public static void open() { Net.send("e_get", new CompoundTag()); Minecraft.getInstance().setScreen(new EditorScreen()); }

    public static void use(BlockPos b, Direction f, Player p) {
        if (!StalRaid.editor(p)) { p.displayClientMessage(Component.literal("Планшет работает в творческом режиме у оператора"), true); return; } if (p.isShiftKeyDown()) { open(); return; }
        BlockPos q = p.level().getBlockState(b).getCollisionShape(p.level(), b).isEmpty() ? b : b.relative(f); CompoundTag t = tag(); int m = Math.min(mode, modes().length - 1);
        if (ClientData.loc() == null) { if (m == 0) Net.send("e_base", t); else { t.putLong("p", b.asLong()); t.putBoolean("b", m == 2); Net.send("e_corner", t); } say(p, BASE[m]); return; }
        switch (m) { case 0, 1 -> { t.putBoolean("exit", m == 1); t.putLong("p", q.asLong()); t.putFloat("yaw", p.getYRot()); Net.send("e_add", t); } case 2, 3 -> { t.putLong("p", b.asLong()); t.putBoolean("b", m == 3); Net.send("e_corner", t); }
            case 5 -> { t.putBoolean("foe", true); t.putLong("p", q.asLong()); t.putString("what", Foes.WHAT[foe][0]); Net.send("e_add", t); say(p, Foes.WHAT[foe][1] + " — " + ClientData.loc().name); return; }
            default -> { RaidData.Pt e = ClientData.pt(); if (e == null || !ClientData.selExit || ClientData.selFoe) { p.displayClientMessage(Component.literal("Сначала выбери выход в редакторе (или поставь новый)"), true); return; } t.putBoolean("exit", true); t.putInt("i", ClientData.selPt); t.putLong("sw", b.asLong()); t.putString("type", "switch"); Net.send("e_pt", t); } } say(p, LOC[m] + " — " + ClientData.loc().name);
    }
    static void say(Player p, String s) { p.displayClientMessage(Component.literal("✔ " + s), true); }

    record Mark(RaidData.Loc l, boolean exit, boolean foe, int i, RaidData.Pt p) { }
    static List<Mark> marks() { List<Mark> o = new ArrayList<>(); RaidData.Loc l = ClientData.loc(); if (l == null) return o; for (int i = 0; i < l.spawns.size(); i++) o.add(new Mark(l, false, false, i, l.spawns.get(i))); for (int i = 0; i < l.exits.size(); i++) o.add(new Mark(l, true, false, i, l.exits.get(i))); for (int i = 0; i < l.foes.size(); i++) o.add(new Mark(l, false, true, i, l.foes.get(i))); return o; }
    /** точка, на которую смотрит игрок */
    static Mark aim() { Player p = Minecraft.getInstance().player; Vec3 e = p.getEyePosition(), v = p.getViewVector(1); Mark b = null; double best = .996; for (Mark m : marks()) { Vec3 d = Vec3.atCenterOf(m.p.p).add(0, .7, 0).subtract(e); double c = d.normalize().dot(v), lim = Math.cos(Math.atan(1.2 / Math.max(1, d.length()))); if (c > Math.min(best, lim) && (b == null || c > best)) { best = c; b = m; } } return b; }
    static boolean attack() { if (!held() || !StalRaid.editor(Minecraft.getInstance().player)) return false; Mark m = aim(); if (m != null) { CompoundTag t = tag(); t.putBoolean("exit", m.exit); t.putBoolean("foe", m.foe); t.putInt("i", m.i); Net.send("e_rm", t); ClientData.selPt = -1; Minecraft.getInstance().player.displayClientMessage(Component.literal("Убрано: " + (m.foe ? Foes.title(m.p.what) : m.p.name)), true); } return true; }

    static void hud(GuiGraphics g, int W, int H) {
        if (!held() || Minecraft.getInstance().screen != null || !StalRaid.editor(Minecraft.getInstance().player)) return; if (!asked) { asked = true; Net.send("e_get", new CompoundTag()); } RaidData.Loc l = ClientData.loc(); String[] m = modes(); int w = 176, h = 38 + m.length * 12 + 26 + (l == null ? 0 : 11), x = 8, y = H / 2 - h / 2; Gui.box(g, x, y, w, h, 0xD0101415, 0); g.fill(x, y, x + 2, y + h, Gui.BLUE); Gui.text(g, l == null ? "База" : l.name, x + 9, y + 6, Gui.TEXT, Gui.BOLD); String s = l == null ? (ClientData.edit.hasBase ? "точка поставлена" : "точки ещё нет") : l.problem() != null ? l.problem() : "высадок " + l.spawns.size() + ", выходов " + l.exits.size(); Gui.text(g, s, x + 9, y + 18, l != null && l.problem() != null ? Gui.RED : Gui.DIM, Gui.UI); y += 34;
        for (int i = 0; i < m.length; i++) { boolean on = i == Math.min(mode, m.length - 1); if (on) g.fill(x + 5, y - 2, x + w - 4, y + 10, 0x406FA8C9); Gui.text(g, i == 5 ? "Враги: " + Foes.WHAT[foe][1] : m[i], x + 9, y, on ? 0xFFFFFFFF : Gui.DIM, Gui.UI); y += 12; } y += 3; Gui.text(g, "ПКМ — поставить, ЛКМ — убрать", x + 9, y, Gui.DIM, Gui.UI); Gui.text(g, "Shift+колесо — инструмент", x + 9, y + 11, Gui.DIM, Gui.UI); if (l != null) Gui.text(g, "Ctrl+колесо — какие враги", x + 9, y + 22, Gui.DIM, Gui.UI);
    }

    // ------------------------------------------------------------------ метки в мире (видны сквозь стены)
    static void world(PoseStack ps, Camera cam) {
        if (!held() || !StalRaid.editor(Minecraft.getInstance().player)) return; Vec3 c = cam.getPosition(); ps.pushPose(); ps.translate(-c.x, -c.y, -c.z); Matrix4f m = ps.last().pose(); RenderSystem.enableBlend(); RenderSystem.defaultBlendFunc(); RenderSystem.disableCull(); RenderSystem.disableDepthTest(); RenderSystem.depthMask(false); RenderSystem.setShader(GameRenderer::getPositionColorShader);
        BufferBuilder b = Tesselator.getInstance().getBuilder(); b.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_COLOR); RaidData.Loc l = ClientData.loc(); RaidData d = ClientData.edit; double y = c.y; Mark aim = aim();
        if (l != null && l.hasArea()) walls(b, m, l.x0, l.z0, l.x1 + 1, l.z1 + 1, y, 0xD9A441); if (l == null && d.bx1 > d.bx0) walls(b, m, d.bx0, d.bz0, d.bx1 + 1, d.bz1 + 1, y, 0x6FA8C9);
        if (l == null && d.hasBase) column(b, m, d.base, .35f, 0xD9A441, .5f, d.baseYaw, 14);
        for (Mark k : marks()) { boolean s = ClientData.selPt == k.i && ClientData.selExit == k.exit && ClientData.selFoe == k.foe || aim != null && aim.p == k.p; int col = k.foe ? 0xB06FD0 : k.exit ? 0xCF5A43 : 0x7DBE6A; if (k.foe && !s && k.p.p.distToCenterSqr(c) > 160 * 160) continue; column(b, m, k.p.p, .3f, col, s ? .75f : .4f, k.exit || k.foe ? Float.NaN : k.p.yaw, k.foe ? 5 : 12); if (k.foe) ring(b, m, k.p.p, k.p.r + .5f, col, s ? .7f : .3f); if (k.exit) { ring(b, m, k.p.p, k.p.r + .5f, col, s ? .8f : .45f); if (k.p.sw != null && k.p.type.equals("switch")) column(b, m, k.p.sw, .2f, 0x6FA8C9, .6f, Float.NaN, 4); } }
        Tesselator.getInstance().end(); MultiBufferSource.BufferSource bs = Minecraft.getInstance().renderBuffers().bufferSource();
        if (l == null && d.hasBase) name(ps, cam, bs, Vec3.atCenterOf(d.base).add(0, 2.4, 0), "База", 0xFFD9A441); for (Mark k : marks()) { if (k.foe) { if (k.p.p.distToCenterSqr(c) < 160 * 160) name(ps, cam, bs, Vec3.atCenterOf(k.p.p).add(0, 2.4, 0), foe(k.p), 0xFFD9A6F0); continue; } name(ps, cam, bs, Vec3.atCenterOf(k.p.p).add(0, 2.4, 0), k.p.name + (k.exit ? " · " + type(k.p) : ""), k.exit ? 0xFFF08A72 : 0xFFA6E08F); if (k.exit && k.p.sw != null && k.p.type.equals("switch")) name(ps, cam, bs, Vec3.atCenterOf(k.p.sw).add(0, 1.2, 0), "Рубильник: " + k.p.name, 0xFF9FCBE6); } bs.endBatch();
        RenderSystem.depthMask(true); RenderSystem.enableDepthTest(); RenderSystem.enableCull(); RenderSystem.disableBlend(); ps.popPose();
    }
    static String foe(RaidData.Pt p) { return Foes.title(p.what) + " ×" + p.n + (p.chance < 100 ? " · " + p.chance + " %" : ""); }
    static String type(RaidData.Pt p) { for (int i = 0; i < RaidData.TYPES.length; i++) if (RaidData.TYPES[i].equals(p.type)) return RaidData.TYPE_NAMES[i].toLowerCase(Locale.ROOT) + (p.type.equals("pay") ? " " + Hud.money(p.param) : p.type.equals("chance") ? " " + (p.param <= 0 ? 50 : p.param) + " %" : ""); return ""; }
    static void q(BufferBuilder b, Matrix4f m, double x0, double y0, double z0, double x1, double y1, double z1, double x2, double y2, double z2, double x3, double y3, double z3, int c, float a, float a2) { int r = c >> 16 & 255, g = c >> 8 & 255, l = c & 255; b.vertex(m, (float) x0, (float) y0, (float) z0).color(r, g, l, (int) (a * 255)).endVertex(); b.vertex(m, (float) x1, (float) y1, (float) z1).color(r, g, l, (int) (a * 255)).endVertex(); b.vertex(m, (float) x2, (float) y2, (float) z2).color(r, g, l, (int) (a2 * 255)).endVertex(); b.vertex(m, (float) x3, (float) y3, (float) z3).color(r, g, l, (int) (a2 * 255)).endVertex(); }
    static void walls(BufferBuilder b, Matrix4f m, double x0, double z0, double x1, double z1, double y, int c) { double lo = y - 14, hi = y + 18; for (int k = 0; k < 2; k++) { float a = k == 0 ? .16f : .55f; double p = k == 0 ? lo : y - 1.6, h = k == 0 ? hi : y - 1.45; q(b, m, x0, p, z0, x1, p, z0, x1, h, z0, x0, h, z0, c, a, k == 0 ? .02f : a); q(b, m, x0, p, z1, x1, p, z1, x1, h, z1, x0, h, z1, c, a, k == 0 ? .02f : a); q(b, m, x0, p, z0, x0, p, z1, x0, h, z1, x0, h, z0, c, a, k == 0 ? .02f : a); q(b, m, x1, p, z0, x1, p, z1, x1, h, z1, x1, h, z0, c, a, k == 0 ? .02f : a); } }
    static void column(BufferBuilder b, Matrix4f m, BlockPos p, float r, int c, float a, float yaw, double h) { double x = p.getX() + .5, y = p.getY(), z = p.getZ() + .5; Vec3 e = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition(); if (Math.hypot(e.x - x, e.z - z) < 1.5) h = 0; q(b, m, x - r, y, z - r, x + r, y, z - r, x + r, y + h, z - r, x - r, y + h, z - r, c, a, 0); q(b, m, x - r, y, z + r, x + r, y, z + r, x + r, y + h, z + r, x - r, y + h, z + r, c, a, 0); q(b, m, x - r, y, z - r, x - r, y, z + r, x - r, y + h, z + r, x - r, y + h, z - r, c, a, 0); q(b, m, x + r, y, z - r, x + r, y, z + r, x + r, y + h, z + r, x + r, y + h, z - r, c, a, 0); q(b, m, x - .5, y + .02, z - .5, x + .5, y + .02, z - .5, x + .5, y + .02, z + .5, x - .5, y + .02, z + .5, c, a * .8f, a * .8f);
        if (!Float.isNaN(yaw)) { double s = -Math.sin(Math.toRadians(yaw)), k = Math.cos(Math.toRadians(yaw)); q(b, m, x + s * .6 - k * .35, y + .05, z + k * .6 + s * .35, x + s * .6 + k * .35, y + .05, z + k * .6 - s * .35, x + s * 1.8, y + .05, z + k * 1.8, x + s * 1.8, y + .05, z + k * 1.8, c, a, a); } }
    static void ring(BufferBuilder b, Matrix4f m, BlockPos p, float r, int c, float a) { double x = p.getX() + .5, y = p.getY() + .05, z = p.getZ() + .5; int n = 40; for (int i = 0; i < n; i++) { double u = i * Math.PI * 2 / n, v = (i + 1) * Math.PI * 2 / n; q(b, m, x + Math.cos(u) * r, y, z + Math.sin(u) * r, x + Math.cos(v) * r, y, z + Math.sin(v) * r, x + Math.cos(v) * r, y + 1.4, z + Math.sin(v) * r, x + Math.cos(u) * r, y + 1.4, z + Math.sin(u) * r, c, a, 0); } }
    static void name(PoseStack ps, Camera cam, MultiBufferSource bs, Vec3 at, String s, int c) { double d = at.distanceTo(cam.getPosition()); float k = (float) (.025 * Math.max(1, d / 6.5)); ps.pushPose(); ps.translate(at.x, at.y, at.z); ps.mulPose(cam.rotation()); ps.scale(-k, -k, k); Component t = Gui.t(s + "  " + (int) d + " м", Gui.BOLD); Font f = Gui.font(); f.drawInBatch(t, -f.width(t) / 2f, 0, c, false, ps.last().pose(), bs, Font.DisplayMode.SEE_THROUGH, 0xA00B0D0E, 15728880); f.drawInBatch(t, -f.width(t) / 2f, 0, c, false, ps.last().pose(), bs, Font.DisplayMode.SEE_THROUGH, 0, 15728880); ps.popPose(); }
}
