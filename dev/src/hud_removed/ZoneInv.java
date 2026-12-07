package ru.tvink.stalhud;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.event.ScreenEvent;

import java.lang.reflect.Field;

/** Инвентарь сталкера: ржавая рамка, персонаж, броня, показатели, сетка вещей, пояс артефактов. */
public class ZoneInv extends AbstractContainerScreen<InventoryMenu> {
    static final ResourceLocation BG = new ResourceLocation("stalhud", "textures/gui/inventory.png");
    final Player player;
    int[][] orig;

    public ZoneInv(Player p) {
        super(p.inventoryMenu, p.getInventory(), Component.literal("ИНВЕНТАРЬ СТАЛКЕРА"));
        player = p; imageWidth = 300; imageHeight = 206;
    }

    static void opening(ScreenEvent.Opening e) {
        Minecraft mc = Minecraft.getInstance();
        if (Hud.enabled && e.getNewScreen() != null && e.getNewScreen().getClass() == InventoryScreen.class && mc.player != null && !mc.player.isCreative())
            e.setNewScreen(new ZoneInv(mc.player));
    }

    static Field FX, FY;
    static void setPos(Slot s, int x, int y) {
        try {
            if (FX == null) {
                FX = find("f_40220_", "x"); FY = find("f_40221_", "y");
            }
            FX.setInt(s, x); FY.setInt(s, y);
        } catch (Throwable ignored) {}
    }
    static Field find(String srg, String moj) throws NoSuchFieldException {
        Field f;
        try { f = Slot.class.getDeclaredField(srg); } catch (NoSuchFieldException e) { f = Slot.class.getDeclaredField(moj); }
        f.setAccessible(true); return f;
    }

    @Override protected void init() {
        super.init();
        if (orig == null) {
            orig = new int[menu.slots.size()][];
            for (int i = 0; i < menu.slots.size(); i++) orig[i] = new int[]{menu.slots.get(i).x, menu.slots.get(i).y};
        }
        for (int i = 0; i < menu.slots.size(); i++) {
            Slot s = menu.slots.get(i);
            if (i <= 4) setPos(s, -10000, -10000);                       // крафт 2x2 прячем
            else if (i <= 8) setPos(s, 97, 35 + (i - 5) * 19);           // броня
            else if (i <= 35) { int k = i - 9; setPos(s, 131 + (k % 9) * 18, 37 + (k / 9) * 18); }
            else if (i <= 44) setPos(s, 131 + (i - 36) * 18, 97);       // хотбар
            else setPos(s, 97, 113);                                     // вторая рука
        }
        addRenderableWidget(Button.builder(Component.literal("Пояс артефактов"), b -> openBelt())
                .bounds(leftPos + 196, topPos + 174, 90, 18).build());
    }

    @Override public void removed() {
        if (orig != null) for (int i = 0; i < orig.length && i < menu.slots.size(); i++) setPos(menu.slots.get(i), orig[i][0], orig[i][1]);
        super.removed();
    }

    static void openBelt() {
        try {
            Class<?> net = Class.forName("ru.tvink.stalarts.Net");
            Object ch = net.getField("CH").get(null);
            Object pkt = Class.forName("ru.tvink.stalarts.Net$OpenBeltPkt").getConstructor().newInstance();
            ch.getClass().getMethod("sendToServer", Object.class).invoke(ch, pkt);
        } catch (Throwable ignored) {}
    }

    @Override public void render(GuiGraphics g, int mx, int my, float pt) {
        renderBackground(g);
        super.render(g, mx, my, pt);
        renderTooltip(g, mx, my);
    }

    @Override protected void renderBg(GuiGraphics g, float pt, int mx, int my) {
        int x = leftPos, y = topPos;
        g.blit(BG, x, y, imageWidth, imageHeight, 0, 0, 600, 412, 600, 412);
        for (int i = 5; i < menu.slots.size(); i++) {
            Slot s = menu.slots.get(i);
            slotBox(g, x + s.x - 1, y + s.y - 1);
        }
        // фигура сталкера
        InventoryScreen.renderEntityInInventoryFollowsMouse(g, x + 48, y + 118, 38, x + 48 - mx, y + 60 - my, player);
        // показатели
        int sy = y + 136;
        stat(g, x + 12, sy, 0xFF8A2A22, "HP", fmt(player.getHealth() * 5) + "/" + fmt(player.getMaxHealth() * 5)); sy += 12;
        stat(g, x + 12, sy, 0xFF8C7A2A, "Броня", String.valueOf(player.getArmorValue())); sy += 12;
        float[] v = Hud.arr("val");
        stat(g, x + 12, sy, 0xFF3E7A2A, "Рад", v == null ? "0.0" : String.format("%.1f", v[0])); sy += 12;
        float th = Hud.thirst();
        stat(g, x + 12, sy, 0xFF2A5A8A, "Жажда", th < 0 ? "—" : String.valueOf(Math.round(th * 100))); sy += 12;
        stat(g, x + 12, sy, 0xFF8A5A22, "Голод", String.valueOf(player.getFoodData().getFoodLevel() * 5));
        // пояс артефактов (только показ)
        var belt = Hud.belt();
        int bx = x + 131, by = y + 138;
        g.drawString(font, "Пояс:", bx, by - 12, 0xFFD8CCA8, true);
        for (int i = 0; i < 6; i++) {
            slotBox(g, bx + i * 20 - 1, by - 1);
            if (belt != null && i < belt.size()) { ItemStack st = belt.get(i); if (!st.isEmpty()) g.renderItem(st, bx + i * 20, by); }
        }
    }

    static String fmt(float f) { return String.valueOf(Math.round(f)); }

    void slotBox(GuiGraphics g, int x, int y) {
        g.fill(x, y, x + 18, y + 18, 0xFF2A2925);
        g.fill(x, y, x + 18, y + 1, 0xFF141412); g.fill(x, y, x + 1, y + 18, 0xFF141412);
        g.fill(x, y + 17, x + 18, y + 18, 0xFF5A564C); g.fill(x + 17, y, x + 18, y + 18, 0xFF5A564C);
    }

    void stat(GuiGraphics g, int x, int y, int col, String name, String val) {
        g.fill(x, y, x + 104, y + 11, 0xC0201F1C);
        g.fill(x, y, x + 46, y + 11, col);
        g.fill(x, y, x + 46, y + 1, 0x40FFFFFF);
        g.drawString(font, name, x + 3, y + 2, 0xFFF0E8D0, true);
        g.drawString(font, val, x + 102 - font.width(val), y + 2, 0xFFF0E8D0, true);
    }

    @Override protected void renderLabels(GuiGraphics g, int mx, int my) {
        var pose = g.pose();
        pose.pushPose();
        float k = 1.4f;
        pose.scale(k, k, 1);
        String t = title.getString();
        g.drawString(font, t, (int) ((imageWidth / 2f) / k - font.width(t) / 2f), (int) (11 / k), 0xFFE8DCB8, true);
        pose.popPose();
        g.drawString(font, "Снаряжение", 12, 33, 0xFFB8AC88, false);
        g.drawString(font, "Рюкзак", 131, 27 - 0, 0xFFB8AC88, false);
    }
}
