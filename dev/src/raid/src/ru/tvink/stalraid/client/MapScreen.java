package ru.tvink.stalraid.client;

import java.util.*;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.nbt.*;
import ru.tvink.stalraid.*;

/** Карта рейдов: локации, режим ПвЕ/ПвП, отряд, кнопка «В рейд». В самом рейде показывает локацию и выходы. */
public class MapScreen extends Gui {
    static final String[] DIFF = {"", "лёгкая", "средняя", "сложная", "очень сложная", "смертельная"};
    static String sel = ""; static boolean pvp; final MapView map = new MapView(); int poll; boolean fitted;
    public MapScreen() { super("Карта рейдов"); }
    CompoundTag L() { return ClientData.lobby; }
    CompoundTag loc(String id) { for (Tag q : L().getList("locs", 10)) if (((CompoundTag) q).getString("id").equals(id)) return (CompoundTag) q; return null; }
    @Override protected void init() { if (ClientData.raid == null) Net.send("poll", new CompoundTag()); }
    @Override public void tick() { if (ClientData.raid != null || ++poll % 15 != 0) return; CompoundTag l = L(); if (l.getBoolean("lead") && (!l.getString("ploc").equals(sel) || l.getBoolean("ppvp") != pvp)) pick(sel); else Net.send("poll", new CompoundTag()); }

    @Override public void render(GuiGraphics g, int a, int b, float pt) {
        begin(g, a, b); g.fill(0, 0, width, height, BG); if (ClientData.raid != null) { inRaid(g); return; }
        CompoundTag l = L(); int pw = Math.min(210, width / 3), px = width - pw - 8; map.area(8, 26, px - 16, height - 34); if (!fitted) { fitted = true; if (loc("quarry") != null) { map.zoom = Math.min(map.w / 3060.0, map.h / 1900.0); map.cx = 582; } else map.zoom = Math.min(map.w, map.h) / 1900.0; map.clamp(); }
        boolean follow = l.contains("ploc") && !l.getBoolean("lead"); if (follow) { if (!l.getString("ploc").isEmpty()) sel = l.getString("ploc"); pvp = l.getBoolean("ppvp"); }
        text(g, "Карта рейдов", 10, 8, TEXT, BIG); int bx = px - 8 - 124; Runnable e = () -> mode(false), v = () -> mode(true); btn(g, bx, 5, 60, 16, "ПвЕ", !pvp, GREEN, follow ? null : e); btn(g, bx + 64, 5, 60, 16, "ПвП", pvp, RED, follow ? null : v);
        String mt = pvp ? "Игроки могут стрелять друг в друга" : "Игроки не ранят друг друга"; if (bx - 8 - w(mt, UI) > (l.getBoolean("op") ? 172 : 100)) text(g, mt, bx - 8 - w(mt, UI), 9, DIM, UI);
        map.begin(g); String hov = null; int col = pvp ? RED : GREEN;
        for (Tag q : l.getList("locs", 10)) { CompoundTag c = (CompoundTag) q; int[] r = c.getIntArray("a"); if (r.length < 4 || r[2] <= r[0]) continue; int x0 = map.sx(r[0]), y0 = map.sy(r[1]), x1 = map.sx(r[2] + 1), y1 = map.sy(r[3] + 1); if (map.in(mx, my) && mx >= x0 && mx < x1 && my >= y0 && my < y1) hov = c.getString("id"); }
        for (Tag q : l.getList("locs", 10)) pin(g, (CompoundTag) q, ((CompoundTag) q).getString("id").equals(sel), ((CompoundTag) q).getString("id").equals(hov), col);
        if (l.getBoolean("hasBase")) { var p = net.minecraft.core.BlockPos.of(l.getLong("bp")); int x = map.sx(p.getX()), y = map.sy(p.getZ()); MapView.dot(g, x, y, 5, 0xFF0B0D0E); MapView.dot(g, x, y, 4, AMBER); label(g, "База", x, y + 8, AMBER); } map.end(g);
        if (hov != null && !follow) { String h = hov; hits.add(0, new Hit(map.x, map.y, map.w, map.h, () -> pick(h))); }
        panel(g, l, px, pw, follow);
    }
    void mode(boolean v) { pvp = v; pick(sel); }
    void pick(String id) { sel = id; for (Tag q : L().getList("locs", 10)) { CompoundTag c = (CompoundTag) q; int[] a = c.getIntArray("a"); if (c.getString("id").equals(id) && a.length == 4 && (MapView.vx(a[0]) != a[0] || map.cx > 1024)) map.fit(a[0], a[1], a[2], a[3], .7); } if (L().getBoolean("lead")) { CompoundTag t = new CompoundTag(); t.putString("loc", id); t.putBoolean("pvp", pvp); Net.send("pick", t); } }
    void label(GuiGraphics g, String s, int x, int y, int c) { int w = w(s, BOLD); g.fill(x - w / 2 - 3, y - 2, x + w / 2 + 4, y + 10, 0xD00B0D0E); mid(g, s, x, y, c, BOLD); }
    void pin(GuiGraphics g, CompoundTag c, boolean on, boolean hov, int col) {
        int[] r = c.getIntArray("a"); if (r.length < 4 || r[2] <= r[0]) return; boolean ok = c.getBoolean("ok") && c.getBoolean(pvp ? "pvp" : "pve"); int k = ok ? on ? AMBER : TEXT : DIM; map.rect(g, r[0], r[1], r[2], r[3], on ? 0x40D9A441 : hov ? 0x28FFFFFF : 0x14FFFFFF, on ? AMBER : hov ? TEXT : 0x90E4E1D6);
        int x = map.sx((r[0] + r[2]) / 2.0), y = map.sy((r[1] + r[3]) / 2.0); CompoundTag s = c.getCompound(pvp ? "s1" : "s0"); label(g, c.getString("name"), x, y - 5, k); String t = !ok ? "закрыто" : s.contains("n") ? "идёт рейд: " + s.getInt("n") : null; if (t == null) level(g, x - 19, y + 9, c.getInt("diff")); else mid(g, t, x, y + 8, !ok ? DIM : s.contains("n") ? col : AMBER, UI);
    }
    static void level(GuiGraphics g, int x, int y, int d) { for (int i = 0; i < 5; i++) { g.fill(x + i * 8, y, x + i * 8 + 6, y + 6, i < d ? AMBER : 0xFF3A4144); } }

    void panel(GuiGraphics g, CompoundTag l, int x, int w, boolean follow) {
        box(g, x, 5, w, height - 13, PANEL, LINE); int y = 13, ix = x + 9, iw = w - 18; CompoundTag c = loc(sel);
        if (c == null) y = wrap(g, l.getList("locs", 10).isEmpty() ? "Локаций пока нет" : "Выбери локацию на карте", ix, y, iw, DIM) + 6;
        else {
            text(g, c.getString("name"), ix, y, TEXT, BIG); y += 15; level(g, ix, y + 1, c.getInt("diff")); text(g, DIFF[Math.min(5, c.getInt("diff"))], ix + 46, y, DIM, UI); y += 14; if (!c.getString("desc").isEmpty()) y = wrap(g, c.getString("desc"), ix, y, iw, DIM) + 4;
            y = row(g, ix, y, iw, "Время рейда", c.getInt("min") + " мин"); y = row(g, ix, y, iw, "Режим", pvp ? "ПвП" : "ПвЕ"); CompoundTag s = c.getCompound(pvp ? "s1" : "s0");
            if (s.contains("n")) { y = row(g, ix, y, iw, "В рейде сейчас", s.getInt("n") + ""); y = row(g, ix, y, iw, s.getInt("join") > 0 ? "Вход открыт ещё" : "Закончится через", time(s.getInt("join") > 0 ? s.getInt("join") : s.getInt("left"))); } else y = row(g, ix, y, iw, "Сейчас", "пусто"); y += 4;
        }
        g.fill(ix, y, ix + iw, y + 1, LINE); y += 7; ListTag party = l.getList("party", 10); boolean lead = l.getBoolean("lead") || party.isEmpty(); int bottom = height - 13 - 34;
        for (Tag q : l.getList("inv", 10)) { CompoundTag i = (CompoundTag) q; UUID u = i.getUUID("u"); text(g, i.getString("n") + " зовёт в отряд", ix, y + 1, AMBER, UI); y += 12; btn(g, ix, y, iw / 2 - 2, 14, "Принять", false, GREEN, () -> ans(u, true)); btn(g, ix + iw / 2 + 2, y, iw / 2 - 2, 14, "Отказать", false, RED, () -> ans(u, false)); y += 20; }
        text(g, "Отряд", ix, y, TEXT, BOLD); if (!party.isEmpty()) { btn(g, ix + iw - 50, y - 3, 50, 13, "Выйти", false, RED, () -> Net.send("leave", new CompoundTag())); } y += 14; if (party.isEmpty()) { text(g, "Ты один", ix, y, DIM, UI); y += 13; }
        boolean me = false, all = true; String mine = minecraft.player.getGameProfile().getName();
        for (Tag q : party) { CompoundTag m = (CompoundTag) q; boolean r = m.getBoolean("r") || m.getBoolean("l"); if (m.getString("n").equals(mine)) me = m.getBoolean("r"); all &= r; MapView.dot(g, ix + 3, y + 4, 2, r ? GREEN : DIM); text(g, m.getString("n"), ix + 10, y, TEXT, UI); String s = m.getBoolean("l") ? "командир" : r ? "готов" : "ждём"; text(g, s, ix + iw - w(s, UI), y, r ? GREEN : DIM, UI); y += 12; } y += 4;
        if (lead && party.size() < Party.MAX) { ListTag on = l.getList("online", 10); if (!on.isEmpty()) { text(g, "На сервере", ix, y, DIM, UI); y += 12; } for (Tag q : on) { if (y > bottom - 14) break; CompoundTag m = (CompoundTag) q; boolean r = m.getBoolean("raid"); text(g, m.getString("n"), ix, y + 2, r ? DIM : TEXT, UI); UUID u = m.getUUID("u"); btn(g, ix + iw - 54, y, 54, 13, r ? "в рейде" : "Позвать", false, AMBER, r ? null : () -> { CompoundTag t = new CompoundTag(); t.putUUID("u", u); Net.send("invite", t); }); y += 16; } }
        String no = null; if (l.getBoolean("raid")) no = "Ты уже в рейде"; else if (!l.getBoolean("base")) no = "Вернись на базу"; else if (c == null) no = "Выбери локацию"; else if (!c.getBoolean("ok")) no = c.getString("why"); else if (!c.getBoolean(pvp ? "pvp" : "pve")) no = "Нет такого режима"; else { CompoundTag s = c.getCompound(pvp ? "s1" : "s0"); if (s.contains("n") && s.getInt("join") <= 0) no = "Вход закрыт"; else if (lead && !all) no = "Ждём отряд"; }
        if (System.currentTimeMillis() - ClientData.errAt < 6000) { int n = font().split(t(ClientData.err, UI), iw).size(); wrap(g, ClientData.err, ix, bottom - n * 11, iw, RED); }
        if (!lead) btn(g, ix, height - 13 - 24, iw, 22, me ? "Не готов" : "Готов", me, GREEN, () -> Net.send("ready", new CompoundTag())); else btn(g, ix, height - 13 - 24, iw, 22, no == null ? "В рейд" : no, no == null, AMBER, no != null ? null : () -> { CompoundTag t = new CompoundTag(); t.putString("loc", sel); t.putBoolean("pvp", pvp); Net.send("go", t); });
        if (ClientData.lobby.getBoolean("op")) btn(g, 98, 5, 70, 16, "Редактор", false, BLUE, () -> { Net.send("e_get", new CompoundTag()); minecraft.setScreen(new EditorScreen()); });
    }
    void ans(UUID u, boolean y) { CompoundTag t = new CompoundTag(); t.putUUID("u", u); t.putBoolean("yes", y); Net.send("answer", t); }
    int row(GuiGraphics g, int x, int y, int w, String a, String b) { text(g, a, x, y, DIM, UI); text(g, b, x + w - w(b, UI), y, TEXT, UI); return y + 12; }

    /** в рейде: своя локация и свои выходы, без точки «я здесь» */
    void inRaid(GuiGraphics g) {
        CompoundTag r = ClientData.raid; int[] a = r.getIntArray("a"); map.area(8, 26, width - 16, height - 34); if (!fitted && a.length == 4) { fitted = true; map.fit(a[0], a[1], a[2], a[3], .9); }
        text(g, r.getString("loc"), 10, 8, TEXT, BIG); String s = (r.getBoolean("pvp") ? "ПвП" : "ПвЕ") + " · осталось " + time(ClientData.leftTicks()); text(g, s, width - 10 - w(s, BOLD), 10, ClientData.leftTicks() < 6000 ? RED : AMBER, BOLD); map.begin(g); map.rect(g, a[0], a[1], a[2], a[3], 0, AMBER);
        for (Tag q : r.getList("exits", 10)) { CompoundTag e = (CompoundTag) q; var p = net.minecraft.core.BlockPos.of(e.getLong("p")); int x = map.sx(p.getX()), y = map.sy(p.getZ()), c = Hud.color(e.getInt("st")); MapView.dot(g, x, y, 5, 0xFF0B0D0E); MapView.dot(g, x, y, 4, c); label(g, e.getString("name"), x, y + 8, c); mid(g, Hud.state(e), x, y + 20, TEXT, UI); } map.end(g);
    }
    @Override public boolean mouseDragged(double x, double y, int b, double dx, double dy) { if (map.in(x, y)) { map.move(dx, dy); return true; } return super.mouseDragged(x, y, b, dx, dy); }
    @Override public boolean mouseScrolled(double x, double y, double d) { if (map.in(x, y)) map.scroll(x, y, d); return true; }
    @Override public boolean keyPressed(int k, int s, int m) { if (ClientInit.MAP.matches(k, s)) { onClose(); return true; } return super.keyPressed(k, s, m); }
}
