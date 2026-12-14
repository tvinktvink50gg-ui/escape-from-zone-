package ru.tvink.stalnpc.ai.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.AbstractSliderButton;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import ru.tvink.stalnpc.ai.ZoneNet;
import ru.tvink.stalnpc.ai.ZoneOps;

import java.util.function.IntConsumer;

/**
 * Меню «Зоны патруля» (ПКМ Настройщиком НПС). Слева — отряды (с зоной и без), справа — зона выбранного отряда:
 * центр, радиус, точки маршрута; вторая вкладка — поводок и патруль для всех НПС.
 * Всё меняется на сервере (ZoneNet.EditPkt), сервер присылает обновлённый список — меню перерисовывается.
 */
public class ZoneScreen extends Screen {
    private static final int W = 420, H = 246, VIS = 8, PVIS = 4;
    private ZoneNet.ListPkt data;
    private String sel;
    private int page, scroll, pscroll, newRadius = 24;
    private String newName = "";
    private boolean confirmDel;
    private EditBox nameBox;
    private int L, T, R, RW, half;

    ZoneScreen(ZoneNet.ListPkt k) {
        super(Component.literal("Зоны патруля НПС"));
        data = k;
        sel = k.selected;
        if ((sel == null || sel.isEmpty() || find(sel) == null) && !k.list.isEmpty()) sel = k.list.get(0).name;
    }

    /** пакет от сервера: открыть меню или обновить открытое */
    public static void receive(ZoneNet.ListPkt k) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.screen instanceof ZoneScreen s) { s.update(k); return; }
        if (k.open) mc.setScreen(new ZoneScreen(k));
        else if (!k.status.isEmpty() && mc.player != null) mc.player.displayClientMessage(Component.literal(k.status), true);
    }

    private void update(ZoneNet.ListPkt k) {
        data = k;
        if (find(sel) == null && !k.selected.isEmpty()) sel = k.selected;
        rebuildWidgets();
    }

    private ZoneNet.Entry find(String n) {
        if (n == null) return null;
        for (ZoneNet.Entry e : data.list) if (e.name.equals(n)) return e;
        return null;
    }

    private void send(String op, int a) { ZoneNet.send(new ZoneNet.EditPkt(op, sel, a, 0)); }

    @Override protected void init() {
        L = (width - W) / 2; T = Math.max(4, (height - H) / 2);
        R = L + 146; RW = W - 152; half = (RW - 6) / 2;
        // ---- слева: отряды ----
        scroll = Mth.clamp(scroll, 0, Math.max(0, data.list.size() - VIS));
        for (int i = 0; i < VIS && scroll + i < data.list.size(); i++) {
            ZoneNet.Entry e = data.list.get(scroll + i);
            boolean me = e.name.equals(sel);
            String label = (me ? "§e▶ " : "") + (e.zone ? (e.here ? "§a◎ " : "§7◎ ") : "§7○ ") + "§f" + cut(e.name, 13) + " §7" + e.members;
            Button b = Button.builder(Component.literal(label), x -> {
                sel = e.name; confirmDel = false; pscroll = 0;
                ZoneNet.send(new ZoneNet.EditPkt("select", e.name, 0, 0));
                rebuildWidgets();
            }).bounds(L + 6, T + 20 + i * 20, 130, 19).build();
            b.setTooltip(Tooltip.create(Component.literal(e.name + "\n" + (e.zone ? (e.here ? "Есть зона" : "Зона в другом измерении") : "Зоны нет")
                    + "\nНПС этого отряда рядом: " + e.members)));
            addRenderableWidget(b);
        }
        nameBox = new EditBox(font, L + 7, T + 186, 90, 18, Component.literal("Новый отряд"));
        nameBox.setMaxLength(48);
        nameBox.setValue(newName);
        nameBox.setHint(Component.literal("§7новый отряд"));
        addRenderableWidget(nameBox);
        Button add = Button.builder(Component.literal("+"), b -> {
            String n = nameBox.getValue().trim();
            if (n.isEmpty()) return;
            sel = n; nameBox.setValue(""); newName = "";
            ZoneNet.Entry ex = find(n);
            if (ex != null && ex.zone && ex.here) { ZoneNet.send(new ZoneNet.EditPkt("select", n, 0, 0)); rebuildWidgets(); }  // уже есть — просто выбрать
            else ZoneNet.send(new ZoneNet.EditPkt("create", n, newRadius, 0));
        }).bounds(L + 102, T + 185, 34, 20).build();
        add.setTooltip(Tooltip.create(Component.literal("Создать зону для отряда с этим названием вокруг вас.\nНазвание должно совпадать с полем «отряд» в настройках НПС.")));
        addRenderableWidget(add);

        // ---- вкладки ----
        addRenderableWidget(Button.builder(Component.literal(page == 0 ? "§e[ Зона отряда ]" : "Зона отряда"), b -> { page = 0; rebuildWidgets(); })
                .bounds(R, T + 4, half, 18).build());
        addRenderableWidget(Button.builder(Component.literal(page == 1 ? "§e[ Поведение НПС ]" : "Поведение НПС"), b -> { page = 1; rebuildWidgets(); })
                .bounds(R + half + 6, T + 4, half, 18).build());

        if (page == 0) zonePage(); else cfgPage();

        // ---- низ ----
        Button home = Button.builder(Component.literal("Дом НПС — здесь"), b -> send("home", 6)).bounds(L + 6, T + 212, 130, 20).build();
        home.setTooltip(Tooltip.create(Component.literal("НПС в 6 блоках вокруг вас запомнят своё текущее место как «дом».\nОдиночки без зоны отряда не уходят от дома дальше радиуса поводка.")));
        addRenderableWidget(home);
        addRenderableWidget(Button.builder(Component.literal("Готово"), b -> onClose()).bounds(L + W - 106, T + 212, 100, 20).build());
    }

    private void zonePage() {
        ZoneNet.Entry e = find(sel);
        if (e == null) return;
        if (e.zone && e.here) {
            Button c = Button.builder(Component.literal("Центр — где я стою"), b -> send("center", 0)).bounds(R, T + 62, half, 20).build();
            c.setTooltip(Tooltip.create(Component.literal("Перенести центр зоны туда, где вы стоите")));
            addRenderableWidget(c);
            addRenderableWidget(slider(R + half + 6, T + 62, half, "Радиус", e.radius, 4, 128, v -> send("radius", v)));
            pscroll = Mth.clamp(pscroll, 0, Math.max(0, e.points.size() - PVIS));
            for (int i = 0; i < PVIS && pscroll + i < e.points.size(); i++) {
                int idx = pscroll + i;
                Button x = Button.builder(Component.literal("§c✕"), b -> send("delpoint", idx)).bounds(R + RW - 18, T + 102 + i * 16, 16, 14).build();
                x.setTooltip(Tooltip.create(Component.literal("Убрать точку №" + (idx + 1))));
                addRenderableWidget(x);
            }
            Button cp = Button.builder(Component.literal("Ночлег — где я стою"), b -> send("camp", 0)).bounds(R, T + 164, half, 20).build();
            cp.setTooltip(Tooltip.create(Component.literal("Ночью отряд соберётся здесь и сядет вокруг (если рядом костёр — вокруг костра), будут переговариваться.\nУтром — снова в патруль.")));
            addRenderableWidget(cp);
            if (e.camp != null) {
                Button cr = Button.builder(Component.literal("Убрать ночлег"), b -> send("camp", 1)).bounds(R + half + 6, T + 164, half, 20).build();
                addRenderableWidget(cr);
            }
            Button p = Button.builder(Component.literal("+ Точка — где я стою"), b -> send("point", 0)).bounds(R, T + 186, half, 20).build();
            p.setTooltip(Tooltip.create(Component.literal("Добавить точку маршрута там, где вы стоите.\nБыстрее: закройте меню и жмите Shift+ПКМ Настройщиком по земле.")));
            addRenderableWidget(p);
            Button d = Button.builder(Component.literal(confirmDel ? "§cТочно удалить?" : "Удалить зону"), b -> {
                if (!confirmDel) { confirmDel = true; rebuildWidgets(); return; }
                confirmDel = false; send("clear", 0);
            }).bounds(R + half + 6, T + 186, half, 20).build();
            addRenderableWidget(d);
        } else {
            addRenderableWidget(slider(R, T + 62, half, "Радиус", newRadius, 4, 128, v -> newRadius = v));
            Button c = Button.builder(Component.literal("Создать зону вокруг меня"), b -> send("create", newRadius)).bounds(R + half + 6, T + 62, half, 20).build();
            c.setTooltip(Tooltip.create(Component.literal("Зона с центром там, где вы стоите, и выбранным радиусом.\nПотом можно добавить точки маршрута.")));
            addRenderableWidget(c);
        }
    }

    private static final String[] CFG_NAME = { "Поводок одиночек", "Выход за зону в бою", "Не брать цели дальше", "Стоянка на точке", "Скорость патруля", "Память о враге в зоне", "Скорость обнаружения", "Реакция (до 1-го выстрела)" };
    private static final String[] CFG_UNIT = { " бл.", " бл.", " бл.", " с", "", " с", "%", " с" };
    private static final float[][] CFG_RANGE = { { 0, 128 }, { 0, 64 }, { 4, 96 }, { 0, 30 }, { 0.3f, 1.5f }, { 5, 300 }, { 10, 300 }, { 0, 1.5f } };
    private static final String[] CFG_TIP = {
            "Радиус вокруг «дома» для НПС без зоны отряда. 0 — без поводка (бродят где угодно)",
            "На сколько блоков НПС может выйти за границу своей зоны, пока идёт бой",
            "Цели дальше границы зоны (с выходом) ещё на столько блоков НПС не замечают и бросают",
            "Сколько ведущий стоит на точке патруля и осматривается (одиночки — втрое дольше)",
            "Шаг в патруле: 1 — обычная скорость НПС",
            "Сколько НПС ищут врага на своей территории после последнего контакта (увидели, услышали, напарник сообщил)",
            "Как быстро НПС замечают врага. Ближе, в поле зрения, бегом — быстрее; присев, в темноте, сбоку — медленнее",
            "Сколько НПС целится, прежде чем открыть огонь по только что замеченному врагу. Вплотную, при штурме и если снова увидел того, кого потерял меньше 3 с назад, — без задержки" };

    private void cfgPage() {
        for (int i = 0; i < ZoneOps.CFG.length; i++) {
            final int k = i;
            float lo = CFG_RANGE[i][0], hi = CFG_RANGE[i][1];
            int dec = i == 4 || i == 7 ? 2 : 0;
            AbstractSliderButton s = new AbstractSliderButton(R, T + 26 + i * 21, RW, 20, Component.empty(), (data.cfg[i] - lo) / (hi - lo)) {
                { updateMessage(); }
                float val() { float v = lo + (float) value * (hi - lo); float m = (float) Math.pow(10, dec); return Math.round(v * m) / m; }
                @Override protected void updateMessage() {
                    float v = val();
                    setMessage(Component.literal(CFG_NAME[k] + ": " + (dec == 0 ? String.valueOf((int) v) : String.format("%.2f", v)) + CFG_UNIT[k]));
                }
                @Override protected void applyValue() { data.cfg[k] = val(); }
                @Override public void onRelease(double mx, double my) {
                    super.onRelease(mx, my);
                    ZoneNet.send(new ZoneNet.EditPkt("cfg", ZoneOps.CFG[k], 0, val()));
                }
            };
            s.setTooltip(Tooltip.create(Component.literal(CFG_TIP[i])));
            addRenderableWidget(s);
        }
    }

    private AbstractSliderButton slider(int x, int y, int w, String name, int cur, int lo, int hi, IntConsumer onSet) {
        return new AbstractSliderButton(x, y, w, 20, Component.empty(), (cur - lo) / (double) (hi - lo)) {
            { updateMessage(); }
            int val() { return lo + (int) Math.round(value * (hi - lo)); }
            @Override protected void updateMessage() { setMessage(Component.literal(name + ": " + val() + " бл.")); }
            @Override protected void applyValue() {}
            @Override public void onRelease(double mx, double my) { super.onRelease(mx, my); onSet.accept(val()); }
        };
    }

    // ============================================================================================ отрисовка
    @Override public void render(GuiGraphics g, int mx, int my, float pt) {
        renderBackground(g);
        g.fill(L, T, L + W, T + H, 0xC0101410);
        g.fill(L + 141, T + 4, L + 142, T + 206, 0x60FFFFFF);
        g.drawString(font, "§lОтряды", L + 8, T + 8, 0xFFE0E0C0);
        if (data.list.isEmpty()) {
            g.drawString(font, "§7Нет ни зон,", L + 8, T + 24, 0xFFFFFFFF);
            g.drawString(font, "§7ни НПС с отрядом", L + 8, T + 34, 0xFFFFFFFF);
            g.drawString(font, "§7рядом. Впишите", L + 8, T + 44, 0xFFFFFFFF);
            g.drawString(font, "§7название внизу ↓", L + 8, T + 54, 0xFFFFFFFF);
        }
        if (data.list.size() > VIS) g.drawString(font, "§7колёсико: " + (scroll + 1) + "–" + Math.min(data.list.size(), scroll + VIS) + " из " + data.list.size(), L + 8, T + 176, 0xFFFFFFFF);

        if (page == 0) drawZone(g); else {
            g.drawString(font, "§7Общие для всех НПС, меняются на сервере сразу", R, T + 199, 0xFFFFFFFF);
        }
        if (!data.status.isEmpty()) g.drawString(font, cut(data.status, 70), L + 6, T + H - 10, 0xFFFFFFFF);
        super.render(g, mx, my, pt);
    }

    private void drawZone(GuiGraphics g) {
        ZoneNet.Entry e = find(sel);
        if (e == null) { g.drawString(font, "§7Выберите отряд слева или создайте новый", R, T + 30, 0xFFFFFFFF); return; }
        g.drawString(font, "§e" + cut(e.name, 40), R, T + 28, 0xFFFFFFFF);
        if (e.zone && e.here) {
            int d = (int) Math.sqrt(e.center.distSqr(new BlockPos(data.me.getX(), e.center.getY(), data.me.getZ())));
            g.drawString(font, "§7Центр §f" + e.center.toShortString() + " §7(до него " + d + " бл.)", R, T + 39, 0xFFFFFFFF);
            g.drawString(font, "§7НПС в зоне: §f" + e.members + (e.members == 0 ? " §c(проверьте поле «отряд»)" : "")
                    + " §7ночлег: §f" + (e.camp == null ? "нет" : e.camp.getX() + " " + e.camp.getY() + " " + e.camp.getZ()), R, T + 50, 0xFFFFFFFF);
            g.drawString(font, "§fМаршрут: " + (e.points.isEmpty() ? "§7нет — ходят по случайным местам в зоне" : "§a" + e.points.size() + " точ. по порядку, по кругу"), R, T + 88, 0xFFFFFFFF);
            for (int i = 0; i < PVIS && pscroll + i < e.points.size(); i++) {
                BlockPos p = e.points.get(pscroll + i);
                g.drawString(font, "§7" + (pscroll + i + 1) + ". §f" + p.getX() + " " + p.getY() + " " + p.getZ(), R + 4, T + 105 + i * 16, 0xFFFFFFFF);
            }
            if (e.points.size() > PVIS) g.drawString(font, "§7▲▼ колёсико", R + RW - 70, T + 88, 0xFFFFFFFF);
        } else if (e.zone) {
            g.drawString(font, "§cЗона в другом измерении", R, T + 39, 0xFFFFFFFF);
            g.drawString(font, "§7Создайте новую здесь — старая заменится", R, T + 50, 0xFFFFFFFF);
        } else {
            g.drawString(font, "§7Зоны нет: отряд держится у «дома» командира", R, T + 39, 0xFFFFFFFF);
            g.drawString(font, "§7(радиус поводка — вкладка справа). НПС: §f" + e.members, R, T + 50, 0xFFFFFFFF);
            g.drawString(font, "§7Встаньте в центр будущей зоны и создайте её.", R, T + 92, 0xFFFFFFFF);
        }
        if (!(e.zone && e.here)) g.drawString(font, "§8Пока Настройщик в руке, зоны видны частицами", R, T + 166, 0xFFFFFFFF);
    }

    @Override public boolean mouseScrolled(double mx, double my, double d) {
        int dir = d > 0 ? -1 : 1;
        if (mx < R) scroll = Mth.clamp(scroll + dir, 0, Math.max(0, data.list.size() - VIS));
        else { ZoneNet.Entry e = find(sel); if (e != null) pscroll = Mth.clamp(pscroll + dir, 0, Math.max(0, e.points.size() - PVIS)); }
        rebuildWidgets();
        return true;
    }

    @Override protected void rebuildWidgets() {
        if (nameBox != null) newName = nameBox.getValue();
        super.rebuildWidgets();
    }

    private static String cut(String s, int n) { return s.length() <= n ? s : s.substring(0, n - 1) + "…"; }

    @Override public boolean isPauseScreen() { return false; }
}
