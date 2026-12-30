package ru.tvink.staledit.client;

import java.util.*;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.*;
import ru.tvink.staledit.Net;

/** Меню редактора: инструменты, действия с выделением, переходы, время, выход */
final class Menu extends Gui {
    static final String[] PAINT = {"minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:podzol", "minecraft:mud", "minecraft:gravel", "minecraft:sand", "minecraft:stone", "staldecor:asphalt", "staldecor:asphalt_city", "staldecor:asphalt_broken", "staldecor:asphalt_holes", "staldecor:asphalt_leaves", "staldecor:dirt_road", "staldecor:crushed", "staldecor:asphalt_plates"};
    int off; Menu() { super("Редактор карты"); Net.send("menu", new CompoundTag()); }
    @Override public void render(GuiGraphics g, int a, int b, float f) {
        begin(g, a, b); int W = Math.min(width - 16, 470), H = Math.min(height - 40, 262), x = (width - W) / 2, y = Math.max(6, (height - H) / 2 - 14); box(g, x, y, W, H, BG, LINE); text(g, "Редактор карты", x + 12, y + 10, 0xFFFFFFFF, BIG); String v = net.minecraftforge.fml.ModList.get().getModContainerById("staledit").map(m -> m.getModInfo().getVersion().toString()).orElse(""); text(g, v, x + W - 12 - w(v, UI), y + 12, 0xFF5B605C, UI);
        int cw = (W - 24 - 16) / 3, c1 = x + 12, c2 = c1 + cw + 8, c3 = c2 + cw + 8, t = y + 32, bh = 17, st = 20;
        // инструменты
        text(g, "Инструменты", c1, t, DIM, UI); int q = t + 13; for (int i = 0; i < Hud.NAMES.length; i++) { int n = i; btn(g, c1, q, cw, bh, (i + 1) + "   " + Hud.NAMES[i], minecraft.player.getInventory().selected == i, GREEN, () -> { Ed.slot(n); onClose(); }); q += st; }
        q += 3; text(g, "Отмена", c1, q, DIM, UI); q += 13; btn(g, c1, q, cw / 2 - 2, bh, "Назад · " + Ed.undo, false, AMBER, Ed.undo > 0 ? () -> undo(false) : null); btn(g, c1 + cw / 2 + 2, q, cw - cw / 2 - 2, bh, "Вперёд · " + Ed.redo, false, AMBER, Ed.redo > 0 ? () -> undo(true) : null);
        // действия
        boolean land = Ed.tool() == Ed.Tool.LAND, s = Ed.a != null; q = t; if (land) { text(g, "Чем красить", c2, q, DIM, UI); q += 13; int k = 0; for (String id : PAINT) { Block o = BuiltInRegistries.BLOCK.get(new ResourceLocation(id)); if (o == Blocks.AIR) continue; int X = c2 + k % 6 * 24, Y = q + k / 6 * 24; boolean on = Ed.mat.is(o) && Ed.land == 3; box(g, X, Y, 22, 22, on ? 0x507DBE6A : over(X, Y, 22, 22) ? HOVER : 0xFF1A1F21, on ? GREEN : LINE); g.renderItem(new ItemStack(o), X + 3, Y + 3); if (over(X, Y, 22, 22)) tip = o.getName(); hits.add(new Hit(X, Y, 22, 22, () -> { Ed.mat = o.defaultBlockState(); Ed.land = 3; onClose(); })); k++; } q += (k + 5) / 6 * 24 + 4; text(g, "Кисть", c2, q, DIM, UI); q += 13; for (int i = 0; i < 4; i++) { int n = i; btn(g, c2, q, cw, bh, Ed.LAND[i], Ed.land == i, GREEN, () -> { Ed.land = n; onClose(); }); q += st; } }
        else {
            text(g, s ? "Выбранное здание" : "Сначала выбери дом (ЛКМ)", c2, q, DIM, UI); q += 13; int h = cw / 2 - 2; btn(g, c2, q, h, bh, "Перенести", false, GREEN, s ? () -> { Ed.slot(0); onClose(); Ed.grab(false); } : null); btn(g, c2 + h + 4, q, cw - h - 4, bh, "Копия", false, GREEN, s ? () -> { Ed.slot(0); onClose(); Ed.grab(true); } : null); q += st;
            btn(g, c2, q, h, bh, "Убрать", false, RED, s ? () -> { onClose(); Ed.del(); } : null); btn(g, c2 + h + 4, q, cw - h - 4, bh, "В каталог", false, AMBER, s && Mods.CAT ? () -> Mods.save(Ed.a, Ed.b) : null); q += st + 3;
            check(g, c2, q, cw, "Подсыпать землю под дом", Ed.fill, () -> Ed.fill = !Ed.fill); q += 15; check(g, c2, q, cw, "Брать вместе с землёй", Ed.ground, () -> Ed.ground = !Ed.ground); q += 20;
            text(g, "Окна", c2, q, DIM, UI); q += 13; btn(g, c2, q, cw, bh, "Каталог построек", false, AMBER, Mods.CAT ? Mods::catalog : null); q += st; btn(g, c2, q, cw, bh, "Комнаты, ключи, добыча", false, AMBER, Mods.LOOT ? () -> { onClose(); Net.send("rooms", new CompoundTag()); } : null); q += st; btn(g, c2, q, cw, bh, "Рейды и карта", false, AMBER, Mods.RAID ? Mods::raidScreen : null);
        }
        // переход
        text(g, "Перелететь", c3, t, DIM, UI); q = t + 13; ListTag l = Ed.menu.getList("l", 10); int n = 6; off = Math.max(0, Math.min(off, l.size() - n)); for (int i = off; i < Math.min(l.size(), off + n); i++) { CompoundTag c = l.getCompound(i); btn(g, c3, q, cw, bh, c.getString("n"), false, BLUE, () -> { Net.send("go", c); onClose(); }); q += st; } if (l.size() > n) text(g, "колесо — ещё " + (l.size() - n), c3, t + 13 + n * st - 1, 0xFF5B605C, UI);
        q = t + 13 + n * st + 3; text(g, "Скорость полёта", c3, q, DIM, UI); q += 13; float[] sp = {.04f, .08f, .16f, .3f}; for (int i = 0; i < 4; i++) { float z = sp[i]; int w = (cw - 9) / 4; btn(g, c3 + i * (w + 3), q, w, bh, String.valueOf(i + 1), Ed.speed == z, GREEN, () -> { Ed.speed = z; Ed.fly(); }); }
        // время, погода, выход
        int B = y + H - 46; g.fill(x + 12, B - 7, x + W - 12, B - 6, LINE); String[] tn = {"Утро", "День", "Вечер", "Ночь"}; int[] tv = {500, 6000, 12300, 18000}; int w = 44; for (int i = 0; i < 4; i++) { int z = tv[i]; btn(g, c1 + i * (w + 3), B, w, bh, tn[i], false, BLUE, () -> { CompoundTag c = new CompoundTag(); c.putInt("t", z); Net.send("time", c); }); } btn(g, c1 + 4 * (w + 3) + 6, B, w, bh, "Ясно", false, BLUE, () -> sky(false)); btn(g, c1 + 5 * (w + 3) + 6, B, w, bh, "Дождь", false, BLUE, () -> sky(true));
        btn(g, c1, B + 21, cw + 24, bh, "Выйти здесь", false, RED, () -> exit(false)); btn(g, c1 + cw + 28, B + 21, cw + 24, bh, "Выйти туда, где был", false, RED, () -> exit(true)); wrap(g, "В рейде правки появятся после перезахода в мир", c1 + 2 * cw + 58, B + 20, x + W - 12 - (c1 + 2 * cw + 58), 0xFF7A7F79);
        if (tip != null) g.renderTooltip(font, tip, a, b);
    }
    private void check(GuiGraphics g, int x, int y, int w, String s, boolean on, Runnable r) { box(g, x, y, 10, 10, on ? 0x807DBE6A : 0xFF1A1F21, on ? GREEN : over(x, y, w, 12) ? GREEN : LINE); if (on) { g.fill(x + 3, y + 3, x + 7, y + 7, 0xFFFFFFFF); } text(g, s, x + 15, y + 1, TEXT, UI); hits.add(new Hit(x, y, w, 12, r)); }
    private static void undo(boolean re) { CompoundTag t = new CompoundTag(); t.putBoolean("re", re); Net.send("undo", t); } private static void sky(boolean r) { CompoundTag t = new CompoundTag(); t.putBoolean("rain", r); Net.send("sky", t); } private void exit(boolean back) { CompoundTag t = new CompoundTag(); t.putBoolean("back", back); Net.send("exit", t); onClose(); }
    @Override public boolean mouseScrolled(double x, double y, double d) { off -= (int) Math.signum(d); return true; }
    @Override public boolean keyPressed(int k, int s, int m) { if (ClientInit.KEY.matches(k, s)) { onClose(); return true; } if (k >= 49 && k <= 57) { Ed.slot(k - 49); onClose(); return true; } return super.keyPressed(k, s, m); }
}
