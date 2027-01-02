package ru.tvink.stalbase.client;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import ru.stalker.stalinv.*;
import ru.tvink.stalbase.Net;

/** Общий вид окон базы — как у рейдов и бартера: те же шрифты и краски. */
abstract class Kit extends Screen {
    static final int PANEL = 0xF2141819, LINE = 0xFF2B3133, AMBER = 0xFFD9A441, GREEN = 0xFF7DBE6A, RED = 0xFFCF5A43, TXT = 0xFFE4E1D6, DIM = 0xFF8B8F88;
    static final ResourceLocation UI = new ResourceLocation("stalraid", "ui"), BOLD = new ResourceLocation("stalraid", "bold"), BIG = new ResourceLocation("stalraid", "big");
    record Hit(int x, int y, int w, int h, Runnable run) { boolean in(double a, double b) { return a >= x && b >= y && a < x + w && b < y + h; } }
    final List<Hit> hits = new ArrayList<>(); int mx, my, scroll, max; ItemStack tip = ItemStack.EMPTY; String msg = ""; boolean good; long at; String id, say = "";
    Kit(String t) { super(Component.literal(t)); }
    @Override public boolean isPauseScreen() { return false; }
    static Font font() { return Minecraft.getInstance().font; } static Component t(String s, ResourceLocation f) { return Component.literal(s).withStyle(Style.EMPTY.withFont(f)); } static int w(String s, ResourceLocation f) { return font().width(t(s, f)); }
    static void text(GuiGraphics g, String s, int x, int y, int c, ResourceLocation f) { g.drawString(font(), t(s, f), x, y, c, false); } static void mid(GuiGraphics g, String s, int x, int y, int c, ResourceLocation f) { text(g, s, x - w(s, f) / 2, y, c, f); }
    static int wrap(GuiGraphics g, String s, int x, int y, int w, int c) { for (var l : font().split(t(s, UI), w)) { g.drawString(font(), l, x, y, c, false); y += 11; } return y; }
    static void box(GuiGraphics g, int x, int y, int w, int h, int f, int l) { g.fill(x, y, x + w, y + h, f); if (l != 0) g.renderOutline(x, y, w, h, l); }
    boolean over(int x, int y, int w, int h) { return mx >= x && my >= y && mx < x + w && my < y + h; }
    void btn(GuiGraphics g, int x, int y, int w, int h, String s, boolean on, int col, Runnable r) { boolean o = r != null && over(x, y, w, h); box(g, x, y, w, h, on ? col & 0xFFFFFF | 0x38000000 : o ? 0xFF232A2C : 0xFF1A1F21, on || o ? col : LINE); mid(g, s, x + w / 2, y + (h - 8) / 2, r == null ? 0xFF5B605C : TXT, UI); if (r != null) hits.add(new Hit(x, y, w, h, r)); }
    static String fmt(long v) { return Money.fmt(v).replace("₽", "").trim() + " руб."; }
    static void send(String a, String id, java.util.function.Consumer<CompoundTag> f) { CompoundTag t = new CompoundTag(); t.putString("id", id); if (f != null) f.accept(t); Net.send(a, t); }
    /** предмет в рамке, в настоящих пропорциях */
    static void item(GuiGraphics g, ItemStack t, int x, int y, int W, int H) { int[] v = Sizes.of(t); float c = Math.min(Math.min((W - 4f) / v[0], (H - 4f) / v[1]), 26); int iw = Math.round(v[0] * c), ih = Math.round(v[1] * c); Art.item(g, t, x + (W - iw) / 2, y + (H - ih) / 2, iw, ih, false); }
    /** живой портрет: тот самый человек, который стоит перед игроком, по пояс */
    void face(GuiGraphics g, int x, int y, int W, int H) {
        g.fillGradient(x, y, x + W, y + H, 0xFF23282A, 0xFF0E1112); g.renderOutline(x, y, W, H, LINE); if (Look.entity(id) instanceof LivingEntity e) { g.enableScissor(x + 1, y + 1, x + W - 1, y + H - 1); int sc = (int) (H * .78f); try { InventoryScreen.renderEntityInInventoryFollowsMouse(g, x + W / 2, y + H + (int) (sc * .88f), sc, x + W / 2f - mx, y + H * .35f - my, e); } catch (RuntimeException ignored) { } g.disableScissor(); }
    }
    void note(String s, boolean ok) { msg = s; good = ok; at = System.currentTimeMillis(); }
    void toast(GuiGraphics g, int cx, int y) { if (System.currentTimeMillis() - at > 3500 || msg.isEmpty()) return; int w = w(msg, BOLD) + 20; g.pose().pushPose(); g.pose().translate(0, 0, 300); box(g, cx - w / 2, y, w, 18, 0xF00B0D0E, good ? GREEN : RED); mid(g, msg, cx, y + 5, TXT, BOLD); g.pose().popPose(); }
    @Override public boolean mouseClicked(double x, double y, int b) { if (b == 0) for (int i = hits.size() - 1; i >= 0; i--) if (hits.get(i).in(x, y)) { minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK.value(), 1.3f, .35f)); hits.get(i).run.run(); return true; } return super.mouseClicked(x, y, b); }
    @Override public boolean mouseScrolled(double x, double y, double d) { scroll = Math.max(0, Math.min(max, scroll - (int) (d * 30))); return true; }
    @Override public boolean keyPressed(int k, int s, int m) { if (minecraft.options.keyInventory.matches(k, s)) { onClose(); return true; } return super.keyPressed(k, s, m); }
}
