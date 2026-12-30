package ru.tvink.staledit.client;

import java.util.*;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.world.item.*;
import net.minecraftforge.client.gui.overlay.ForgeGui;
import ru.tvink.staledit.*;

/** Панель инструментов внизу и подсказки слева */
final class Hud {
    static final String[] NAMES = {"Здания", "Земля", "Декор", "Ключи", "Добыча", "Рейд"};
    static void render(ForgeGui gui, GuiGraphics g, float pt, int W, int H) {
        if (!Ed.on || Ed.mc().options.hideGui || Ed.mc().player == null) return; bar(g, W, H); if (Ed.mc().screen != null) return; Ed.Tool t = Ed.tool(); List<String> l = new ArrayList<>(); String head = head(t, l); if (head == null) return;
        int w = Gui.w(head, Gui.BOLD) + 18; for (String s : l) { int i = s.indexOf('|'); w = Math.max(w, i < 0 ? Gui.w(s, Gui.UI) + 18 : Gui.w(s.substring(0, i), Gui.UI) + Gui.w(s.substring(i + 1), Gui.UI) + 30); } int h = 20 + l.size() * 13 + 3, x = 6, y = t == Ed.Tool.RAID ? 6 : Math.max(6, H / 2 - h / 2);
        Gui.box(g, x, y, w, h, 0xD0101415, 0); g.fill(x, y, x + 2, y + h, Gui.GREEN); Gui.text(g, head, x + 9, y + 6, 0xFFFFFFFF, Gui.BOLD); y += 20;
        for (String s : l) { int i = s.indexOf('|'); if (i < 0) { Gui.text(g, s, x + 9, y + 1, Gui.AMBER, Gui.UI); y += 13; continue; } String k = s.substring(0, i); int kw = Gui.w(k, Gui.UI) + 6; Gui.box(g, x + 8, y - 1, kw, 11, 0xFF232A2C, 0xFF3A4245); Gui.text(g, k, x + 11, y + 1, 0xFFFFFFFF, Gui.UI); Gui.text(g, s.substring(i + 1), x + 8 + kw + 5, y + 1, Gui.TEXT, Gui.UI); y += 13; }
    }
    static String head(Ed.Tool t, List<String> l) {
        switch (t) {
            case HOUSE -> {
                if (Ed.ghost != null) { l.add("ПКМ|поставить"); l.add("ЛКМ|отпустить"); l.add("Колесо|повернуть · " + Ed.rot * 90 + "°"); l.add("Ctrl+колесо|высота · " + (Ed.dy > 0 ? "+" : "") + Ed.dy); l.add("Стрелки|сдвинуть на блок"); l.add("B|" + (Ed.frozen ? "отпустить призрак" : "закрепить на месте")); if (!Ed.ghost.ready()) l.add("Готовлю вид…"); return (Ed.moving ? "Перенос" : Ed.ghost.c.name.isEmpty() ? "Копия" : Ed.ghost.c.name) + "  " + Ed.ghost.c.rx(Ed.rot) + "×" + Ed.ghost.c.rz(Ed.rot) + "×" + Ed.ghost.c.sy; }
                l.add("ЛКМ|выбрать дом целиком"); if (Ed.a != null) { l.add("Ctrl+ЛКМ|добавить к выбранному"); l.add("ПКМ|взять и перенести"); l.add("C|копия"); l.add("Del|убрать"); l.add("Ctrl+колесо|подвинуть край"); l.add("X|снять выделение"); return "Выбрано  " + (Ed.b.getX() - Ed.a.getX() + 1) + "×" + (Ed.b.getZ() - Ed.a.getZ() + 1) + "×" + (Ed.b.getY() - Ed.a.getY() + 1) + " · " + Ed.count + " бл."; } l.add("Alt+ЛКМ / ПКМ|два угла вручную"); return "Здания";
            }
            case LAND -> { l.add(Ed.LAND[Ed.land] + (Ed.land == 3 ? ": " + Ed.mat.getBlock().getName().getString() : "")); if (Ed.land == 0) { l.add("ПКМ|поднимать"); l.add("ЛКМ|опускать"); } else l.add("ПКМ|вести кистью"); l.add("Ctrl+колесо|размер · " + (Ed.radius * 2 + 1)); l.add("Alt+колесо|что делает кисть"); l.add("СКМ|взять блок для покраски"); return "Земля"; }
            case LOCKS -> { ItemStack s = Ed.mc().player.getMainHandItem(); String k = s.hasTag() ? s.getTag().getString("name") : ""; l.add(k.isEmpty() ? "Новый ключ на каждую дверь" : "Ключ: " + k); l.add("ПКМ|закрыть этим ключом"); l.add("Alt+колесо|другой ключ"); l.add("СКМ|взять ключ с двери"); l.add("ЛКМ|снять замок"); l.add("Alt+ПКМ|настройки замка"); return "Двери и ключи"; }
            case LOOT -> { ItemStack s = Ed.mc().player.getMainHandItem(); if (s.hasTag() && s.getTag().contains("name")) l.add("Лежит: " + s.getTag().getString("name")); l.add("ПКМ|точка добычи или ящик"); l.add("Alt+колесо|что лежит"); l.add("Ctrl+колесо|вероятность"); l.add("ЛКМ|убрать точку"); return "Добыча"; }
            case DECOR -> { boolean m = !Mods.fine(Ed.mc().player.getMainHandItem()); if (m) { l.add("ПКМ|взять вещь, ещё раз — поставить"); l.add("ЛКМ|убрать вещь"); } else l.add("ПКМ|поставить"); l.add("Shift+колесо|повернуть"); l.add("Ctrl+колесо|высота"); l.add("Стрелки|сдвинуть чуть-чуть"); if (m) l.add("E|взять новый декор"); return "Декор"; }
            case RAID -> { l.add("Alt+колесо|другая метка"); return null; }
            case BLOCK -> { l.add(Ed.BUILD[Ed.build]); l.add(Ed.build == 2 ? "Alt+ПКМ|заменить на этот" : Ed.corner == null ? "Alt+ПКМ|первый угол" : Ed.cut ? "ЛКМ|второй угол — вырезать" : "ПКМ|второй угол — поставить"); if (Ed.corner == null) l.add("Alt+ЛКМ|вырезать коробку"); else l.add("X|отменить"); l.add("Alt+колесо|режим"); return "Стройка"; }
            default -> { l.add("E|взять блоки и декор"); l.add("1–6|инструменты"); return "Пустая рука"; }
        }
    }
    static void bar(GuiGraphics g, int W, int H) {
        var p = Ed.mc().player; int s = 22, n = 9, w = n * (s + 2) - 2 + 8, x = W / 2 - w / 2, y = H - s - 5, c = p.getInventory().selected; Gui.box(g, x - 4, y - 3, w + 8, s + 6, 0xD0101415, 0);
        for (int i = 0; i < n; i++) { int X = x + i * (s + 2) + (i > 5 ? 8 : 0); boolean on = i == c; Gui.box(g, X, y, s, s, on ? 0x507DBE6A : 0xFF1A1F21, on ? Gui.GREEN : Gui.LINE); ItemStack q = p.getInventory().items.get(i); if (!q.isEmpty()) { g.renderItem(q, X + 3, y + 3); g.renderItemDecorations(Ed.mc().font, q, X + 3, y + 3); } g.pose().pushPose(); g.pose().translate(0, 0, 210); Gui.text(g, String.valueOf(i + 1), X + 2, y + 1, on ? 0xFFFFFFFF : Gui.DIM, Gui.UI); g.pose().popPose(); }
        ItemStack q = p.getInventory().items.get(c); String t = c < NAMES.length && Ed.tool() != Ed.Tool.BLOCK && Ed.tool() != Ed.Tool.NONE ? NAMES[c] : q.isEmpty() ? "Пусто — возьми блок в инвентаре (E)" : q.getHoverName().getString(); Gui.mid(g, t, W / 2, y - 15, 0xFFFFFFFF, Gui.BOLD);
        String r = "F6 — меню" + (Ed.undo > 0 ? "   Ctrl+Z — отменить (" + Ed.undo + ")" : ""); r = r.replace("F6", ClientInit.KEY.getTranslatedKeyMessage().getString()); Gui.text(g, r, W - Gui.w(r, Gui.UI) - 8, H - 13, 0xFFC9C6BB, Gui.UI);
    }
}
