package ru.tvink.stalpoly.client;

import com.tacz.guns.api.TimelessAPI;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.ItemStack;
import ru.stalker.stalinv.Sizes;
import ru.tvink.stalpoly.StalPoly;

import java.util.*;

/** Меню полигона: слева разделы, справа — вещи и кнопки. Щелчок — сразу надето, взято или поставлено. */
final class PolyScreen extends Screen {
    private static final int BG = 0xE80B0D0E, PANEL = 0xF2141819, LINE = 0xFF2B3133, HOVER = 0xFF232A2C, AMBER = 0xFFD9A441, TEXT = 0xFFE4E1D6, DIM = 0xFF8B8F88;
    private static final ResourceLocation UI = new ResourceLocation("stalraid", "ui"), BOLD = new ResourceLocation("stalraid", "bold");
    private static final String[] TABS = {"Места", "Оружие", "Костюмы", "Броня и маски", "Вещи", "Враги", "Мир", "Выставка"};
    private static int tab, count = 1, dist = 15, scroll; private static boolean still; private static String filter = "", kind = "все";
    private record Hit(int x, int y, int w, int h, Runnable run) {}
    private final List<Hit> hits = new ArrayList<>(); private int mx, my, max; private ItemStack tip = ItemStack.EMPTY; private String hint;
    private static final Map<String, List<ItemStack>> CACHE = new HashMap<>();
    PolyScreen() { super(Component.literal("Полигон")); }
    @Override public boolean isPauseScreen() { return false; }

    private static Component t(String s, ResourceLocation f) { return Component.literal(s).withStyle(Style.EMPTY.withFont(f)); }
    private void text(GuiGraphics g, String s, int x, int y, int c, ResourceLocation f) { g.drawString(font, t(s, f), x, y, c, false); }
    private static void box(GuiGraphics g, int x, int y, int w, int h, int fill, int line) { g.fill(x, y, x + w, y + h, fill); g.fill(x, y, x + w, y + 1, line); g.fill(x, y + h - 1, x + w, y + h, line); g.fill(x, y, x + 1, y + h, line); g.fill(x + w - 1, y, x + w, y + h, line); }
    private boolean over(int x, int y, int w, int h) { return mx >= x && my >= y && mx < x + w && my < y + h; }
    private void btn(GuiGraphics g, int x, int y, int w, int h, String s, boolean on, Runnable r) { boolean o = over(x, y, w, h); box(g, x, y, w, h, on ? 0x48D9A441 : o ? HOVER : 0xFF1A1F21, on || o ? AMBER : LINE); int tw = font.width(t(s, UI)); text(g, s, x + (w - tw) / 2, y + (h - 8) / 2, on ? 0xFFFFFFFF : TEXT, UI); hits.add(new Hit(x, y, w, h, r)); }
    private static void send(String a) { CompoundTag t = new CompoundTag(); t.putInt("n", count); t.putInt("d", dist); t.putBoolean("still", still); t.putBoolean("stack", hasShiftDown()); StalPoly.send(a, t); }
    private void go(String a) { send(a); onClose(); }

    @Override public void render(GuiGraphics g, int a, int b, float pt) {
        mx = a; my = b; hits.clear(); tip = ItemStack.EMPTY; hint = null; g.fill(0, 0, width, height, 0x90000000); int W = Math.min(width - 24, 560), H = Math.min(height - 20, 330), X = (width - W) / 2, Y = (height - H) / 2; box(g, X, Y, W, H, BG, LINE); text(g, "ПОЛИГОН", X + 10, Y + 9, AMBER, BOLD); int y = Y + 26; for (int i = 0; i < TABS.length; i++) { int k = i; btn(g, X + 8, y, 92, 18, TABS[i], tab == i, () -> { tab = k; scroll = 0; kind = "все"; }); y += 21; }
        y = Y + H - 87; btn(g, X + 8, y, 92, 18, "Вылечить", false, () -> send("heal")); btn(g, X + 8, y + 21, 92, 18, "Патроны", false, () -> send("ammo")); btn(g, X + 8, y + 42, 92, 18, "Убрать врагов", false, () -> send("clear")); btn(g, X + 8, y + 63, 92, 18, "Обратно в мир", false, () -> go("go:back"));
        int x0 = X + 108, y0 = Y + 8, w = W - 116, h = H - 16; box(g, x0, y0, w, h, PANEL, LINE); g.enableScissor(x0 + 1, y0 + 1, x0 + w - 1, y0 + h - 1);
        switch (tab) { case 0 -> places(g, x0 + 8, y0 + 8, w - 16); case 1 -> guns(g, x0 + 8, y0 + 8, w - 16, h - 16); case 2 -> grid(g, x0 + 8, y0 + 8, w - 16, h - 16, "suits", true); case 3 -> grid(g, x0 + 8, y0 + 8, w - 16, h - 16, "gear", true); case 4 -> grid(g, x0 + 8, y0 + 8, w - 16, h - 16, "stuff", false); case 5 -> foes(g, x0 + 8, y0 + 8, w - 16); case 6 -> world(g, x0 + 8, y0 + 8, w - 16); default -> show(g, x0 + 8, y0 + 8, w - 16); }
        g.disableScissor(); if (!tip.isEmpty()) g.renderTooltip(font, tip, mx, my); else if (hint != null) g.renderTooltip(font, font.split(Component.literal(hint), 190), mx, my);
    }
    private int head(GuiGraphics g, String s, int x, int y) { text(g, s, x, y, DIM, UI); return y + 13; }
    private void rows(GuiGraphics g, int x, int y, int w, int cols, String[][] b, boolean close) { int bw = (w - (cols - 1) * 5) / cols; for (int i = 0; i < b.length; i++) { String[] q = b[i]; int bx = x + i % cols * (bw + 5), by = y + i / cols * 24; btn(g, bx, by, bw, 20, q[0], false, () -> { if (close) go(q[1]); else send(q[1]); }); if (q.length > 2 && over(bx, by, bw, 20)) hint = q[2]; } }

    private void places(GuiGraphics g, int x, int y, int w) {
        y = head(g, "Отдельный мир полигона. Щелчок — ты там; «Обратно в мир» вернёт туда, откуда пришёл.", x, y); rows(g, x, y, w, 2, new String[][]{{"Площадка", "go:hub"}, {"Тир 100 м", "go:range", "Манекены в разной броне показывают урон, часть тела и урон в секунду"}, {"Дом для штурма", "go:house", "Два этажа. Врагов в дом ставит раздел «Враги»"}, {"Движения", "go:moves", "Присед, ползком, прыжки, выглядывание, лестница"}, {"Шлюзы и двери", "go:doors"}, {"Ящики для обыска", "go:boxes"}, {"Аномалии", "go:anomaly"}, {"Тёмная комната", "go:dark", "Фонарь, приборы, лампы"}, {"Арена мутантов", "go:pit", "Яма, смотреть с мостков"}}, true);
        y += 24 * 5 + 8; y = head(g, "Игрок", x, y); rows(g, x, y, w, 2, new String[][]{{"Творческий или выживание", "mode", "В выживании патроны тратятся и урон настоящий"}, {"Бессмертие вкл/выкл", "god"}, {"Снять всё с себя", "strip"}, {"Перестроить полигон", "rebuild", "Если что-то сломал"}}, false);
    }
    // ------------------------------------------------------------------ списки вещей
    private static List<ItemStack> list(String k) {
        return CACHE.computeIfAbsent(k, q -> { List<ItemStack> l = new ArrayList<>();
            for (var it : BuiltInRegistries.ITEM) { var id = BuiltInRegistries.ITEM.getKey(it); String ns = id.getNamespace(), p = id.getPath(); ItemStack s = new ItemStack(it); boolean gear = ns.equals("stalarmor") && (Sizes.slot(s, "vest") || Sizes.slot(s, "rig") || Sizes.slot(s, "helmet") || Sizes.slot(s, "mask") || p.equals("filter")); boolean suit = (ns.equals("stalmil") || ns.equals("stalarts") && p.contains("suit")) && it instanceof net.minecraft.world.item.Equipable; boolean stuff = !gear && !suit && !(it instanceof net.minecraft.world.item.ArmorItem) && !p.contains("suit") && (ns.equals("stalnpc") || ns.equals("stalbleed") || ns.equals("stalarmor") || ns.equals("stalloot") || ns.equals("stalarts") || ns.equals("stalraid") || ns.equals("stalcases") || ns.equals("stalunder")); if (k.equals("suits") && suit || k.equals("gear") && gear || k.equals("stuff") && stuff) l.add(s); } return l; });
    }
    private void grid(GuiGraphics g, int x, int y, int w, int h, String k, boolean wear) {
        text(g, wear ? "Щелчок — сразу надеть. Shift — в рюкзак." : "Щелчок — взять, Shift — стопку.   Поиск: " + (filter.isEmpty() ? "печатай название" : filter), x, y, DIM, UI); int cols = w / 22, i = 0; y += 14; h -= 14; String f = filter.toLowerCase(); for (ItemStack s : list(k)) { if (!wear && !f.isEmpty() && !s.getHoverName().getString().toLowerCase().contains(f)) continue; int cx = x + i % cols * 22, cy = y + i / cols * 22 - scroll; i++; if (cy < y - 1 || cy > y + h - 20) continue; cell(g, cx, cy, s, () -> send((wear && !hasShiftDown() ? "wear:" : "give:") + BuiltInRegistries.ITEM.getKey(s.getItem()))); } max = Math.max(0, (i + cols - 1) / cols * 22 - h);
    }
    private void cell(GuiGraphics g, int x, int y, ItemStack s, Runnable r) { boolean o = over(x, y, 20, 20); box(g, x, y, 20, 20, o ? HOVER : 0xFF1A1F21, o ? AMBER : LINE); g.renderItem(s, x + 2, y + 2); if (o) tip = s; hits.add(new Hit(x, y, 20, 20, r)); }
    private static List<Object[]> guns;
    private void guns(GuiGraphics g, int x, int y, int w, int h) {
        if (guns == null) { guns = new ArrayList<>(); var it = BuiltInRegistries.ITEM.get(new ResourceLocation("tacz", "modern_kinetic_gun")); for (var e : TimelessAPI.getAllClientGunIndex()) { ItemStack s = new ItemStack(it); var t = s.getOrCreateTag(); t.putString("GunId", e.getKey().toString()); t.putString("GunFireMode", "SEMI"); guns.add(new Object[]{e.getKey().toString(), e.getValue().getType(), s}); } guns.sort(Comparator.comparing((Object[] q) -> (String) q[1]).thenComparing(q -> (String) q[0])); }
        String[][] K = {{"все", ""}, {"автоматы", "rifle"}, {"ПП", "smg"}, {"пистолеты", "pistol"}, {"снайперские", "sniper"}, {"дробовики", "shotgun"}, {"пулемёты", "mg"}}; int bx = x; for (String[] k : K) { int bw = font.width(t(k[0], UI)) + 10; btn(g, bx, y, bw, 15, k[0], kind.equals(k[0]), () -> { kind = k[0]; scroll = 0; }); bx += bw + 3; } y += 20; h -= 20; int ch = 40, cols = Math.max(1, (w + 4) / 84), cw = (w + 4) / cols - 4, i = 0; String want = ""; for (String[] k : K) if (k[0].equals(kind)) want = k[1];
        for (Object[] q : guns) { if (!want.isEmpty() && !want.equals(q[1]) && !(want.equals("sniper") && q[1].equals("dmr"))) continue; int cx = x + i % cols * (cw + 4), cy = y + i / cols * (ch + 4) - scroll; i++; if (cy < y - ch || cy > y + h) continue; boolean o = over(cx, cy, cw, ch) && my >= y; box(g, cx, cy, cw, ch, o ? HOVER : 0xFF1A1F21, o ? AMBER : LINE); ItemStack s = (ItemStack) q[2]; g.pose().pushPose(); g.pose().translate(cx + cw / 2f - 16, cy + 1, 0); g.pose().scale(2, 2, 1); g.renderItem(s, 0, 0); g.pose().popPose(); String nm = s.getHoverName().getString(); while (font.width(t(nm, UI)) > cw - 6 && nm.length() > 3) nm = nm.substring(0, nm.length() - 1); text(g, nm, cx + 3, cy + ch - 10, TEXT, UI); if (my >= y) hits.add(new Hit(cx, cy, cw, ch, () -> { send("gun:" + q[0]); if (!hasShiftDown()) onClose(); })); } max = Math.max(0, (i + cols - 1) / cols * (ch + 4) - h);
    }
    private void foes(GuiGraphics g, int x, int y, int w) {
        y = head(g, "Ставит перед тобой. Сколько и как далеко:", x, y); int bx = x; for (int n : new int[]{1, 2, 4, 8}) { btn(g, bx, y, 24, 18, "" + n, count == n, () -> count = n); bx += 27; } bx += 10; for (int d : new int[]{5, 15, 25, 50, 90}) { btn(g, bx, y, 34, 18, d + " м", dist == d, () -> dist = d); bx += 37; } btn(g, bx + 8, y, w - (bx + 8 - x), 18, still ? "Манекены" : "Живые", still, () -> still = !still); y += 26;
        y = head(g, "Люди", x, y); rows(g, x, y, w, 3, new String[][]{{"Дикие", "foe:npc_scav"}, {"Рейдеры", "foe:npc_raider"}, {"Снайпер", "foe:npc_sniper"}, {"Босс с охраной", "foe:npc_boss"}, {"Друзья", "foe:npc_friend"}, {"В дом: 4 рейдера", "cmd:execute in stalpoly:range positioned 33 0 -31 run stalnpc test breach akm 4", "Испытание штурма: отряд НПС заходит в дом"}}, false); y += 24 * 2 + 6;
        y = head(g, "Мутанты", x, y); rows(g, x, y, w, 4, new String[][]{{"Крысы", "foe:rat"}, {"Слепой пёс", "foe:blind_dog"}, {"Плоть", "foe:flesh"}, {"Кабан", "foe:boar"}, {"Олень", "foe:deer"}, {"Пси-волк", "foe:wolf"}, {"Снорк", "foe:snork"}, {"Кровосос", "foe:bloodsucker"}, {"Контролёр", "foe:controller"}, {"Химера", "foe:chimera"}, {"Псевдогигант", "foe:pseudogiant"}}, false);
    }
    private void world(GuiGraphics g, int x, int y, int w) {
        y = head(g, "Время и погода", x, y); rows(g, x, y, w, 3, new String[][]{{"День", "day"}, {"Сумерки", "dusk"}, {"Ночь", "night"}, {"Ясно", "sun"}, {"Дождь", "rain"}}, false); y += 24 * 2 + 6; y = head(g, "События", x, y);
        rows(g, x, y, w, 2, new String[][]{{"Выброс", "cmd:vybros start"}, {"Выброс прекратить", "cmd:vybros stop"}, {"Ящик с воздуха сюда", "cmd:airdrop here"}, {"Вертолёт (в рейде)", "cmd:raid heli"}, {"Карта рейдов", "cmd:raid"}, {"Перейти в карьер", "cmd:quarry", "Новая локация: X 6500, Z 500 основного мира"}, {"Бартер", "cmd:barter"}, {"Раненый (нокаут)", "cmd:damage @s 100", "Урон 100 — проверить нокаут и подъём. Бессмертие должно быть выключено"}, {"Кровотечение", "cmd:damage @s 6"}}, true); y += 24 * 5 + 6;
        y = head(g, "Локации (перейти в основном мире)", x, y); rows(g, x, y, w, 3, new String[][]{{"НИИ «Горизонт»", "cmd:maps go nii"}, {"В/ч 12-07", "cmd:maps go vch"}, {"Красный молот", "cmd:maps go zav"}, {"Луговое", "cmd:maps go lug"}, {"Лагерь «Чайка»", "cmd:maps go lager"}, {"Карьер", "cmd:quarry"}}, false);
    }
    private static List<String> mods;
    private void show(GuiGraphics g, int x, int y, int w) {
        if (mods == null) { Map<String, Integer> n = new TreeMap<>(); for (var id : BuiltInRegistries.BLOCK.keySet()) if (!id.getNamespace().equals("minecraft")) n.merge(id.getNamespace(), 1, Integer::sum); mods = new ArrayList<>(n.keySet()); } y = head(g, "Все блоки мода рядами рядом с человеком: видно размер, картинку и хитбокс.", x, y); String[][] b = new String[mods.size()][]; for (int i = 0; i < b.length; i++) b[i] = new String[]{mods.get(i), "show:" + mods.get(i)}; rows(g, x, y - scroll, w, 3, b, true); max = Math.max(0, (b.length + 2) / 3 * 24 - 250);
    }

    @Override public boolean mouseClicked(double x, double y, int b) { for (int i = hits.size() - 1; i >= 0; i--) { Hit k = hits.get(i); if (b == 0 && x >= k.x && y >= k.y && x < k.x + k.w && y < k.y + k.h) { Minecraft.getInstance().getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK.value(), 1.3f, .35f)); k.run.run(); return true; } } return super.mouseClicked(x, y, b); }
    @Override public boolean mouseScrolled(double x, double y, double d) { scroll = Math.max(0, Math.min(max, scroll - (int) (d * 26))); return true; }
    @Override public boolean charTyped(char c, int m) { if (tab == 4 && filter.length() < 24) { filter += c; scroll = 0; return true; } return false; }
    @Override public boolean keyPressed(int k, int s, int m) { if (tab == 4 && k == 259 && !filter.isEmpty()) { filter = filter.substring(0, filter.length() - 1); scroll = 0; return true; } if (PolyClient.MENU.matches(k, s)) { onClose(); return true; } return super.keyPressed(k, s, m); }
}
