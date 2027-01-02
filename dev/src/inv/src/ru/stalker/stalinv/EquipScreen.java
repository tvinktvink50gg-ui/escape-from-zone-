package ru.stalker.stalinv;

import java.util.*;
import com.mojang.blaze3d.platform.Window;
import net.minecraft.Util;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.*;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.network.chat.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.effect.*;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.inventory.ClickType;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.*;

/** Окно снаряжения на весь экран: слева персонаж и оружие, в середине состояние (или чужой ящик слева), справа — карманы, сумка, разгрузка и рюкзак отдельными участками. Рамки и значки — Ui. */
public class EquipScreen extends AbstractContainerScreen<EquipMenu> {
   static final int TXT = Ui.TXT, DIM = Ui.DIM, ACCENT = Ui.ACCENT, GOOD = Ui.GOOD, BAD = Ui.BAD;
   static final Style UI = Ui.BODY, SMALL = Ui.SMALL, BOLD = Ui.BOLD, TITLE = Ui.TITLE;
   private static final int C = EquipMenu.CELL, BOX_ROWS = 12, TOP = EquipMenu.TOP, RX = EquipMenu.RX, MX = 210, MW = 198, STAT_W = 180;
   static final String[] WEAPON_NAMES = {"Основное", "Второе", "Пистолет", "Запасное"};
   private int tab, effScroll, effContent; private boolean scaled; private long born = Util.getMillis(); private boolean blurred;

   public EquipScreen(EquipMenu m, Inventory i, Component c) { super(m, i, c); imageWidth = EquipMenu.W; imageHeight = EquipMenu.H; }

   /** свой масштаб: окно занимает весь экран целым числом точек на единицу */
   @Override protected void init() {
      Window w = minecraft.getWindow(); int s = Math.max(1, Math.min(w.getWidth() / (imageWidth + 4), w.getHeight() / (imageHeight + 4)));
      if (s != (int) Math.round(w.getGuiScale())) { w.setGuiScale(s); width = w.getGuiScaledWidth(); height = w.getGuiScaledHeight(); scaled = true; }
      super.init(); slotColor = 0; font = Ui.nice(false); Ui.fresh(); if (!blurred && minecraft.gameRenderer.currentEffect() == null) try { minecraft.gameRenderer.loadEffect(new ResourceLocation("shaders/post/blur.json")); blurred = true; } catch (RuntimeException e) { blurred = false; }
   }
   @Override public void removed() {
      super.removed(); if (blurred) { minecraft.gameRenderer.shutdownEffect(); blurred = false; }
      if (scaled) { Window w = minecraft.getWindow(); w.setGuiScale(w.calculateScale(minecraft.options.guiScale().get(), minecraft.isEnforceUnicode())); scaled = false; }
   }
   private int text(GuiGraphics g, String s, Style f, int x, int y, int c) { return Ui.text(g, s, f, x, y, c); }
   private int width(String s, Style f) { return Ui.width(s, f); }
   static MutableComponent t(String s, Style f) { return Ui.t(s, f); }

   // ------------------------------------------------------------------ кадр
   @Override public void render(GuiGraphics g, int mx, int my, float pt) {
      float k = Math.min(1, (Util.getMillis() - born) / 190f); k = 1 - (1 - k) * (1 - k) * (1 - k); Ui.image(g, "back", 0, 0, width, height, 320, 180, (int) (255 * k) << 24 | 0xFFFFFF);
      ItemStack c = menu.getCarried(); ask(mx, my); menu.setCarried(ItemStack.EMPTY); g.pose().pushPose(); g.pose().translate(0, (1 - k) * 10, 0); super.render(g, mx, my, pt); g.pose().popPose(); menu.setCarried(c); if (c.isEmpty() && !pressed) rot = false;
      if (!c.isEmpty()) { int[] v = Sizes.of(c, rot); int w = v[0] * C, h = v[1] * C; g.pose().pushPose(); g.pose().translate(0, 0, 300); g.fill(mx - w / 2 + 3, my - h / 2 + 4, mx + w / 2 + 3, my + h / 2 + 4, 0x60000000); Art.tile(g, c, mx - w / 2, my - h / 2, w, h, rot, true); g.pose().popPose(); }
      int gr = gridAt(mx, my), s = gr < 0 ? -1 : menu.grid(gr).at(cellAt(gr, mx, my)), wp = weaponAt(mx, my); ItemStack t = s >= 0 ? menu.grid(gr).hid[s] ? ItemStack.EMPTY : menu.grid(gr).get(s) : wp >= 0 ? minecraft.player.getInventory().getItem(wp) : ItemStack.EMPTY;
      drawEdit(g, mx, my); if (sizing && !ed.isEmpty() && Ui.in(mx, my, ex, ey, 128, eh()) || sizing || !c.isEmpty()) return;
      if (t.isEmpty() && hoveredSlot != null && hoveredSlot.hasItem()) t = hoveredSlot.getItem(); if (t.isEmpty()) return;
      List<Component> l = new ArrayList<>(getTooltipFromContainerItem(t)); Component no = t == asked ? verdict() : null; if (no != null) l.add(1, no); g.renderTooltip(font, l, t.getTooltipImage(), t, mx, my);
   }
   @Override protected void renderLabels(GuiGraphics g, int mx, int my) { }

   private double bonus() { return Carry.bonus(minecraft.player) + Carry.bonus(menu.extra.getItem(Extra.RIG)) + Carry.bonus(menu.extra.getItem(Extra.PACK)); }
   private double cap() { return Carry.max(bonus()); }
   private double weight() { double w = Weights.total(minecraft.player.getInventory()) + Weights.of(menu.getCarried()) * menu.getCarried().getCount(); for (var c : List.of(menu.extra, menu.belt)) for (int i = 0; i < c.getContainerSize(); i++) w += Weights.of(c.getItem(i)) * c.getItem(i).getCount(); return w; }
   private long balance() { long m = Money.of(menu.getCarried()); var v = minecraft.player.getInventory(); for (int i = 0; i < v.getContainerSize(); i++) m += Money.of(v.getItem(i)); for (int i = 0; i < menu.extra.getContainerSize(); i++) m += Money.of(menu.extra.getItem(i)); return m; }

   // ------------------------------------------------------------------ участки сетки
   /** участок на экране: место, размер в клетках, с какой клетки сетки начинается */
   private record Area(int x, int y, int w, int h, int vx, int vy, int kind) { boolean in(double a, double b) { return a >= x && b >= y && a < x + w * C && b < y + h * C; } }
   private int scroll, pickX, pickY; private boolean rot, pressed, dragBar; private ItemStack held = ItemStack.EMPTY;
   private boolean box() { return menu.box != null; }
   private List<Area> areas(int g) {
      if (g == 1) return List.of(new Area(leftPos + menu.pouchPos()[0], topPos + menu.pouchPos()[1], 2, 2, 0, 0, -1)); if (g == 2) return List.of(new Area(leftPos + EquipMenu.BOX_X, topPos + EquipMenu.BOX_Y, menu.box.grid.cols, Math.min(BOX_ROWS, menu.box.grid.rows), 0, scroll, -1));
      List<Area> l = new ArrayList<>(); for (Packs.Part p : menu.parts()) { int[] q = menu.partPos(p); l.add(new Area(leftPos + q[0], topPos + q[1], p.w(), p.h(), p.x(), p.y(), p.kind())); } return l;
   }
   private Area areaAt(int g, double x, double y) { for (Area a : areas(g)) if (a.in(x, y)) return a; return null; }
   private int gridAt(double x, double y) { for (int g = 0; g < (box() ? 3 : 2); g++) if (areaAt(g, x, y) != null) return g; return -1; }
   private int cellAt(int g, double x, double y) { Area a = areaAt(g, x, y); return a == null ? -1 : a.vx + (int) ((x - a.x) / C) + (a.vy + (int) ((y - a.y) / C)) * menu.grid(g).cols; }
   /** куда ляжет левый верхний угол предмета, если держать его за середину; -1 — в этот карман не лезет */
   private int anchor(int g, double x, double y, ItemStack t) {
      Area a = areaAt(g, x, y); if (a == null) return -1; int[] v = Sizes.of(t, rot); if (v[0] > a.w || v[1] > a.h) return -1; int cx = (int) Math.round((x - a.x) / C - v[0] / 2.0), cy = (int) Math.round((y - a.y) / C - v[1] / 2.0);
      return a.vx + Math.max(0, Math.min(a.w - v[0], cx)) + (a.vy + Math.max(0, Math.min(a.h - v[1], cy))) * menu.grid(g).cols;
   }
   private int weaponAt(double x, double y) { for (int i = 0; i < 4; i++) { int[] w = menu.weapon(i); if (Ui.in(x, y, leftPos + w[0], topPos + w[1], w[2], w[3])) return i; } return -1; }
   private ItemStack hand() { return menu.getCarried(); }
   private void act(int op, int g, int a, int b, int f) { StalInv.NET.sendToServer(new Net2.Act(menu.containerId, op, g, a, b, f)); }
   private void click() { minecraft.getSoundManager().play(net.minecraft.client.resources.sounds.SimpleSoundInstance.forUI(net.minecraft.sounds.SoundEvents.ARMOR_EQUIP_LEATHER, 1.25F, .35F)); }

   private void drawGrid(GuiGraphics g, int gi, int mx, int my) {
      Grid q = menu.grid(gi); ItemStack c = hand(); int hov = gridAt(mx, my) == gi ? q.at(cellAt(gi, mx, my)) : -1;
      for (Area a : areas(gi)) {
         int W = a.w * C, H = a.h * C; g.fill(a.x - 1, a.y - 1, a.x + W + 1, a.y + H + 1, gi == 1 ? 0xFF7A5F2E : 0xFF3A4346); for (int i = 0; i < a.w; i++) for (int j = 0; j < a.h; j++) g.blit(Ui.tex("cell"), a.x + i * C, a.y + j * C, C, C, 0, 0, 96, 96, 96, 96);
         g.enableScissor(a.x - 1, a.y - 1, a.x + W + 1, a.y + H + 1);
         for (int s = 0; s < q.size(); s++) { ItemStack t = q.get(s); if (t.isEmpty() || q.cell[s] < 0) continue; int cx = q.cell[s] % q.cols - a.vx, cy = q.cell[s] / q.cols - a.vy; int[] v = Sizes.of(t, q.rot[s]); if (cx < 0 || cx >= a.w || cy + v[1] <= 0 || cy >= a.h) continue; int x = a.x + cx * C, y = a.y + cy * C; if (q.hid[s]) Art.unknown(g, x, y, v[0] * C, v[1] * C, gi == 2 && menu.box.looking == s); else Art.tile(g, t, x, y, v[0] * C, v[1] * C, q.rot[s], s == hov && c.isEmpty()); }
         if (!c.isEmpty() && a.in(mx, my)) {
            int an = anchor(gi, mx, my, c); g.pose().pushPose(); g.pose().translate(0, 0, 250);
            if (an < 0) { g.fill(a.x, a.y, a.x + W, a.y + H, 0x38D95C4C); Ui.hover(g, a.x, a.y, W, H, 0xFFD95C4C); } else { int[] v = Sizes.of(c, rot); var u = q.under(an, v[0], v[1]); int hs = q.at(cellAt(gi, mx, my)); boolean merge = hs >= 0 && c.isStackable() && ItemStack.isSameItemSameTags(q.get(hs), c); if (merge) { v = Sizes.of(q.get(hs), q.rot[hs]); an = q.cell[hs]; } boolean full = (gi < 2) && Packs.filled(c); int x = a.x + (an % q.cols - a.vx) * C, y = a.y + (an / q.cols - a.vy) * C, col = full ? 0xD95C4C : merge || u != null && u.isEmpty() ? 0x7FC766 : u != null && u.size() == 1 ? 0xD6A654 : 0xD95C4C; g.fill(x, y, x + v[0] * C, y + v[1] * C, col | 0x40000000); Ui.hover(g, x, y, v[0] * C, v[1] * C, col | 0xFF000000); }
            g.pose().popPose();
         }
         g.disableScissor();
         if (gi == 2 && q.rows > a.h) { int bx = a.x + W + 4, k = Math.max(16, H * a.h / q.rows), y = a.y + (H - k) * scroll / (q.rows - a.h); g.fill(bx, a.y, bx + 3, a.y + H, 0x30FFFFFF); g.fill(bx, y, bx + 3, y + k, ACCENT); }
      }
   }
   private void drawWeapon(GuiGraphics g, int i, int mx, int my, int sel) {
      int[] w = menu.weapon(i); int x = leftPos + w[0], y = topPos + w[1]; ItemStack t = minecraft.player.getInventory().getItem(i); boolean on = sel == i, hov = weaponAt(mx, my) == i; Ui.slot(g, x, y, w[2], w[3]); if (on || hov) Ui.glow(g, x, y, w[2], w[3], on ? ACCENT : 0x90C9D2D4);
      if (t.isEmpty()) { Ui.icon(g, "gun", x + w[2] / 2 - 8, y + w[3] / 2 - 11, 16, 0x38FFFFFF); Ui.center(g, WEAPON_NAMES[i], SMALL, x + w[2] / 2, y + w[3] - 10, Ui.FAINT); }
      else {
         int cw = w[2] - 8, ch = w[3] - 9; g.enableScissor(x + 1, y + 1, x + w[2] - 1, y + w[3] - 1); if (Sizes.isGun(t) && Sizes.of(t)[0] > 3) Art.item(g, t, x + 4, y + 2 - ch, cw, ch * 3, false); else Art.item(g, t, x + 4, y + 2, cw, ch, false); g.disableScissor();
         g.pose().pushPose(); g.pose().translate(0, 0, 200); String r = t.getCount() > 1 ? "×" + t.getCount() : t.hasTag() && t.getTag().contains("GunCurrentAmmoCount") ? String.valueOf(t.getTag().getInt("GunCurrentAmmoCount") + (t.getTag().getBoolean("HasBulletInBarrel") ? 1 : 0)) : ""; int rw = width(r, BOLD); if (!r.isEmpty()) text(g, r, BOLD, x + w[2] - 4 - rw, y + w[3] - 10, r.equals("0") ? BAD : TXT); text(g, Ui.fit(Art.name(t), SMALL, w[2] - 12 - rw), SMALL, x + 4, y + w[3] - 9, 0xFFB4BAB5); g.pose().popPose();
      }
      key(g, String.valueOf(i + 1), x + 2, y + 2, on);
   }
   private void key(GuiGraphics g, String s, int x, int y, boolean on) { g.pose().pushPose(); g.pose().translate(0, 0, 210); int w = width(s, SMALL) + 4; g.fill(x, y, x + w, y + 9, on ? ACCENT : 0xB0060809); text(g, s, SMALL, x + 2, y + 1, on ? 0xFF1A1508 : DIM); g.pose().popPose(); }

   // ------------------------------------------------------------------ куда можно надеть
   private static final int YES = 0xFF7FC766, NO = 0xFFE0584A; private static final String[] NAMES = {"Костюм", "Броник", "Граната", "Граната", "Шлем", "Маска", "Разгрузка", "Рюкзак"};
   /** вещь, о которой сейчас речь: в руке или под мышкой */
   private ItemStack asked = ItemStack.EMPTY; private String askKey = ""; private Wear.Block no;
   private void ask(int mx, int my) {
      ItemStack c = hand(); if (c.isEmpty()) { int g = gridAt(mx, my), s = g < 0 ? -1 : menu.grid(g).at(cellAt(g, mx, my)); c = s < 0 || menu.grid(g).hid[s] ? ItemStack.EMPTY : menu.grid(g).get(s); }
      asked = c; askKey = Wear.key(c); no = askKey.isEmpty() ? null : Wear.why(minecraft.player, menu.extra, askKey, c);
   }
   /** ячейка одежды: силуэт того, что сюда надевают; зелёная — вещь подходит, красная — не надеть, красная рамка у того, что мешает */
   private void wear(GuiGraphics g, int i, int mx, int my) {
      Slot q = menu.slots.get(i); String k = Wear.SLOT[i]; boolean mine = !askKey.isEmpty() && askKey.equals(k), by = no != null && no.by().equals(k), shut = !q.hasItem() && !k.equals("suit") && Wear.why(minecraft.player, menu.extra, k, ItemStack.EMPTY) != null; int col = mine ? no == null ? YES : NO : by ? NO : 0, x = leftPos + q.x - 4, y = topPos + q.y - 4; float beat = .7f + .3f * (float) Math.sin(Util.getMillis() / 180.0);
      Ui.slot(g, x, y, 24, 24); if (q.hasItem()) Ui.tile(g, x + 1, y + 1, 22, 22, Art.tint(q.getItem())); if (col != 0) Ui.glow(g, x, y, 24, 24, (int) (255 * beat) << 24 | col & 0xFFFFFF); else if (Ui.in(mx, my, x, y, 24, 24)) Ui.glow(g, x, y, 24, 24, 0xA0C9D2D4);
      if (!q.hasItem()) { int c = col != 0 ? col : shut ? 0x406B7A5A : 0x807D868A; com.mojang.blaze3d.systems.RenderSystem.enableBlend(); if (k.equals("pack")) Ui.icon(g, "bag", x + 4, y + 4, 16, c); else { Ui.color(g, c); g.blit(new ResourceLocation("stalinv", "textures/slot/" + k + ".png"), x + 2, y + 2, 20, 20, 0, 0, 64, 64, 64, 64); g.setColor(1, 1, 1, 1); } if (shut && !mine) { g.pose().pushPose(); g.pose().translate(0, 0, 100); Ui.center(g, "есть", SMALL, x + 12, y + 8, GOOD); g.pose().popPose(); } }
      if (!box()) { boolean l = q.x < 100; String n = NAMES[i]; if (l) text(g, n, SMALL, x + 1, y + 25, col != 0 ? col : DIM); else Ui.right(g, n, SMALL, x + 23, y + 25, col != 0 ? col : DIM); }
   }
   private Component verdict() { return askKey.isEmpty() || askKey.equals("grenade") ? null : no != null ? t("Не надеть: " + no.text(), UI).withStyle(s -> s.withColor(NO & 0xFFFFFF)) : null; }
   private void small(GuiGraphics g, int i, int sel, String key, int mx, int my) { Slot q = menu.slots.get(i); boolean on = sel >= 0 && i - EquipMenu.S_QUICK + 4 == sel; int x = leftPos + q.x - 4, y = topPos + q.y - 4; Ui.slot(g, x, y, 24, 24); if (q.hasItem()) Ui.tile(g, x + 1, y + 1, 22, 22, Art.tint(q.getItem())); else if (key == null) Ui.icon(g, "atom", x + 6, y + 6, 12, 0x30FFFFFF); if (on || Ui.in(mx, my, x, y, 24, 24)) Ui.glow(g, x, y, 24, 24, on ? ACCENT : 0xA0C9D2D4); if (key != null) key(g, key, x, y, on); }

   private static int used(Grid g, int kind) { int n = 0; for (int s = 0; s < g.size(); s++) if (!g.get(s).isEmpty() && g.cell[s] >= 0 && (kind < 0 || g.zone != null && Packs.kind(g.zone[g.cell[s]]) == kind)) n += Sizes.area(g.get(s)); return n; }
   private int room(int kind) { int n = 0; for (Packs.Part p : menu.parts()) if (p.kind() == kind) n += p.w() * p.h(); return n; }

   @Override protected void renderBg(GuiGraphics g, float pt, int mx, int my) {
      int x = leftPos, y = topPos; LocalPlayer p = minecraft.player; if (p == null) return; int sel = p.getInventory().selected, ph = imageHeight - TOP, top = y + TOP; Ui.nine(g, "bar", x, y, imageWidth, 22, 48, 24, 4, -1);
      String nm = p.getGameProfile().getName(); Ui.icon(g, "person", x + 8, y + 6, 10, ACCENT); text(g, nm, TITLE, x + 22, y + 6, TXT); int fx = x + 30 + width(nm, TITLE); String fn = Weights.factionName(menu.faction); g.fill(fx, y + 6, fx + 1, y + 16, 0x50FFFFFF); text(g, fn, BOLD, fx + 7, y + 8, menu.faction.isBlank() ? DIM : ACCENT);
      String mo = Money.fmt(balance()) + " " + Money.symbol; Ui.right(g, mo, TITLE, x + imageWidth - 10, y + 6, Ui.MONEY); Ui.icon(g, "cash", x + imageWidth - 24 - width(mo, TITLE), y + 6, 10, Ui.MONEY);
      if (box()) {
         Ui.panel(g, x, top, 262, ph); Grid b = menu.box.grid; Ui.head(g, menu.box.stash ? "box" : menu.box.title.startsWith("Тело") ? "skull" : "box", Ui.fit(menu.box.title.toUpperCase(Locale.ROOT), Ui.HEAD, 130), x + 8, y + 32, 178, used(b, -1) + " / " + b.cols * b.rows, DIM); Ui.button(g, x + 192, y + 30, 56, "sort", "Сложить", false, mx, my); drawGrid(g, 2, mx, my);
         Ui.panel(g, x + 266, top, 142, ph); Ui.head(g, "person", "СНАРЯЖЕНИЕ", x + 274, y + 29, 126, null, 0); for (int i = 0; i < 8; i++) wear(g, i, mx, my); for (int i = 0; i < 4; i++) drawWeapon(g, i, mx, my, sel); Ui.head(g, "atom", "ПОЯС", x + 274, y + 241, 126, null, 0); Ui.head(g, "bolt", "БЫСТРЫЕ СЛОТЫ", x + 274, y + 287, 126, null, 0);
      } else {
         Ui.panel(g, x, top, 206, ph); Ui.image(g, "spot", x + 34, y + 30, 138, 146, 276, 300, -1); g.enableScissor(x + 36, y + 28, x + 170, y + 176); InventoryScreen.renderEntityInInventoryFollowsMouse(g, x + 103, y + 168, 66, (float) (x + 103 - mx), (float) (y + 62 - my), p); g.disableScissor();
         for (int i = 0; i < 8; i++) wear(g, i, mx, my); for (int i = 0; i < 4; i++) drawWeapon(g, i, mx, my, sel); Ui.head(g, "atom", "ПОЯС С АРТЕФАКТАМИ", x + 8, y + 254, 190, "[" + ClientInit.beltKeyName() + "]", DIM); Ui.head(g, "bolt", "БЫСТРЫЕ СЛОТЫ", x + 8, y + 300, 190, null, 0);
         Ui.panel(g, x + MX, top, MW, ph); tab(g, x + MX + 8, y + 30, "СОСТОЯНИЕ", tab == 0, mx, my); tab(g, x + MX + 101, y + 30, "ЭФФЕКТЫ", tab == 1, mx, my); if (tab == 0) drawStats(g, p, x + MX + 8, y + 50, y + 334); else drawEffects(g, p, x + MX + 8, y + 50, y + 334); Ui.center(g, "Пробел — повернуть   ·   Shift — переложить   ·   F — использовать", SMALL, x + MX + MW / 2, y + 338, Ui.FAINT);
      }
      for (int i = 0; i < 5; i++) small(g, EquipMenu.S_BELT + i, -1, null, mx, my); for (int i = 0; i < 5; i++) small(g, EquipMenu.S_QUICK + i, sel, String.valueOf(i + 5), mx, my);
      // справа: карманы и сумка, разгрузка, рюкзак
      int rx = x + RX; Ui.panel(g, x + 412, top, 220, ph); Ui.head(g, "pocket", "КАРМАНЫ", rx, y + 30, 134, null, 0); Ui.head(g, "pouch", "СУМКА", rx + 148, y + 30, 60, null, 0);
      double w = weight(); boolean slow = Carry.penalty(w, bonus()) > 0; int wc = w > cap() ? BAD : slow ? ACCENT : GOOD; Ui.icon(g, "kg", rx, y + 71, 9, wc); text(g, Weights.fmt(w), BOLD, rx + 13, y + 71, w > cap() ? BAD : TXT); text(g, "/ " + Weights.fmt(cap()) + " кг", SMALL, rx + 15 + width(Weights.fmt(w), BOLD), y + 72, DIM); Ui.bar(g, rx, y + 84, 134, w / cap(), wc, Carry.free(bonus()) / cap());
      ItemStack rg = menu.extra.getItem(Extra.RIG), bp = menu.extra.getItem(Extra.PACK); int rr = room(Packs.RIG), pr = room(Packs.PACK); boolean own = rg.isEmpty() && rr > 0;
      Ui.head(g, "rig", own ? "ПОДСУМКИ КОСТЮМА" : rr > 0 ? Ui.fit(Art.name(rg).toUpperCase(Locale.ROOT), Ui.HEAD, 130) : "РАЗГРУЗКА", rx, y + 97, 208, rr > 0 ? used(menu.bag, Packs.RIG) + " / " + rr : null, DIM); if (rr == 0) none(g, rx, y + 110, 48, "rig", "Разгрузка не надета");
      Ui.head(g, "bag", pr > 0 && !bp.isEmpty() ? Ui.fit(Art.name(bp).toUpperCase(Locale.ROOT), Ui.HEAD, 100) : "РЮКЗАК", rx, y + 163, pr > 0 ? 150 : 208, pr > 0 ? used(menu.bag, Packs.PACK) + " / " + pr : null, DIM); if (pr == 0) none(g, rx, y + 176, 166, "bag", "Рюкзак не надет"); else Ui.button(g, rx + 154, y + 161, 54, "sort", "Сложить", false, mx, my);
      drawGrid(g, 0, mx, my); drawGrid(g, 1, mx, my);
   }
   private void none(GuiGraphics g, int x, int y, int h, String ico, String s) { g.fill(x - 1, y - 1, x + 209, y + h + 1, 0xFF2B3234); g.fill(x, y, x + 208, y + h, 0xFF111415); Ui.hatch(g, x, y, 208, h, 0xFFFFFFFF); int k = h > 60 ? 32 : 18; Ui.icon(g, ico, x + 104 - k / 2, y + h / 2 - k / 2 - 6, k, 0x4CFFFFFF); Ui.center(g, s, SMALL, x + 104, y + h / 2 + k / 2 - 3, DIM); }
   private void tab(GuiGraphics g, int x, int y, String s, boolean on, int mx, int my) { boolean o = Ui.in(mx, my, x, y, 89, 15); if (on) g.fillGradient(x, y, x + 89, y + 15, 0x00D6A654, 0x38D6A654); g.fill(x, y + 15, x + 89, y + 16, on ? ACCENT : 0x30FFFFFF); Ui.center(g, s, Ui.HEAD, x + 44, y + 3, on ? TXT : o ? 0xFFBBC1BE : DIM); }

   // ------------------------------------------------------------------ выбор размера предметов (операторам)
   private static boolean sizing; private int eg, es, ex, ey; private ItemStack ed = ItemStack.EMPTY;
   private boolean op() { return minecraft.player.hasPermissions(2); }
   private void edit(int g, int s, ItemStack t, double x, double y) { if (t.isEmpty()) return; eg = g; es = s; ed = t.copy(); ex = (int) Math.min(x + 10, leftPos + imageWidth - 134); ey = (int) Math.min(y, topPos + imageHeight - 12 - eh()); }
   private int rows() { return Carry.wearable(ed) ? 4 : 3; }
   private int eh() { return 40 + rows() * 18; }
   private String val(int i) { int[] v = Sizes.of(ed); return i < 2 ? v[i] + "" : i == 2 ? Weights.kg(Weights.of(ed)) : "+" + Weights.fmt(Carry.bonus(ed)); }
   private int editX() { return leftPos + 400; }
   private void drawEdit(GuiGraphics g, int mx, int my) {
      if (!op()) return; int bx = editX(), by = topPos + 4; Ui.button(g, bx, by, 74, "ruler", "Размер и вес", sizing, mx, my); if (!sizing) return; if (ed.isEmpty()) { Ui.right(g, "Нажми на предмет", SMALL, bx - 6, by + 4, ACCENT); return; }
      g.pose().pushPose(); g.pose().translate(0, 0, 400); Ui.panel(g, ex, ey, 128, eh()); text(g, Ui.fit(ed.getHoverName().getString(), BOLD, 106), BOLD, ex + 8, ey + 6, TXT); Ui.right(g, "×", BOLD, ex + 121, ey + 6, DIM);
      String[] nm = {"Ширина", "Высота", "Вес, кг", "Запас, кг"}; for (int i = 0; i < rows(); i++) { int y = ey + 22 + i * 18; text(g, nm[i], UI, ex + 8, y + 3, DIM); Ui.button(g, ex + 56, y, 16, null, "−", false, mx, my); Ui.center(g, val(i), BOLD, ex + 88, y + 3, TXT); Ui.button(g, ex + 105, y, 16, null, "+", false, mx, my); }
      text(g, Sizes.isGun(ed) ? "для всех таких пушек" : "для всех таких предметов", SMALL, ex + 8, ey + eh() - 17, DIM); text(g, "Shift — ×10", SMALL, ex + 8, ey + eh() - 9, DIM); g.pose().popPose();
   }
   private boolean clickEdit(double x, double y) {
      if (!op()) return false; if (Ui.in(x, y, editX(), topPos + 4, 74, 14)) { sizing = !sizing; ed = ItemStack.EMPTY; click(); return true; } if (!sizing || ed.isEmpty() || !Ui.in(x, y, ex, ey, 128, eh())) return false;
      if (y < ey + 18 && x > ex + 112) { ed = ItemStack.EMPTY; return true; } int[] v = Sizes.of(ed).clone();
      for (int i = 0; i < rows(); i++) if (y >= ey + 22 + i * 18 && y < ey + 36 + i * 18) {
         int d = x >= ex + 56 && x < ex + 72 ? -1 : x >= ex + 105 && x < ex + 121 ? 1 : 0; if (d == 0) return true;
         if (i >= 2) { double o = i == 2 ? Weights.of(ed) : Carry.bonus(ed), st = i == 3 ? 1 : o < 0.1 - 1e-6 || d < 0 && o < 0.1 + 1e-6 ? 0.01 : 0.1, nv = Math.max(0, o + d * st * (hasShiftDown() ? 10 : 1)); act(i == 2 ? EquipMenu.KG : EquipMenu.BONUS, eg, es, (int) Math.min(32000, Math.round(nv * 100)), 0); } else { v[i] = Math.max(1, Math.min(8, v[i] + d)); act(EquipMenu.SIZE, eg, es, v[0] | v[1] << 4, 0); } click();
      } return true;
   }

   // ------------------------------------------------------------------ мышь и клавиши
   private boolean gridClick(double x, double y, int b) {
      if (b == 0 && clickEdit(x, y)) return true; if (b > 1) return false; int g = gridAt(x, y); ItemStack c = hand();
      if (b == 0 && Ui.in(x, y, leftPos + RX + 154, topPos + 161, 54, 13) && room(Packs.PACK) > 0) { act(EquipMenu.SORT, 0, 0, 0, 0); click(); return true; } if (b == 0 && box() && Ui.in(x, y, leftPos + 192, topPos + 30, 56, 13)) { act(EquipMenu.SORT, 2, 0, 0, 0); click(); return true; }
      if (box() && b == 0 && Ui.in(x, y, leftPos + 250, topPos + EquipMenu.BOX_Y, 10, BOX_ROWS * C)) { dragBar = true; bar(y); return true; }
      if (g >= 0) { Grid q = menu.grid(g); int cell = cellAt(g, x, y), s = q.at(cell);
         if (c.isEmpty()) { if (s < 0 || q.hid[s]) return true; if (sizing) { edit(g, s, q.get(s), x, y); return true; } if (hasShiftDown()) { act(EquipMenu.QUICK, g, s, 0, 0); click(); return true; } rot = q.rot[s]; held = q.get(s).copy(); pressed = b == 0; pickX = (int) x; pickY = (int) y; act(EquipMenu.CLICK, g, 0, cell, b == 1 ? 1 : 0); click(); return true; }
         place(g, x, y, c, b == 1); return true; }
      int w = weaponAt(x, y); if (sizing && w >= 0) { edit(3, EquipMenu.S_WEAPON + w, minecraft.player.getInventory().getItem(w), x, y); return true; } if (sizing && hoveredSlot != null && hoveredSlot.hasItem()) { edit(3, hoveredSlot.index, hoveredSlot.getItem(), x, y); return true; }
      if (w >= 0) { ItemStack t = minecraft.player.getInventory().getItem(w); if (c.isEmpty() && !t.isEmpty() && !hasShiftDown()) { rot = false; held = t.copy(); pressed = b == 0; pickX = (int) x; pickY = (int) y; } slotClicked(menu.slots.get(EquipMenu.S_WEAPON + w), EquipMenu.S_WEAPON + w, b, hasShiftDown() ? ClickType.QUICK_MOVE : ClickType.PICKUP); click(); return true; } return false;
   }
   private void place(int g, double x, double y, ItemStack t, boolean one) { act(EquipMenu.CLICK, g, anchor(g, x, y, t), cellAt(g, x, y), (one ? 1 : 0) | (rot ? 2 : 0)); click(); }
   private void bar(double y) { int n = Math.max(0, menu.box.grid.rows - BOX_ROWS); scroll = (int) Math.max(0, Math.min(n, Math.round((y - topPos - EquipMenu.BOX_Y - 20) / (BOX_ROWS * C - 40) * n))); }
   @Override public boolean mouseDragged(double x, double y, int b, double dx, double dy) { if (dragBar) { bar(y); return true; } if (pressed || gridAt(x, y) >= 0) return true; return super.mouseDragged(x, y, b, dx, dy); }
   @Override public boolean mouseReleased(double x, double y, int b) {
      if (dragBar) { dragBar = false; return true; }
      if (pressed && b == 0) { pressed = false; if (Math.hypot(x - pickX, y - pickY) > 7) { int g = gridAt(x, y), w = weaponAt(x, y); if (g >= 0) place(g, x, y, held, false); else if (w >= 0) slotClicked(menu.slots.get(EquipMenu.S_WEAPON + w), EquipMenu.S_WEAPON + w, 0, ClickType.PICKUP); else if (hoveredSlot != null) slotClicked(hoveredSlot, hoveredSlot.index, 0, ClickType.PICKUP); else if (hasClickedOutside(x, y, leftPos, topPos, b)) slotClicked(null, -999, 0, ClickType.PICKUP); } return true; }
      if (gridAt(x, y) >= 0 || weaponAt(x, y) >= 0) { isQuickCrafting = false; return true; } return super.mouseReleased(x, y, b);
   }
   @Override public boolean keyPressed(int k, int sc, int m) {
      double x = minecraft.mouseHandler.xpos() * width / minecraft.getWindow().getScreenWidth(), y = minecraft.mouseHandler.ypos() * height / minecraft.getWindow().getScreenHeight(); int g = gridAt(x, y), s = g < 0 ? -1 : menu.grid(g).at(cellAt(g, x, y)); boolean e = hand().isEmpty();
      if (k == 32) { if (!e) { if (!Grid.square(hand())) { rot = !rot; click(); } } else if (s >= 0) { act(EquipMenu.TURN, g, s, 0, 0); click(); } return true; }
      if (s >= 0 && e) { if (minecraft.options.keyDrop.matches(k, sc)) { act(EquipMenu.DROP, g, s, 0, hasControlDown() ? 0 : 1); return true; } for (int i = 0; i < 9; i++) if (minecraft.options.keyHotbarSlots[i].matches(k, sc)) { act(EquipMenu.HOTBAR, g, s, i, 0); click(); return true; } }
      if (k == 70) { int q = weaponAt(x, y); if (q < 0 && hoveredSlot != null && hoveredSlot.index >= EquipMenu.S_QUICK && hoveredSlot.index < EquipMenu.S_GRID) q = 4 + hoveredSlot.index - EquipMenu.S_QUICK; if (e && s >= 0 && g < 2) act(EquipMenu.USE, g, s, 0, 0); else if (e && q >= 0) act(EquipMenu.USE, 3, q, 0, 0); return true; }
      int w = weaponAt(x, y); if (w >= 0 && e && minecraft.options.keyDrop.matches(k, sc)) { slotClicked(menu.slots.get(EquipMenu.S_WEAPON + w), EquipMenu.S_WEAPON + w, 1, ClickType.THROW); return true; } return super.keyPressed(k, sc, m);
   }
   @Override public boolean mouseScrolled(double x, double y, double d) {
      if (box()) { scroll = (int) Math.max(0, Math.min(Math.max(0, menu.box.grid.rows - BOX_ROWS), scroll - Math.signum(d) * 2)); return true; }
      if (Ui.in(x, y, leftPos + MX, topPos + TOP, MW, imageHeight - TOP)) { effScroll = (int) Math.max(0, Math.min(Math.max(0, effContent - 284), effScroll - d * 18)); return true; } return super.mouseScrolled(x, y, d);
   }
   @Override public boolean mouseClicked(double x, double y, int b) {
      if (gridClick(x, y, b)) return true; if (b == 0 && !box()) for (int i = 0; i < 2; i++) if (Ui.in(x, y, leftPos + MX + 8 + i * 93, topPos + 30, 89, 16)) { tab = i; effScroll = 0; click(); return true; } return super.mouseClicked(x, y, b);
   }
   @Override protected boolean hasClickedOutside(double x, double y, int l, int t, int b) { return !Ui.in(x, y, l, t, imageWidth, imageHeight) || Ui.in(x, y, l, t, imageWidth, 22); }

   // ------------------------------------------------------------------ состояние и эффекты
   private int stat(GuiGraphics g, int x, int y, String n, String v, int c) { text(g, n, UI, x, y, DIM); Ui.right(g, v, BOLD, x + STAT_W - 4, y, c); g.fill(x, y + 12, x + STAT_W - 4, y + 13, 0x14FFFFFF); return y + 16; }
   private void section(GuiGraphics g, String s, int x, int y) { text(g, s.toUpperCase(Locale.ROOT), Ui.HEAD, x, y - 1, ACCENT); }
   private void scrollbar(GuiGraphics g, int x, int t, int b, int n) { effContent = n; int h = b - t; effScroll = Math.min(effScroll, Math.max(0, n - h)); if (n > h) { int k = Math.max(12, h * h / n), y = t + (h - k) * effScroll / Math.max(1, n - h); g.fill(x, t, x + 2, b, 0x30FFFFFF); g.fill(x, y, x + 2, y + k, ACCENT); } }

   private void drawStats(GuiGraphics var1, Player var2, int var3, int var4, int var5) {
      int var6 = STAT_W;
      var1.enableScissor(var3 - 2, var4, var3 + var6 + 2, var5);
      int var7 = var4 + 2 - this.effScroll;
      this.section(var1, "Состояние", var3, var7);
      var7 += 12;
      var7 = this.stat(
         var1,
         var3,
         var7,
         "Здоровье",
         Weights.fmt((double)var2.getHealth()) + " / " + Weights.fmt((double)var2.getMaxHealth()),
         var2.getHealth() < var2.getMaxHealth() * 0.35F ? Ui.BAD : Ui.GOOD
      );
      var7 = this.stat(var1, var3, var7, "Сытость", var2.getFoodData().getFoodLevel() + " / 20", var2.getFoodData().getFoodLevel() < 7 ? Ui.BAD : Ui.TXT);
      double var8 = var2.getAttributeValue(Attributes.MOVEMENT_SPEED) / 0.1 * 100.0;
      var7 = this.stat(var1, var3, var7, "Скорость", Math.round(var8) + "%", var8 < 99.5 ? Ui.BAD : (var8 > 100.5 ? Ui.GOOD : Ui.TXT));
      double var10 = this.weight();
      double bn = bonus(), var12 = Carry.penalty(var10, bn);
      var7 = this.stat(var1, var3, var7, "Груз", Weights.fmt(var10) + " / " + Weights.fmt(cap()) + " кг", var10 > cap() ? Ui.BAD : Ui.TXT);
      var7 = this.stat(var1, var3, var7, "Не мешает до", Weights.fmt(Carry.free(bn)) + " кг", Ui.TXT);
      if (bn > 0) var7 = this.stat(var1, var3, var7, "Запас от снаряжения", "+" + Weights.fmt(bn) + " кг", Ui.GOOD);
      var7 = this.stat(var1, var3, var7, "Груз замедляет", var12 > 0.0 ? "-" + Math.round(var12 * 100.0) + "%" : "нет", var10 > cap() ? Ui.BAD : var12 > 0.0 ? Ui.ACCENT : Ui.GOOD);
      if (var10 > cap()) var7 = this.stat(var1, var3, var7, "Перегруз", "бег невозможен", Ui.BAD);
      var7 += 6;
      ItemStack ves = menu.extra.getItem(Extra.VEST);
      if (ves.getItem() instanceof Sized vz) { this.section(var1, "Броник", var3, var7); var7 += 12; for (String[] q : vz.info(ves)) var7 = this.stat(var1, var3, var7, q[0], q[1], q.length > 2 ? Ui.BAD : Ui.TXT); var7 += 6; }
      for (int gi = -2; gi < 2; gi++) { ItemStack q = menu.extra.getItem(gi == -2 ? Extra.PACK : gi < 0 ? Extra.RIG : Extra.HELMET + gi); if (q.getItem() instanceof Sized z) { this.section(var1, gi == -2 ? "Рюкзак" : gi < 0 ? "Разгрузка" : gi == 0 ? "Шлем" : "Маска", var3, var7); var7 += 12; for (String[] w : z.info(q)) var7 = this.stat(var1, var3, var7, w[0], w[1], w.length > 2 ? Ui.BAD : Ui.TXT); var7 += 6; } }
      ItemStack var14 = var2.getInventory().getArmor(2);
      this.section(var1, "Костюм", var3, var7);
      var7 += 12;
      if (var14.isEmpty()) {
         this.text(var1, "Костюм не надет", UI, var3, var7, Ui.DIM);
         var7 += 14;
      } else {
         String var15 = var14.getHoverName().getString();
         if (this.width(var15, BOLD) > var6) {
            while (var15.length() > 1 && this.width(var15 + "…", BOLD) > var6) {
               var15 = var15.substring(0, var15.length() - 1);
            }

            var15 = var15 + "…";
         }

         this.text(var1, var15, BOLD, var3, var7, Ui.ACCENT);
         var7 += 13;
         List<SuitInfo.Line> var16 = SuitInfo.lines(var14);
         if (var16.isEmpty()) {
            if (var14.getItem() instanceof ArmorItem var30) {
               var7 = this.stat(var1, var3, var7, "Броня", String.valueOf(var30.getDefense()), Ui.TXT);
               var7 = this.stat(var1, var3, var7, "Прочность брони", Weights.fmt((double)var30.getToughness()), Ui.TXT);
            }
         } else {
            for (SuitInfo.Line var18 : var16) {
               var7 = this.stat(var1, var3, var7, var18.label(), var18.value(), var18.positive() ? Ui.GOOD : Ui.BAD);
            }
         }

         if (var14.isDamageableItem()) {
            int var31 = var14.getMaxDamage();
            int var33 = var31 - var14.getDamageValue();
            var7 = this.stat(
               var1, var3, var7, "Состояние костюма", Math.round((double)var33 * 100.0 / (double)var31) + "%", var33 < var31 / 4 ? Ui.BAD : Ui.TXT
            );
         }
      }

      var1.disableScissor();
      this.scrollbar(var1, var3 + var6 + 4, var4, var5, var7 + this.effScroll - var4);
   }

   private void drawEffects(GuiGraphics var1, Player var2, int var3, int var4, int var5) {
      Collection<MobEffectInstance> var6 = var2.getActiveEffects();
      if (var6.isEmpty()) {
         this.text(var1, "Нет активных эффектов", UI, var3 + 2, var4 + 2, Ui.DIM);
         this.effContent = 0;
      } else {
         int var7 = STAT_W;
         var1.enableScissor(var3, var4, var3 + var7, var5);
         int var8 = var4 - this.effScroll;

         for (MobEffectInstance var10 : var6) {
            MobEffect var11 = var10.getEffect();
            List<String> var12 = EffectInfo.describe(var10);
            int var13 = 0;

            for (String var15 : var12) {
               var13 += this.font.split(t("• " + var15, SMALL), var7 - 10).size() * 9;
            }

            int var27 = 26 + var13 + 4;
            var1.fill(var3, var8, var3 + var7, var8 + var27, 0x50101416);
            var1.fill(var3, var8, var3 + 2, var8 + var27, var11.isBeneficial() ? Ui.GOOD : Ui.BAD);
            TextureAtlasSprite var28 = this.minecraft.getMobEffectTextures().get(var11);
            var1.blit(var3 + 5, var8 + 4, 0, 18, 18, var28);
            String var16 = var11.getDisplayName().getString() + (var10.getAmplifier() > 0 ? " " + roman(var10.getAmplifier() + 1) : "");
            int var17 = var7 - 32;
            if (this.width(var16, BOLD) > var17) {
               while (var16.length() > 1 && this.width(var16 + "…", BOLD) > var17) {
                  var16 = var16.substring(0, var16.length() - 1);
               }

               var16 = var16 + "…";
            }

            this.text(var1, var16, BOLD, var3 + 27, var8 + 4, var11.isBeneficial() ? Ui.GOOD : Ui.BAD);
            String var18 = var10.isInfiniteDuration() ? "∞" : MobEffectUtil.formatDuration(var10, 1.0F).getString();
            this.text(var1, "Осталось: " + var18, SMALL, var3 + 27, var8 + 15, Ui.DIM);
            int var19 = var8 + 26;

            for (String var21 : var12) {
               for (FormattedCharSequence var23 : this.font.split(t("• " + var21, SMALL), var7 - 10)) {
                  var1.drawString(this.font, var23, var3 + 6, var19, Ui.TXT, false);
                  var19 += 9;
               }
            }

            var8 += var27 + 4;
         }

         var1.disableScissor();
         this.effContent = var8 + this.effScroll - var4;
         int var24 = var5 - var4;
         if (this.effContent > var24) {
            int var25 = Math.max(12, var24 * var24 / this.effContent);
            int var26 = var4 + (var24 - var25) * this.effScroll / Math.max(1, this.effContent - var24);
            var1.fill(var3 + var7 + 2, var4, var3 + var7 + 4, var5, 822083583);
            var1.fill(var3 + var7 + 2, var26, var3 + var7 + 4, var26 + var25, Ui.ACCENT);
         }
      }
   }

   private static String roman(int var0) {
      String[] var1 = new String[]{"", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"};
      return var0 >= 0 && var0 < var1.length ? var1[var0] : String.valueOf(var0);
   }

}
