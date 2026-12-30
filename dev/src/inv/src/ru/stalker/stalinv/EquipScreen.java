package ru.stalker.stalinv;

import com.mojang.blaze3d.platform.Window;
import java.util.Collection;
import java.util.List;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffectUtil;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ItemStack;

public class EquipScreen extends AbstractContainerScreen<EquipMenu> {
   static final int BG = -334556657;
   static final int PANEL = -233300968;
   static final int PANEL2 = -233564396;
   static final int EDGE = -13485776;
   static final int EDGE_HI = -10853296;
   static final int SLOT = -15986932;
   static final int SLOT_EDGE = -14012119;
   static final int TXT = -1908012;
   static final int DIM = -7498874;
   static final int ACCENT = -2971314;
   static final int GOOD = -7944334;
   static final int BAD = -2532276;
   static final int MONEY = -1522854;
   static final Style UI = Style.EMPTY.withFont(new ResourceLocation("stalinv", "ui"));
   static final Style SMALL = Style.EMPTY.withFont(new ResourceLocation("stalinv", "small"));
   static final Style BOLD = Style.EMPTY.withFont(new ResourceLocation("stalinv", "bold"));
   static final Style TITLE = Style.EMPTY.withFont(new ResourceLocation("stalinv", "title"));
   static final int LEFT_W = 210;
   static final int MID_X = 214;
   static final int MID_W = 166;
   static final int RIGHT_X = 384;
   static final String[] WEAPON_NAMES = new String[]{"Основное 1", "Основное 2", "Пистолет", "Нож"};
   private int tab = 0;
   private int effScroll = 0;
   private int effContent = 0;
   private boolean scaled = false;

   public EquipScreen(EquipMenu var1, Inventory var2, Component var3) {
      super(var1, var2, var3);
      this.imageWidth = 600;
      this.imageHeight = 340;
   }

   protected void init() {
      Window var1 = this.minecraft.getWindow();
      int var2 = (int)Math.round(var1.getGuiScale());
      int var3 = var2;

      while (var3 > 1 && (var1.getWidth() / var3 < this.imageWidth + 12 || var1.getHeight() / var3 < this.imageHeight + 12)) {
         var3--;
      }

      if (var3 != var2) {
         var1.setGuiScale((double)var3);
         this.width = var1.getGuiScaledWidth();
         this.height = var1.getGuiScaledHeight();
         this.scaled = true;
      }

      super.init();
   }

   public void removed() {
      super.removed();
      if (this.scaled) {
         Window var1 = this.minecraft.getWindow();
         var1.setGuiScale((double)var1.calculateScale((Integer)this.minecraft.options.guiScale().get(), this.minecraft.isEnforceUnicode()));
         this.scaled = false;
      }
   }

   static MutableComponent t(String var0, Style var1) {
      return Component.literal(var0).setStyle(var1);
   }

   private int text(GuiGraphics var1, String var2, Style var3, int var4, int var5, int var6) {
      return var1.drawString(this.font, t(var2, var3), var4, var5, var6, false);
   }

   private int width(String var1, Style var2) {
      return this.font.width(t(var1, var2));
   }

   private void textRight(GuiGraphics var1, String var2, Style var3, int var4, int var5, int var6) {
      this.text(var1, var2, var3, var4 - this.width(var2, var3), var5, var6);
   }

   private void textCenter(GuiGraphics var1, String var2, Style var3, int var4, int var5, int var6) {
      this.text(var1, var2, var3, var4 - this.width(var2, var3) / 2, var5, var6);
   }

   private void panel(GuiGraphics var1, int var2, int var3, int var4, int var5) {
      var1.fill(var2, var3, var2 + var4, var3 + var5, -233300968);
      var1.fill(var2, var3, var2 + var4, var3 + 1, -10853296);
      var1.fill(var2, var3 + var5 - 1, var2 + var4, var3 + var5, -13485776);
      var1.fill(var2, var3, var2 + 1, var3 + var5, -13485776);
      var1.fill(var2 + var4 - 1, var3, var2 + var4, var3 + var5, -13485776);
   }

   private void frame(GuiGraphics var1, int var2, int var3, int var4, int var5) {
      int var6 = (var4 - 16) / 2;
      int var7 = var2 - var6 - 1;
      int var8 = var3 - var6 - 1;
      int var9 = var2 + 16 + var6 + 1;
      int var10 = var3 + 16 + var6 + 1;
      var1.fill(var7, var8, var9, var10, var5);
      var1.fill(var7 + 1, var8 + 1, var9 - 1, var10 - 1, -15986932);
   }

   private void header(GuiGraphics var1, String var2, int var3, int var4) {
      var1.fill(var3, var4 + 1, var3 + 2, var4 + 9, -2971314);
      this.text(var1, var2, BOLD, var3 + 6, var4, -1908012);
   }

   public void render(GuiGraphics var1, int var2, int var3, float var4) {
      this.renderBackground(var1); ItemStack c = menu.getCarried(); ask(var2, var3); menu.setCarried(ItemStack.EMPTY); super.render(var1, var2, var3, var4); menu.setCarried(c); if (c.isEmpty()) { if (!pressed) rot = false; }
      if (!c.isEmpty()) { int[] v = Sizes.of(c, rot); int w = v[0] * C, h = v[1] * C; var1.pose().pushPose(); var1.pose().translate(0, 0, 300); var1.fill(var2 - w / 2, var3 - h / 2, var2 + w / 2, var3 + h / 2, Art.tint(c) & 0xFFFFFF | 0xB0000000); var1.renderOutline(var2 - w / 2, var3 - h / 2, w, h, 0xC0D2A94E); Art.item(var1, c, var2 - w / 2 + 2, var3 - h / 2 + 2, w - 4, h - 4, rot); Art.count(var1, c, var2 + w / 2, var3 + h / 2); Component no = verdict(); if (no != null) { int n = font.width(no) / 2 + 5, y = var3 + h / 2 + 5; var1.fill(var2 - n, y, var2 + n, y + 14, 0xF0100C0B); var1.renderOutline(var2 - n, y, n * 2, 14, NO); var1.drawString(font, no, var2 - n + 5, y + 3, NO, false); } var1.pose().popPose(); return; }
      int g = gridAt(var2, var3), s = g < 0 ? -1 : menu.grid(g).at(cellAt(g, var2, var3)), wp = weaponAt(var2, var3); ItemStack t = s >= 0 ? menu.grid(g).hid[s] ? ItemStack.EMPTY : menu.grid(g).get(s) : wp >= 0 ? minecraft.player.getInventory().getItem(wp) : ItemStack.EMPTY;
      drawEdit(var1, var2, var3); if (sizing && !ed.isEmpty() && var2 >= ex && var2 < ex + 128 && var3 >= ey && var3 < ey + eh()) return;
      if (sizing) return;
      if (!t.isEmpty()) { List<Component> l = new java.util.ArrayList<>(getTooltipFromContainerItem(t)); Component no = t == asked ? verdict() : null; if (no != null) l.add(1, no); var1.renderTooltip(font, l, t.getTooltipImage(), t, var2, var3); } else this.renderTooltip(var1, var2, var3);
   }

   protected void renderLabels(GuiGraphics var1, int var2, int var3) {
   }

   private double bonus() { return Carry.bonus(minecraft.player) + Carry.bonus(menu.extra.getItem(Extra.RIG)); }
   private double cap() { return Carry.max(bonus()); }

   private double weight() {
      LocalPlayer var1 = this.minecraft.player;
      double var2 = var1 == null ? 0.0 : Weights.total(var1.getInventory());

      for (int var4 = 0; var4 < ((EquipMenu)this.menu).extra.getContainerSize(); var4++) {
         ItemStack var5 = ((EquipMenu)this.menu).extra.getItem(var4);
         if (!var5.isEmpty()) {
            var2 += Weights.of(var5) * (double)var5.getCount();
         }
      }

      for (int var6 = 0; var6 < ((EquipMenu)this.menu).belt.getContainerSize(); var6++) {
         ItemStack var7 = ((EquipMenu)this.menu).belt.getItem(var6);
         if (!var7.isEmpty()) {
            var2 += Weights.of(var7) * (double)var7.getCount();
         }
      }

      var2 += Weights.of(menu.getCarried()) * menu.getCarried().getCount();
      return var2;
   }

   private long balance() {
      LocalPlayer var1 = this.minecraft.player;
      long var2 = 0L;
      if (var1 != null) {
         for (int var4 = 0; var4 < var1.getInventory().getContainerSize(); var4++) {
            var2 += Money.of(var1.getInventory().getItem(var4));
         }
      }

      for (int var5 = 0; var5 < ((EquipMenu)this.menu).extra.getContainerSize(); var5++) {
         var2 += Money.of(((EquipMenu)this.menu).extra.getItem(var5));
      }

      if (var1 != null) {
         var2 += Money.of(((EquipMenu)this.menu).getCarried());
      }

      return var2;
   }

   // ------------------------------------------------------------------ раскладка окна
   private boolean box() { return menu.box != null; }
   private int bagX() { return EquipMenu.GRID_X; }
   private int scroll, pickX, pickY, pickG = -1; private boolean rot, pressed, dragBar; private ItemStack held = ItemStack.EMPTY;
   private static final int C = EquipMenu.CELL, BOX_ROWS = 11;
   /** где на экране сетка: x, y, сколько рядов видно */
   private int[] area(int g) { return g == 0 ? new int[]{leftPos + bagX(), topPos + EquipMenu.GRID_Y, EquipMenu.ROWS} : g == 1 ? new int[]{leftPos + menu.pouchPos()[0], topPos + menu.pouchPos()[1], 2} : new int[]{leftPos + EquipMenu.BOX_X, topPos + EquipMenu.GRID_Y, BOX_ROWS}; }
   private int shift(int g) { return g == 2 ? scroll : 0; }
   private int gridAt(double x, double y) { for (int g = 0; g < (box() ? 3 : 2); g++) { int[] a = area(g); if (x >= a[0] && y >= a[1] && x < a[0] + menu.grid(g).cols * C && y < a[1] + Math.min(a[2], menu.grid(g).rows) * C) return g; } return -1; }
   private int cellAt(int g, double x, double y) { int[] a = area(g); return (int) ((x - a[0]) / C) + ((int) ((y - a[1]) / C) + shift(g)) * menu.grid(g).cols; }
   /** куда ляжет левый верхний угол предмета, если держать его за середину */
   private int anchor(int g, double x, double y, ItemStack t) {
      int[] a = area(g), v = Sizes.of(t, rot); Grid q = menu.grid(g); int cx = (int) Math.round((x - a[0]) / C - v[0] / 2.0), cy = (int) Math.round((y - a[1]) / C - v[1] / 2.0) + shift(g); if (v[0] > q.cols || v[1] > q.rows) return -1; cx = Math.max(0, Math.min(q.cols - v[0], cx)); cy = Math.max(0, Math.min(q.rows - v[1], cy)); return cx + cy * q.cols;
   }
   private int weaponAt(double x, double y) { for (int i = 0; i < 4; i++) { int[] w = menu.weapon(i); if (x >= leftPos + w[0] && y >= topPos + w[1] && x < leftPos + w[0] + w[2] && y < topPos + w[1] + w[3]) return i; } return -1; }
   private ItemStack hand() { return menu.getCarried(); }
   private void act(int op, int g, int a, int b, int f) { StalInv.NET.sendToServer(new Net2.Act(menu.containerId, op, g, a, b, f)); }
   private void click() { minecraft.getSoundManager().play(net.minecraft.client.resources.sounds.SimpleSoundInstance.forUI(net.minecraft.sounds.SoundEvents.ARMOR_EQUIP_LEATHER, 1.25F, .35F)); }

   private void drawGrid(GuiGraphics g, int gi, int mx, int my) {
      Grid q = menu.grid(gi); int[] a = area(gi); int rows = Math.min(a[2], q.rows), x0 = a[0], y0 = a[1], w = q.cols * C, h = rows * C, off = shift(gi); g.fill(x0 - 1, y0 - 1, x0 + w + 1, y0 + h + 1, gi == 1 ? 0xFF6B5327 : 0xFF33393B); g.fill(x0, y0, x0 + w, y0 + h, SLOT);
      for (int i = 1; i < q.cols; i++) g.fill(x0 + i * C, y0, x0 + i * C + 1, y0 + h, 0xFF1C2022); for (int i = 1; i < rows; i++) g.fill(x0, y0 + i * C, x0 + w, y0 + i * C + 1, 0xFF1C2022);
      g.enableScissor(x0, y0, x0 + w, y0 + h); int hov = gridAt(mx, my) == gi ? q.at(cellAt(gi, mx, my)) : -1; ItemStack c = hand();
      for (int s = 0; s < q.size(); s++) { ItemStack t = q.get(s); if (t.isEmpty() || q.cell[s] < 0) continue; int[] v = Sizes.of(t, q.rot[s]); int x = x0 + q.cell[s] % q.cols * C, y = y0 + (q.cell[s] / q.cols - off) * C; if (y + v[1] * C <= y0 || y >= y0 + h) continue; if (q.hid[s]) Art.unknown(g, x, y, v[0] * C, v[1] * C, gi == 2 && menu.box.looking == s); else Art.tile(g, t, x, y, v[0] * C, v[1] * C, q.rot[s], s == hov && c.isEmpty()); }
      if (!c.isEmpty() && gridAt(mx, my) == gi) { int an = anchor(gi, mx, my, c); if (an >= 0) { int[] v = Sizes.of(c, rot); var u = q.under(an, v[0], v[1]); int hs = q.at(cellAt(gi, mx, my)); boolean merge = hs >= 0 && c.isStackable() && ItemStack.isSameItemSameTags(q.get(hs), c); if (merge) { v = Sizes.of(q.get(hs), q.rot[hs]); an = q.cell[hs]; } int x = x0 + an % q.cols * C, y = y0 + (an / q.cols - off) * C, col = merge || u != null && u.isEmpty() ? 0x4D6FBF5A : u != null && u.size() == 1 ? 0x4DD2A94E : 0x4DD95C4C; g.pose().pushPose(); g.pose().translate(0, 0, 250); g.fill(x, y, x + v[0] * C, y + v[1] * C, col); g.renderOutline(x, y, v[0] * C, v[1] * C, col | 0xFF000000); g.pose().popPose(); } }
      g.disableScissor();
      if (gi == 2 && q.rows > rows) { int bx = x0 + w + 4, k = Math.max(16, h * rows / q.rows), y = y0 + (h - k) * scroll / (q.rows - rows); g.fill(bx, y0, bx + 3, y0 + h, 0x30FFFFFF); g.fill(bx, y, bx + 3, y + k, ACCENT); }
   }
   private void drawWeapon(GuiGraphics g, int i, int mx, int my, int sel) {
      int[] w = menu.weapon(i); int x = leftPos + w[0], y = topPos + w[1]; ItemStack t = minecraft.player.getInventory().getItem(i); boolean on = sel == i, hov = weaponAt(mx, my) == i; g.fill(x, y, x + w[2], y + w[3], on ? ACCENT : hov ? 0xFF5A6468 : SLOT_EDGE); g.fill(x + 1, y + 1, x + w[2] - 1, y + w[3] - 1, SLOT);
      if (t.isEmpty()) textCenter(g, WEAPON_NAMES[i], SMALL, x + w[2] / 2, y + w[3] / 2 - 3, 0xFF5B625C); else { int[] v = Sizes.of(t); int cw = w[2] - 8, ch = w[3] - 6; g.enableScissor(x + 1, y + 1, x + w[2] - 1, y + w[3] - 1); if (Sizes.isGun(t) && Sizes.of(t)[0] > 3) Art.item(g, t, x + 4, y + 3 - ch, cw, ch * 3, false); else Art.item(g, t, x + 4, y + 3, cw, ch, false); g.disableScissor(); int n = t.getCount(); if (n > 1) textRight(g, n + "", BOLD, x + w[2] - 3, y + w[3] - 10, TXT); }
      g.pose().pushPose(); g.pose().translate(0, 0, 200); text(g, String.valueOf(i + 1), SMALL, x + 3, y + 3, on ? ACCENT : DIM); g.pose().popPose();
   }
   // ------------------------------------------------------------------ куда можно надеть
   private static final int YES = 0xFF6FBF5A, NO = 0xFFD9493A; private static final String[] NAMES = {"Костюм", "Броник", "", "", "Шлем", "Маска", "Разгрузка"};
   /** вещь, о которой сейчас речь: в руке или под мышкой */
   private ItemStack asked = ItemStack.EMPTY; private String askKey = ""; private Wear.Block no;
   private void ask(int mx, int my) {
      ItemStack c = hand(); if (c.isEmpty()) { int g = gridAt(mx, my), s = g < 0 ? -1 : menu.grid(g).at(cellAt(g, mx, my)); c = s < 0 || menu.grid(g).hid[s] ? ItemStack.EMPTY : menu.grid(g).get(s); }
      asked = c; askKey = Wear.key(c); no = askKey.isEmpty() ? null : Wear.why(minecraft.player, menu.extra, askKey, c);
   }
   /** ячейка одежды: силуэт того, что сюда надевают; зелёная — вещь подходит, красная — не надеть, красная рамка у того, что мешает */
   private void wear(GuiGraphics g, int i) {
      var q = menu.slots.get(i); String k = Wear.SLOT[i]; boolean mine = !askKey.isEmpty() && askKey.equals(k), by = no != null && no.by().equals(k), shut = !q.hasItem() && !k.equals("suit") && Wear.why(minecraft.player, menu.extra, k, ItemStack.EMPTY) != null; int sz = box() ? 18 : 24, col = mine ? no == null ? YES : NO : by ? NO : 0; float beat = .75f + .25f * (float) Math.sin(net.minecraft.Util.getMillis() / 180.0);
      frame(g, leftPos + q.x, topPos + q.y, sz, col != 0 ? col : SLOT_EDGE); int x = leftPos + q.x + 8 - sz / 2, y = topPos + q.y + 8 - sz / 2; if (col != 0) g.fill(x, y, x + sz, y + sz, (int) ((mine ? 0x60 : 0x40) * beat) << 24 | col & 0xFFFFFF);
      if (!q.hasItem()) { int t = col != 0 ? col : shut ? 0xFF6B7A5A : 0xFF7D868A; com.mojang.blaze3d.systems.RenderSystem.enableBlend(); g.setColor((t >> 16 & 255) / 255f, (t >> 8 & 255) / 255f, (t & 255) / 255f, col != 0 ? 1 : shut ? .3f : .5f); int n = sz - 4; g.blit(new ResourceLocation("stalinv", "textures/slot/" + k + ".png"), x + 2, y + 2, n, n, 0, 0, 64, 64, 64, 64); g.setColor(1, 1, 1, 1); if (shut && !mine) { g.pose().pushPose(); g.pose().translate(0, 0, 100); textCenter(g, "есть", SMALL, leftPos + q.x + 8, topPos + q.y + 5, GOOD); g.pose().popPose(); } }
      if (!box() && !NAMES[i].isEmpty()) textCenter(g, NAMES[i], SMALL, leftPos + q.x + 8, topPos + q.y + 21, col != 0 ? col : DIM);
   }
   private Component verdict() { return askKey.isEmpty() || askKey.equals("grenade") ? null : no != null ? t("Не надеть: " + no.text(), UI).withStyle(s -> s.withColor(NO & 0xFFFFFF)) : null; }
   private void small(GuiGraphics g, int i, int sel, String key) { net.minecraft.world.inventory.Slot q = menu.slots.get(i); boolean on = sel >= 0 && i - EquipMenu.S_QUICK + 4 == sel; int sz = box() ? 18 : 24; frame(g, leftPos + q.x, topPos + q.y, sz, on ? ACCENT : SLOT_EDGE); if (key != null) text(g, key, SMALL, leftPos + q.x - (box() ? 1 : 3), topPos + q.y - (box() ? 1 : 3), on ? ACCENT : DIM); }

   @Override
   protected void renderBg(GuiGraphics g, float pt, int mx, int my) {
      int x = leftPos, y = topPos; LocalPlayer p = minecraft.player; if (p == null) return; int sel = p.getInventory().selected; g.fill(x - 5, y - 5, x + imageWidth + 5, y + imageHeight + 5, BG); panel(g, x, y, imageWidth, 22);
      String nm = p.getGameProfile().getName(); text(g, nm, TITLE, x + 10, y + 6, TXT); int fx = x + 18 + width(nm, TITLE); String fn = Weights.factionName(menu.faction); int fw = width(fn, BOLD) + 12; boolean nf = menu.faction.isBlank(); g.fill(fx, y + 4, fx + fw, y + 18, nf ? EDGE : -9545172); g.fill(fx + 1, y + 5, fx + fw - 1, y + 17, nf ? -14999781 : -14015466); text(g, fn, BOLD, fx + 6, y + 7, nf ? DIM : ACCENT);
      String mo = Money.fmt(balance()) + " " + Money.symbol; textRight(g, mo, TITLE, x + imageWidth - 10, y + 6, MONEY); textRight(g, "Баланс", SMALL, x + imageWidth - 16 - width(mo, TITLE), y + 9, DIM); int top = y + 26, ph = imageHeight - 26;
      if (box()) {
         panel(g, x, top, 258, ph); header(g, menu.box.title.toUpperCase(java.util.Locale.ROOT), x + 8, top + 7); int used = 0; for (int s = 0; s < menu.box.grid.size(); s++) if (!menu.box.grid.get(s).isEmpty()) used += Sizes.area(menu.box.grid.get(s)); textRight(g, used + " / " + menu.box.grid.cols * menu.box.grid.rows, BOLD, x + 180, top + 7, DIM); button(g, x + 188, top + 4, 60, "Сложить", mx, my); drawGrid(g, 2, mx, my);
         panel(g, x + 262, top, 118, ph); header(g, "СНАРЯЖЕНИЕ", x + 270, top + 7); for (int i = 0; i < 7; i++) wear(g, i); for (int i = 0; i < 4; i++) drawWeapon(g, i, mx, my, sel); text(g, "Пояс", SMALL, x + 272, y + 214, DIM); text(g, "Быстрые слоты", SMALL, x + 272, y + 250, DIM); text(g, "Сумка", SMALL, x + 270, y + 287, 0xFFD2A94E); 
      } else {
         panel(g, x, top, 210, ph); header(g, "ЭКИПИРОВКА", x + 8, top + 7); g.fill(x + 8, y + 46, x + 114, y + 161, 0x38000000); InventoryScreen.renderEntityInInventoryFollowsMouse(g, x + 61, y + 155, 48, (float) (x + 61 - mx), (float) (y + 75 - my), p);
         for (int i = 0; i < 7; i++) wear(g, i); text(g, "Сумка", BOLD, x + 181, y + 117, 0xFFD2A94E); text(g, "остаётся", SMALL, x + 181, y + 131, DIM); text(g, "после", SMALL, x + 181, y + 140, DIM); text(g, "смерти", SMALL, x + 181, y + 149, DIM);
         header(g, "ОРУЖИЕ", x + 8, y + 165); for (int i = 0; i < 4; i++) drawWeapon(g, i, mx, my, sel); textCenter(g, "Пробел — повернуть · Shift — переложить", SMALL, x + 105, y + 329, DIM); header(g, "ПОЯС С АРТЕФАКТАМИ", x + 8, y + 243); textRight(g, "[" + ClientInit.beltKeyName() + "]", SMALL, x + 200, y + 244, DIM); header(g, "БЫСТРЫЕ СЛОТЫ", x + 8, y + 286);
         panel(g, x + 214, top, 166, ph); tab(g, x + 220, top + 6, "Персонаж", tab == 0); tab(g, x + 298, top + 6, "Эффекты", tab == 1); if (tab == 0) drawStats(g, p, x + 222, top + 28, top + ph - 6); else drawEffects(g, p, x + 220, top + 28, top + ph - 6);
      }
      for (int i = 0; i < 5; i++) small(g, EquipMenu.S_BELT + i, -1, null); for (int i = 0; i < 5; i++) small(g, EquipMenu.S_QUICK + i, sel, String.valueOf(i + 5)); drawGrid(g, 1, mx, my);
      panel(g, x + 384, top, imageWidth - 384, ph); header(g, "РЮКЗАК", x + 392, top + 7); double w = weight(); textRight(g, Weights.fmt(w) + " / " + Weights.fmt(cap()) + " кг", BOLD, x + 522, top + 7, w > cap() ? BAD : TXT); button(g, x + 530, top + 4, 54, "Сложить", mx, my); g.fill(x + 392, top + 21, x + 584, top + 24, -16184567); double k = Math.min(1, w / cap()); boolean slow = Carry.penalty(w, bonus()) > 0; g.fill(x + 392, top + 21, x + 392 + (int) (192 * k), top + 24, w > cap() ? BAD : slow ? ACCENT : GOOD); int fr = x + 392 + (int) (192 * Carry.free(bonus()) / cap()); g.fill(fr, top + 20, fr + 1, top + 25, TXT); drawGrid(g, 0, mx, my);
   }
   private void button(GuiGraphics g, int x, int y, int w, String s, int mx, int my) { boolean o = mx >= x && my >= y && mx < x + w && my < y + 14; g.fill(x, y, x + w, y + 14, o ? ACCENT : EDGE); g.fill(x + 1, y + 1, x + w - 1, y + 13, -15460332); textCenter(g, s, SMALL, x + w / 2, y + 4, o ? TXT : DIM); }

   // ------------------------------------------------------------------ выбор размера предметов (операторам)
   private static boolean sizing; private int eg, es, ex, ey; private ItemStack ed = ItemStack.EMPTY;
   private boolean op() { return minecraft.player.hasPermissions(2); }
   private void edit(int g, int s, ItemStack t, double x, double y) { if (t.isEmpty()) return; eg = g; es = s; ed = t.copy(); ex = (int) Math.min(x + 10, leftPos + imageWidth - 134); ey = (int) Math.min(y, topPos + imageHeight - 12 - eh()); }
   private int rows() { return Carry.wearable(ed) ? 4 : 3; }
   private int eh() { return 40 + rows() * 18; }
   private String val(int i) { int[] v = Sizes.of(ed); return i < 2 ? v[i] + "" : i == 2 ? Weights.kg(Weights.of(ed)) : "+" + Weights.fmt(Carry.bonus(ed)); }
   private void drawEdit(GuiGraphics g, int mx, int my) {
      if (!op()) return; int bx = leftPos + imageWidth - 300, by = topPos + 4; boolean on = sizing; g.fill(bx, by, bx + 62, by + 14, on ? ACCENT : EDGE); g.fill(bx + 1, by + 1, bx + 61, by + 13, on ? 0xFF3A2F17 : -15460332); textCenter(g, "Размер и вес", SMALL, bx + 31, by + 4, on ? TXT : DIM); if (!sizing) return; if (ed.isEmpty()) { textRight(g, "Нажми на предмет", SMALL, bx - 6, by + 4, ACCENT); return; }
      int[] v = Sizes.of(ed); g.pose().pushPose(); g.pose().translate(0, 0, 400); g.fill(ex, ey, ex + 128, ey + eh(), 0xFF0B0D0E); g.renderOutline(ex, ey, 128, eh(), ACCENT); String n = ed.getHoverName().getString(); while (width(n, BOLD) > 112) n = n.substring(0, n.length() - 1); text(g, n, BOLD, ex + 7, ey + 6, TXT); textRight(g, "×", BOLD, ex + 123, ey + 6, DIM);
      String[] nm = {"Ширина", "Высота", "Вес, кг", "Запас, кг"}; for (int i = 0; i < rows(); i++) { int y = ey + 22 + i * 18; text(g, nm[i], UI, ex + 7, y + 3, DIM); button(g, ex + 56, y, 16, "−", mx, my); textCenter(g, val(i), BOLD, ex + 88, y + 3, TXT); button(g, ex + 105, y, 16, "+", mx, my); }
      text(g, Sizes.isGun(ed) ? "для всех таких пушек" : "для всех таких предметов", SMALL, ex + 7, ey + eh() - 16, DIM); text(g, "Shift — ×10", SMALL, ex + 7, ey + eh() - 8, DIM); g.pose().popPose();
   }
   private boolean clickEdit(double x, double y) {
      if (!op()) return false; int bx = leftPos + imageWidth - 300, by = topPos + 4; if (x >= bx && x < bx + 62 && y >= by && y < by + 14) { sizing = !sizing; ed = ItemStack.EMPTY; click(); return true; } if (!sizing || ed.isEmpty() || x < ex || y < ey || x >= ex + 128 || y >= ey + eh()) return false;
      if (y < ey + 18 && x > ex + 112) { ed = ItemStack.EMPTY; return true; } int[] v = Sizes.of(ed).clone(); for (int i = 0; i < rows(); i++) if (y >= ey + 22 + i * 18 && y < ey + 36 + i * 18) { int d = x >= ex + 56 && x < ex + 72 ? -1 : x >= ex + 105 && x < ex + 121 ? 1 : 0; if (d == 0) return true; if (i >= 2) { double o = i == 2 ? Weights.of(ed) : Carry.bonus(ed), st = i == 3 ? 1 : o < 0.1 - 1e-6 || d < 0 && o < 0.1 + 1e-6 ? 0.01 : 0.1, nv = Math.max(0, o + d * st * (hasShiftDown() ? 10 : 1)); act(i == 2 ? EquipMenu.KG : EquipMenu.BONUS, eg, es, (int) Math.min(32000, Math.round(nv * 100)), 0); click(); return true; } { v[i] = Math.max(1, Math.min(8, v[i] + d)); act(EquipMenu.SIZE, eg, es, v[0] | v[1] << 4, 0); click(); } } return true;
   }

   private boolean gridClick(double x, double y, int b) {
      if (b == 0 && clickEdit(x, y)) return true;
      if (b > 1) return false; int g = gridAt(x, y), top = topPos + 30; ItemStack c = hand();
      if (b == 0 && y >= top && y < top + 14) { if (x >= leftPos + 530 && x < leftPos + 584) { act(EquipMenu.SORT, 0, 0, 0, 0); click(); return true; } if (box() && x >= leftPos + 188 && x < leftPos + 248) { act(EquipMenu.SORT, 2, 0, 0, 0); click(); return true; } }
      if (box() && b == 0 && x >= leftPos + 250 && x < leftPos + 260 && y > topPos + 56) { dragBar = true; bar(y); return true; }
      if (g >= 0) { Grid q = menu.grid(g); int cell = cellAt(g, x, y), s = q.at(cell);
         if (c.isEmpty()) { if (s < 0 || q.hid[s]) return true; if (sizing) { edit(g, s, q.get(s), x, y); return true; } if (hasShiftDown()) { act(EquipMenu.QUICK, g, s, 0, 0); click(); return true; } rot = q.rot[s]; held = q.get(s).copy(); pressed = b == 0; pickX = (int) x; pickY = (int) y; act(EquipMenu.CLICK, g, 0, cell, b == 1 ? 1 : 0); click(); return true; }
         place(g, x, y, c, b == 1); return true; }
      int w = weaponAt(x, y); if (sizing && w >= 0) { edit(3, EquipMenu.S_WEAPON + w, minecraft.player.getInventory().getItem(w), x, y); return true; } if (sizing && hoveredSlot != null && hoveredSlot.hasItem()) { edit(3, hoveredSlot.index, hoveredSlot.getItem(), x, y); return true; }
      if (w >= 0) { ItemStack t = minecraft.player.getInventory().getItem(w); if (c.isEmpty() && !t.isEmpty() && !hasShiftDown()) { rot = false; held = t.copy(); pressed = b == 0; pickX = (int) x; pickY = (int) y; } slotClicked(menu.slots.get(EquipMenu.S_WEAPON + w), EquipMenu.S_WEAPON + w, b, hasShiftDown() ? net.minecraft.world.inventory.ClickType.QUICK_MOVE : net.minecraft.world.inventory.ClickType.PICKUP); click(); return true; } return false;
   }
   private void place(int g, double x, double y, ItemStack t, boolean one) { act(EquipMenu.CLICK, g, anchor(g, x, y, t), cellAt(g, x, y), (one ? 1 : 0) | (rot ? 2 : 0)); click(); }
   private void bar(double y) { int n = Math.max(0, menu.box.grid.rows - BOX_ROWS); scroll = (int) Math.max(0, Math.min(n, Math.round((y - topPos - 58 - 20) / (BOX_ROWS * C - 40) * n))); }
   @Override public boolean mouseDragged(double x, double y, int b, double dx, double dy) { if (dragBar) { bar(y); return true; } if (pressed || gridAt(x, y) >= 0) return true; return super.mouseDragged(x, y, b, dx, dy); }
   @Override public boolean mouseReleased(double x, double y, int b) {
      if (dragBar) { dragBar = false; return true; }
      if (pressed && b == 0) { pressed = false; if (Math.hypot(x - pickX, y - pickY) > 7) { int g = gridAt(x, y), w = weaponAt(x, y); if (g >= 0) place(g, x, y, held, false); else if (w >= 0) { slotClicked(menu.slots.get(EquipMenu.S_WEAPON + w), EquipMenu.S_WEAPON + w, 0, net.minecraft.world.inventory.ClickType.PICKUP); } else if (hoveredSlot != null) slotClicked(hoveredSlot, hoveredSlot.index, 0, net.minecraft.world.inventory.ClickType.PICKUP); else if (hasClickedOutside(x, y, leftPos, topPos, b)) slotClicked(null, -999, 0, net.minecraft.world.inventory.ClickType.PICKUP); } return true; }
      if (gridAt(x, y) >= 0 || weaponAt(x, y) >= 0) { isQuickCrafting = false; return true; } return super.mouseReleased(x, y, b);
   }
   @Override public boolean keyPressed(int k, int sc, int m) {
      double x = minecraft.mouseHandler.xpos() * width / minecraft.getWindow().getScreenWidth(), y = minecraft.mouseHandler.ypos() * height / minecraft.getWindow().getScreenHeight(); int g = gridAt(x, y), s = g < 0 ? -1 : menu.grid(g).at(cellAt(g, x, y)); boolean e = hand().isEmpty();
      if (k == 32) { if (!e) { if (!Grid.square(hand())) { rot = !rot; click(); } } else if (s >= 0) { act(EquipMenu.TURN, g, s, 0, 0); click(); } return true; }
      if (s >= 0 && e) { if (minecraft.options.keyDrop.matches(k, sc)) { act(EquipMenu.DROP, g, s, 0, hasControlDown() ? 0 : 1); return true; } for (int i = 0; i < 9; i++) if (minecraft.options.keyHotbarSlots[i].matches(k, sc)) { act(EquipMenu.HOTBAR, g, s, i, 0); click(); return true; } }
      int w = weaponAt(x, y); if (w >= 0 && e && minecraft.options.keyDrop.matches(k, sc)) { slotClicked(menu.slots.get(EquipMenu.S_WEAPON + w), EquipMenu.S_WEAPON + w, 1, net.minecraft.world.inventory.ClickType.THROW); return true; } return super.keyPressed(k, sc, m);
   }

   private void tab(GuiGraphics var1, int var2, int var3, String var4, boolean var5) {
      byte var6 = 74;
      byte var7 = 16;
      var1.fill(var2, var3, var2 + var6, var3 + var7, var5 ? -2971314 : -13485776);
      var1.fill(var2 + 1, var3 + 1, var2 + var6 - 1, var3 + var7 - (var5 ? 0 : 1), var5 ? -14014951 : -15460332);
      this.textCenter(var1, var4, BOLD, var2 + var6 / 2, var3 + 4, var5 ? -2971314 : -7498874);
   }

   private int stat(GuiGraphics var1, int var2, int var3, String var4, String var5, int var6) {
      this.text(var1, var4, UI, var2, var3, -7498874);
      this.textRight(var1, var5, BOLD, var2 + 166 - 16, var3, var6);
      var1.fill(var2, var3 + 11, var2 + 166 - 16, var3 + 12, 587202559);
      return var3 + 16;
   }

   private void section(GuiGraphics var1, String var2, int var3, int var4) {
      this.text(var1, var2.toUpperCase(), SMALL, var3, var4, -2971314);
   }

   private void drawStats(GuiGraphics var1, Player var2, int var3, int var4, int var5) {
      short var6 = 150;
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
         var2.getHealth() < var2.getMaxHealth() * 0.35F ? -2532276 : -7944334
      );
      var7 = this.stat(var1, var3, var7, "Сытость", var2.getFoodData().getFoodLevel() + " / 20", var2.getFoodData().getFoodLevel() < 7 ? -2532276 : -1908012);
      double var8 = var2.getAttributeValue(Attributes.MOVEMENT_SPEED) / 0.1 * 100.0;
      var7 = this.stat(var1, var3, var7, "Скорость", Math.round(var8) + "%", var8 < 99.5 ? -2532276 : (var8 > 100.5 ? -7944334 : -1908012));
      double var10 = this.weight();
      double bn = bonus(), var12 = Carry.penalty(var10, bn);
      var7 = this.stat(var1, var3, var7, "Груз", Weights.fmt(var10) + " / " + Weights.fmt(cap()) + " кг", var10 > cap() ? -2532276 : -1908012);
      var7 = this.stat(var1, var3, var7, "Не мешает до", Weights.fmt(Carry.free(bn)) + " кг", -1908012);
      if (bn > 0) var7 = this.stat(var1, var3, var7, "Запас от снаряжения", "+" + Weights.fmt(bn) + " кг", -7944334);
      var7 = this.stat(var1, var3, var7, "Груз замедляет", var12 > 0.0 ? "-" + Math.round(var12 * 100.0) + "%" : "нет", var10 > cap() ? -2532276 : var12 > 0.0 ? 0xFFD2A94E : -7944334);
      if (var10 > cap()) var7 = this.stat(var1, var3, var7, "Перегруз", "бег невозможен", -2532276);
      var7 += 6;
      ItemStack ves = menu.extra.getItem(Extra.VEST);
      if (ves.getItem() instanceof Sized vz) { this.section(var1, "Броник", var3, var7); var7 += 12; for (String[] q : vz.info(ves)) var7 = this.stat(var1, var3, var7, q[0], q[1], q.length > 2 ? -2532276 : -1908012); var7 += 6; }
      for (int gi = -1; gi < 2; gi++) { ItemStack q = menu.extra.getItem(gi < 0 ? Extra.RIG : Extra.HELMET + gi); if (q.getItem() instanceof Sized z) { this.section(var1, gi < 0 ? "Разгрузка" : gi == 0 ? "Шлем" : "Маска", var3, var7); var7 += 12; for (String[] w : z.info(q)) var7 = this.stat(var1, var3, var7, w[0], w[1], w.length > 2 ? -2532276 : -1908012); var7 += 6; } }
      ItemStack var14 = var2.getInventory().getArmor(2);
      this.section(var1, "Костюм", var3, var7);
      var7 += 12;
      if (var14.isEmpty()) {
         this.text(var1, "Костюм не надет", UI, var3, var7, -7498874);
         var7 += 14;
      } else {
         String var15 = var14.getHoverName().getString();
         if (this.width(var15, BOLD) > var6) {
            while (var15.length() > 1 && this.width(var15 + "…", BOLD) > var6) {
               var15 = var15.substring(0, var15.length() - 1);
            }

            var15 = var15 + "…";
         }

         this.text(var1, var15, BOLD, var3, var7, -2971314);
         var7 += 13;
         List<SuitInfo.Line> var16 = SuitInfo.lines(var14);
         if (var16.isEmpty()) {
            if (var14.getItem() instanceof ArmorItem var30) {
               var7 = this.stat(var1, var3, var7, "Броня", String.valueOf(var30.getDefense()), -1908012);
               var7 = this.stat(var1, var3, var7, "Прочность брони", Weights.fmt((double)var30.getToughness()), -1908012);
            }
         } else {
            for (SuitInfo.Line var18 : var16) {
               var7 = this.stat(var1, var3, var7, var18.label(), var18.value(), var18.positive() ? -7944334 : -2532276);
            }
         }

         if (var14.isDamageableItem()) {
            int var31 = var14.getMaxDamage();
            int var33 = var31 - var14.getDamageValue();
            var7 = this.stat(
               var1, var3, var7, "Состояние костюма", Math.round((double)var33 * 100.0 / (double)var31) + "%", var33 < var31 / 4 ? -2532276 : -1908012
            );
         }
      }

      var1.disableScissor();
      this.scrollbar(var1, var3 + var6 + 4, var4, var5, var7 + this.effScroll - var4);
   }

   private void scrollbar(GuiGraphics var1, int var2, int var3, int var4, int var5) {
      this.effContent = var5;
      int var6 = var4 - var3;
      if (this.effScroll > Math.max(0, var5 - var6)) {
         this.effScroll = Math.max(0, var5 - var6);
      }

      if (var5 > var6) {
         int var7 = Math.max(12, var6 * var6 / var5);
         int var8 = var3 + (var6 - var7) * this.effScroll / Math.max(1, var5 - var6);
         var1.fill(var2, var3, var2 + 2, var4, 822083583);
         var1.fill(var2, var8, var2 + 2, var8 + var7, -2971314);
      }
   }

   private void drawEffects(GuiGraphics var1, Player var2, int var3, int var4, int var5) {
      Collection<MobEffectInstance> var6 = var2.getActiveEffects();
      if (var6.isEmpty()) {
         this.text(var1, "Нет активных эффектов", UI, var3 + 2, var4 + 2, -7498874);
         this.effContent = 0;
      } else {
         short var7 = 154;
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
            var1.fill(var3, var8, var3 + var7, var8 + var27, 1207959552);
            var1.fill(var3, var8, var3 + 2, var8 + var27, var11.isBeneficial() ? -7944334 : -2532276);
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

            this.text(var1, var16, BOLD, var3 + 27, var8 + 4, var11.isBeneficial() ? -7944334 : -2532276);
            String var18 = var10.isInfiniteDuration() ? "∞" : MobEffectUtil.formatDuration(var10, 1.0F).getString();
            this.text(var1, "Осталось: " + var18, SMALL, var3 + 27, var8 + 15, -7498874);
            int var19 = var8 + 26;

            for (String var21 : var12) {
               for (FormattedCharSequence var23 : this.font.split(t("• " + var21, SMALL), var7 - 10)) {
                  var1.drawString(this.font, var23, var3 + 6, var19, -1908012, false);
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
            var1.fill(var3 + var7 + 2, var26, var3 + var7 + 4, var26 + var25, -2971314);
         }
      }
   }

   private static String roman(int var0) {
      String[] var1 = new String[]{"", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"};
      return var0 >= 0 && var0 < var1.length ? var1[var0] : String.valueOf(var0);
   }

   public boolean mouseScrolled(double var1, double var3, double var5) {
      if (box()) { scroll = (int) Math.max(0, Math.min(Math.max(0, menu.box.grid.rows - BOX_ROWS), scroll - Math.signum(var5) * 2)); return true; }
      if (var1 >= (double)(this.leftPos + 214) && var1 < (double)(this.leftPos + 214 + 166)) {
         int var7 = this.imageHeight - 26 - 34;
         this.effScroll = (int)Math.max(0.0, Math.min((double)Math.max(0, this.effContent - var7), (double)this.effScroll - var5 * 18.0));
         return true;
      } else {
         return super.mouseScrolled(var1, var3, var5);
      }
   }

   public boolean mouseClicked(double var1, double var3, int var5) {
      if (gridClick(var1, var3, var5)) return true;
      if (var5 == 0 && !box()) {
         int var6 = this.leftPos + 214 + 6;
         int var7 = this.topPos + 26 + 6;
         if (var3 >= (double)var7 && var3 < (double)(var7 + 16)) {
            if (var1 >= (double)var6 && var1 < (double)(var6 + 74)) {
               this.tab = 0;
               this.effScroll = 0;
               return true;
            }

            if (var1 >= (double)(var6 + 78) && var1 < (double)(var6 + 152)) {
               this.tab = 1;
               this.effScroll = 0;
               return true;
            }
         }
      }

      return super.mouseClicked(var1, var3, var5);
   }

   protected boolean hasClickedOutside(double var1, double var3, int var5, int var6, int var7) {
      return var1 < (double)(var5 - 5)
         || var3 < (double)(var6 - 5)
         || var1 >= (double)(var5 + this.imageWidth + 5)
         || var3 >= (double)(var6 + this.imageHeight + 5);
   }
}
