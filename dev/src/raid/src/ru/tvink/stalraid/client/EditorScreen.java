package ru.tvink.stalraid.client;

import java.util.*;
import java.util.function.Consumer;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import ru.tvink.stalraid.*;

/** Редактор рейдов: слева локации, в середине карта, справа свойства. */
public class EditorScreen extends Gui {
    static final String[] TOOLS = {"Выбор", "Граница", "Высадка", "Выход", "Телепорт"}; static int tool; static final MapView map = new MapView(); static { map.free = true; } static boolean fitted;
    double dx0, dz0, dx1, dz1; boolean dragging, moved; final Map<EditBox, Consumer<String>> box = new LinkedHashMap<>(); boolean sure;
    public EditorScreen() { super("Редактор рейдов"); }
    static CompoundTag T() { return Tool.tag(); }
    CompoundTag P() { CompoundTag t = T(); t.putBoolean("exit", ClientData.selExit); t.putInt("i", ClientData.selPt); return t; }
    int pw() { return Math.min(196, width / 3); } int lw() { return Math.min(130, width / 5); }

    @Override protected void init() {
        box.clear(); int x = width - pw() - 8 + 9, w = pw() - 18; RaidData.Loc l = ClientData.loc(); RaidData.Pt p = ClientData.pt(); dirty = false; sure = false; if (l == null) return;
        if (p == null) { field(x, 42, w, l.name, 32, s -> set("name", s)); field(x, 72, w, l.desc, 160, s -> set("desc", s)); }
        else { field(x, 42, w, p.name, 32, s -> { CompoundTag t = P(); t.putString("name", s); Net.send("e_pt", t); }); if (ClientData.selExit && (p.type.equals("pay") || p.type.equals("chance"))) field(x, 104, w, String.valueOf(p.type.equals("chance") && p.param <= 0 ? 50 : p.param), 8, s -> { try { CompoundTag t = P(); t.putInt("param", Integer.parseInt(s.trim())); Net.send("e_pt", t); } catch (NumberFormatException ignored) { } }); }
    }
    void field(int x, int y, int w, String v, int max, Consumer<String> r) { EditBox b = new EditBox(font, x + 4, y + 4, w - 8, 12, Component.empty()); b.setBordered(false); b.setFormatter((q, i) -> net.minecraft.util.FormattedCharSequence.forward(q, net.minecraft.network.chat.Style.EMPTY.withFont(UI))); b.setMaxLength(max); b.setValue(v); b.moveCursorToStart(); b.setResponder(s -> { r.accept(s); }); b.setTextColor(TEXT & 0xFFFFFF); addRenderableWidget(b); box.put(b, r); }
    void set(String k, String v) { CompoundTag t = T(); t.putString(k, v); Net.send("e_loc", t); }
    void num(String k, int v) { CompoundTag t = T(); t.putInt(k, v); Net.send("e_loc", t); }
    void flag(String k, boolean v) { CompoundTag t = T(); t.putBoolean(k, v); Net.send("e_loc", t); }
    void choose(String id, boolean ex, int i) { ClientData.sel = id; ClientData.selExit = ex; ClientData.selPt = i; Tool.mode = Math.min(Tool.mode, Tool.modes().length - 1); rebuildWidgets(); }

    @Override public void render(GuiGraphics g, int a, int b, float pt) {
        if (dirty) rebuildWidgets(); begin(g, a, b); g.fill(0, 0, width, height, BG); int lw = lw(), pw = pw(); RaidData d = ClientData.edit; RaidData.Loc l = ClientData.loc(); var me = minecraft.player;
        box(g, 8, 5, lw, height - 13, PANEL, LINE); text(g, "Локации", 17, 12, TEXT, BOLD); int y = 27; item(g, 12, y, lw - 8, "База", d.hasBase ? "точка поставлена" : "точки нет", l == null, d.hasBase ? DIM : RED, () -> choose("", false, -1)); y += 28;
        for (RaidData.Loc q : d.locs.values()) { if (y > height - 60) break; String s = q.problem() != null ? q.problem() : "высадок " + q.spawns.size() + ", выходов " + q.exits.size(); item(g, 12, y, lw - 8, q.name, s, q == l && true, q.problem() != null ? RED : DIM, () -> { choose(q.id, false, -1); if (q.hasArea()) map.fit(q.x0, q.z0, q.x1, q.z1, .85); }); y += 28; }
        if (d.locs.isEmpty()) btn(g, 12, y, lw - 8, 16, "Заготовки Зоны", false, AMBER, () -> Net.send("e_preset", new CompoundTag()));
        btn(g, 12, height - 28, lw - 8, 16, "+ Новая локация", false, GREEN, () -> { CompoundTag t = new CompoundTag(); if (me != null) { int x = me.getBlockX(), z = me.getBlockZ(); t.putIntArray("a", new int[]{x - 100, z - 100, x + 100, z + 100}); } Net.send("e_new", t); tool = 1; });
        int X = 8 + lw + 6; map.area(X, 26, width - pw - 14 - X, height - 34 - 16); if (!fitted) { fitted = true; if (l != null && l.hasArea()) map.fit(l.x0, l.z0, l.x1, l.z1, .85); else if (me != null && Math.abs(me.getX()) > 1100) { map.zoom = 1; map.cx = me.getX(); map.cz = me.getZ(); } }
        int n = TOOLS.length, bw = (map.w - (n - 1) * 3) / n; for (int i = 0; i < n; i++) { int k = i; boolean can = l != null && i > 0 || i == 0 || i == 4 || l == null && i == 1; btn(g, X + i * (bw + 3), 5, bw, 16, TOOLS[i], tool == i, AMBER, can ? () -> tool = k : null); }
        map.begin(g); if (d.bx1 > d.bx0) map.rect(g, d.bx0, d.bz0, d.bx1, d.bz1, l == null ? 0x306FA8C9 : 0x106FA8C9, BLUE); for (RaidData.Loc q : d.locs.values()) if (q.hasArea()) { map.rect(g, q.x0, q.z0, q.x1, q.z1, q == l ? 0x20D9A441 : 0, q == l ? AMBER : 0x70E4E1D6); if (q != l) mid(g, q.name, map.sx((q.x0 + q.x1) / 2.0), map.sy((q.z0 + q.z1) / 2.0) - 4, DIM, UI); }
        if (d.hasBase) { int x = map.sx(d.base.getX() + .5), z = map.sy(d.base.getZ() + .5); MapView.dot(g, x, z, 4, 0xFF0B0D0E); MapView.dot(g, x, z, 3, AMBER); mid(g, "База", x, z + 6, AMBER, UI); }
        if (l != null) { pts(g, l.spawns, false); pts(g, l.exits, true); } if (me != null) MapView.arrow(g, map.sx(me.getX()), map.sy(me.getZ()), me.getYRot(), 0xFFFFFFFF); if (dragging && tool == 1) map.rect(g, (int) Math.min(dx0, dx1), (int) Math.min(dz0, dz1), (int) Math.max(dx0, dx1), (int) Math.max(dz0, dz1), 0x30D9A441, 0xFFFFFFFF); map.end(g);
        String hint = switch (tool) { case 1 -> "Протяни прямоугольник"; case 2 -> "Клик — новая высадка"; case 3 -> "Клик — новый выход"; case 4 -> "Клик — перенестись туда"; default -> "Клик — выбрать, колесо — ближе"; }; text(g, hint, X, height - 20, DIM, UI); if (map.in(mx, my)) { String s = (int) Math.floor(map.wx(mx)) + ", " + (int) Math.floor(map.wz(my)); text(g, s, X + map.w - w(s, UI), height - 20, TEXT, UI); }
        props(g, d, l); for (EditBox e : box.keySet()) { box(g, e.getX() - 4, e.getY() - 4, e.getWidth() + 8, 16, 0xFF0F1213, e.isFocused() ? AMBER : LINE); } super.render(g, a, b, pt);
    }
    void item(GuiGraphics g, int x, int y, int w, String a, String b, boolean on, int c, Runnable r) { boolean o = over(x, y, w, 25); if (on || o) g.fill(x, y, x + w, y + 25, on ? 0x40D9A441 : HOVER); if (on) g.fill(x, y, x + 2, y + 25, AMBER); text(g, font.plainSubstrByWidth(a, w - 12), x + 7, y + 3, TEXT, UI); text(g, b, x + 7, y + 14, c, UI); hits.add(new Hit(x, y, w, 25, r)); }
    void pts(GuiGraphics g, List<RaidData.Pt> L, boolean ex) { for (int i = 0; i < L.size(); i++) { RaidData.Pt p = L.get(i); int x = map.sx(p.p.getX() + .5), y = map.sy(p.p.getZ() + .5); boolean s = ClientData.selPt == i && ClientData.selExit == ex; if (s) MapView.dot(g, x, y, 6, 0xFFFFFFFF); MapView.dot(g, x, y, 4, 0xFF0B0D0E); if (ex) g.fill(x - 3, y - 3, x + 4, y + 4, RED); else MapView.dot(g, x, y, 3, GREEN); if (s || Math.abs(mx - x) < 7 && Math.abs(my - y) < 7 || map.zoom > .9) mid(g, p.name, x, y + 8, ex ? 0xFFF08A72 : 0xFFA6E08F, UI); } }

    void props(GuiGraphics g, RaidData d, RaidData.Loc l) {
        int w = pw() - 18, x0 = width - pw() - 8, x = x0 + 9, y; box(g, x0, 5, pw(), height - 13, PANEL, LINE); RaidData.Pt p = ClientData.pt();
        if (l == null) { text(g, "База", x, 13, TEXT, BIG); y = wrap(g, "Сюда игроки попадают при первом входе, после рейда и после смерти.", x, 30, w, DIM) + 6; btn(g, x, y, w, 16, "Точка базы — где я стою", false, AMBER, () -> Net.send("e_base", T())); y += 20; if (d.hasBase) { btn(g, x, y, w, 16, "Перенестись на базу", false, BLUE, () -> { CompoundTag t = new CompoundTag(); t.putString("loc", "-"); t.putBoolean("base", true); t.putInt("i", -1); Net.send("e_tp", t); onClose(); }); y += 24; } y = wrap(g, "Мирная зона: внутри нельзя ранить игроков и ломать блоки, и только отсюда уходят в рейд. Выбери «Граница» и протяни её по карте.", x, y, w, DIM) + 4; text(g, d.bx1 > d.bx0 ? (d.bx1 - d.bx0 + 1) + " × " + (d.bz1 - d.bz0 + 1) + " блоков" : "не задана", x, y, d.bx1 > d.bx0 ? GREEN : RED, UI); y += 16; if (d.bx1 > d.bx0) { btn(g, x, y, w, 16, d.locked ? "Уйти пешком: нельзя" : "Уйти пешком: можно", d.locked, AMBER, () -> Net.send("e_lock", T())); wrap(g, d.locked ? "Кто выйдет за зону не через рейд, вернётся на базу." : "Игроки могут гулять по основной карте.", x, y + 20, w, DIM); } return; }
        if (p != null) {
            text(g, ClientData.selExit ? "Выход" : "Высадка", x, 13, TEXT, BIG); btn(g, x + w - 50, 11, 50, 14, "Назад", false, DIM, () -> choose(l.id, false, -1)); text(g, "Название", x, 31, DIM, UI); y = 64;
            if (ClientData.selExit) { int k = Arrays.asList(RaidData.TYPES).indexOf(p.type); btn(g, x, y, w, 16, "Вид: " + RaidData.TYPE_NAMES[Math.max(0, k)], true, AMBER, () -> { CompoundTag t = P(); t.putString("type", RaidData.TYPES[(k + 1) % RaidData.TYPES.length]); if (RaidData.TYPES[(k + 1) % 4].equals("pay")) t.putInt("param", 5000); if (RaidData.TYPES[(k + 1) % 4].equals("chance")) t.putInt("param", 50); Net.send("e_pt", t); p.type = RaidData.TYPES[(k + 1) % 4]; p.param = p.type.equals("pay") ? 5000 : 50; dirty = true; }); y = 92;
                switch (p.type) { case "pay" -> text(g, "Цена, ₽", x, y, DIM, UI); case "chance" -> text(g, "Шанс, что открыт, %", x, y, DIM, UI); case "switch" -> y = wrap(g, p.sw == null ? "Рубильник не выбран. Возьми планшет, инструмент «Рубильник к выходу», и нажми ПКМ по рычагу." : "Рычаг: " + p.sw.toShortString(), x, y, w, p.sw == null ? RED : GREEN); default -> { } } y = 128;
                text(g, "Радиус зоны", x, y + 4, DIM, UI); step(g, x + w - 70, y, p.r, 1, v -> { CompoundTag t = P(); t.putInt("r", v); Net.send("e_pt", t); }); y += 22; }
            text(g, p.p.toShortString(), x, y, DIM, UI); y += 14; btn(g, x, y, w, 16, "Перенестись сюда", false, BLUE, () -> { Net.send("e_tp", P()); onClose(); }); y += 19; btn(g, x, y, w, 16, "Поставить, где я стою", false, AMBER, () -> { CompoundTag t = P(); t.putLong("p", minecraft.player.blockPosition().asLong()); t.putFloat("yaw", minecraft.player.getYRot()); Net.send("e_pt", t); }); y += 19;
            btn(g, x, height - 32, w, 16, "Удалить точку", false, RED, () -> { Net.send("e_rm", P()); choose(l.id, false, -1); }); return;
        }
        text(g, "Локация", x, 13, TEXT, BIG); text(g, "Название", x, 31, DIM, UI); text(g, "Описание", x, 61, DIM, UI); y = 96; text(g, "Сложность", x, y + 4, DIM, UI); step(g, x + w - 70, y, l.diff, 1, v -> num("diff", v)); y += 19; text(g, "Рейд, минут", x, y + 4, DIM, UI); step(g, x + w - 70, y, l.minutes, 5, v -> num("min", v)); y += 19; text(g, "Вход открыт, минут", x, y + 4, DIM, UI); step(g, x + w - 70, y, l.join, 1, v -> num("join", v)); y += 21;
        int t3 = (w - 8) / 3; btn(g, x, y, t3, 15, "ПвЕ", l.pve, GREEN, () -> flag("pve", !l.pve)); btn(g, x + t3 + 4, y, t3, 15, "ПвП", l.pvp, RED, () -> flag("pvp", !l.pvp)); btn(g, x + 2 * t3 + 8, y, t3, 15, l.open ? "Открыта" : "Закрыта", l.open, AMBER, () -> flag("open", !l.open)); y += 21;
        for (boolean ex : new boolean[]{false, true}) { List<RaidData.Pt> L = ex ? l.exits : l.spawns; text(g, ex ? "Выходы" : "Высадки", x, y + 2, TEXT, BOLD); btn(g, x + w - 76, y - 1, 76, 13, "+ где стою", false, ex ? RED : GREEN, () -> { CompoundTag t = T(); t.putBoolean("exit", ex); t.putLong("p", minecraft.player.blockPosition().asLong()); t.putFloat("yaw", minecraft.player.getYRot()); Net.send("e_add", t); }); y += 15; for (int i = 0; i < L.size() && y < height - (ex ? 44 : 96); i++) { int k = i; boolean o = over(x, y, w, 11); if (o) g.fill(x, y - 1, x + w, y + 10, HOVER); text(g, L.get(i).name, x + 3, y, ex ? 0xFFF08A72 : 0xFFA6E08F, UI); if (ex) { String s = Tool.type(L.get(i)); text(g, s, x + w - w(s, UI) - 2, y, DIM, UI); } hits.add(new Hit(x, y - 1, w, 11, () -> { choose(l.id, ex, k); map.cx = L.get(k).p.getX(); map.cz = L.get(k).p.getZ(); map.zoom = Math.max(map.zoom, 1); })); y += 11; } y += 5; }
        if (l.spawns.isEmpty() && l.exits.isEmpty() && l.hasArea()) btn(g, x, y, w, 16, "Расставить автоматически", false, AMBER, () -> Net.send("e_auto", T()));
        btn(g, x, height - 32, w, 16, sure ? "Точно удалить?" : "Удалить локацию", sure, RED, () -> { if (!sure) { sure = true; return; } Net.send("e_del", T()); choose("", false, -1); });
    }
    void step(GuiGraphics g, int x, int y, int v, int d, Consumer<Integer> r) { btn(g, x, y, 16, 15, "−", false, AMBER, () -> r.accept(v - d)); mid(g, v + "", x + 35, y + 4, TEXT, BOLD); btn(g, x + 54, y, 16, 15, "+", false, AMBER, () -> r.accept(v + d)); }

    @Override public boolean mouseClicked(double x, double y, int b) {
        if (map.in(x, y)) { setFocused(null); dragging = true; moved = false; dx0 = dx1 = map.wx(x); dz0 = dz1 = map.wz(y); return true; } return super.mouseClicked(x, y, b);
    }
    @Override public boolean mouseDragged(double x, double y, int b, double dx, double dy) { if (!dragging) return super.mouseDragged(x, y, b, dx, dy); moved = true; if (tool == 1 && b == 0) { dx1 = map.wx(x); dz1 = map.wz(y); } else map.move(dx, dy); return true; }
    @Override public boolean mouseReleased(double x, double y, int b) {
        if (!dragging) return super.mouseReleased(x, y, b); dragging = false; int wx = (int) Math.floor(map.wx(x)), wz = (int) Math.floor(map.wz(y)); CompoundTag t = T(); long at = new BlockPos(wx, 64, wz).asLong();
        if (tool == 1 && moved && Math.abs(dx1 - dx0) > 4 && Math.abs(dz1 - dz0) > 4) { t.putIntArray("a", new int[]{(int) Math.floor(dx0), (int) Math.floor(dz0), (int) Math.floor(dx1), (int) Math.floor(dz1)}); Net.send(ClientData.loc() == null ? "e_barea" : "e_loc", t); tool = 0; return true; }
        if (moved) return true; RaidData.Loc l = ClientData.loc();
        if ((tool == 2 || tool == 3) && l != null) { t.putBoolean("exit", tool == 3); t.putLong("p", at); t.putBoolean("top", true); Net.send("e_add", t); } else if (tool == 4) { t.putLong("p", at); t.putInt("i", -1); t.putString("loc", ""); Net.send("e_tp", t); onClose(); tool = 0; }
        else if (tool == 0) { if (l != null) for (Tool.Mark m : Tool.marks()) if (Math.abs(map.sx(m.p().p.getX() + .5) - x) < 7 && Math.abs(map.sy(m.p().p.getZ() + .5) - y) < 7) { choose(l.id, m.exit(), m.i()); return true; } for (RaidData.Loc q : ClientData.edit.locs.values()) if (q.hasArea() && q.inside(wx, wz, 0)) { choose(q.id, false, -1); return true; } } return true;
    }
    @Override public boolean mouseScrolled(double x, double y, double d) { if (map.in(x, y)) map.scroll(x, y, d); return true; }
    @Override public void onClose() { super.onClose(); }
}
