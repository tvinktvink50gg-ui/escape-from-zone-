package ru.tvink.stalrefit;

import com.mojang.blaze3d.platform.Lighting;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.tacz.guns.api.TimelessAPI;
import com.tacz.guns.api.item.IAttachment;
import com.tacz.guns.api.item.IGun;
import com.tacz.guns.api.item.attachment.AttachmentType;
import com.tacz.guns.client.gui.GunRefitScreen;
import com.tacz.guns.client.model.BedrockGunModel;
import com.tacz.guns.client.model.bedrock.BedrockPart;
import com.tacz.guns.client.resource.GunDisplayInstance;
import com.tacz.guns.network.NetworkHandler;
import com.tacz.guns.network.message.ClientMessageRefitGun;
import com.tacz.guns.network.message.ClientMessageUnloadAttachment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix4f;
import org.joml.Vector4f;

import java.util.*;

public class RefitScreen extends Screen {
    static final AttachmentType[] TYPES = {AttachmentType.SCOPE, AttachmentType.MUZZLE, AttachmentType.LASER, AttachmentType.GRIP, AttachmentType.STOCK, AttachmentType.EXTENDED_MAG};
    static final Map<AttachmentType, String> NAME = Map.of(AttachmentType.SCOPE, "Прицел", AttachmentType.MUZZLE, "Дульное",
        AttachmentType.LASER, "ЛЦУ / фонарь", AttachmentType.GRIP, "Рукоятка", AttachmentType.STOCK, "Приклад", AttachmentType.EXTENDED_MAG, "Магазин");
    static final Map<AttachmentType, String[]> BONE = Map.of(AttachmentType.SCOPE, new String[]{"scope_pos"}, AttachmentType.MUZZLE, new String[]{"muzzle_pos"},
        AttachmentType.LASER, new String[]{"laser_pos"}, AttachmentType.GRIP, new String[]{"grip_pos"}, AttachmentType.STOCK, new String[]{"stock_pos", "stock_default"},
        AttachmentType.EXTENDED_MAG, new String[]{"extended_mag_pos", "mag_extended_pos", "magazine", "mag_standard"});

    static final String[] SHELLS = {"shell_port", "mag_and_bullet"};
    static final String[] RAIL = {"rail_pos", "stock_pos"};
    static String name(ItemStack gun, AttachmentType t) { return Rail.slot(gun, t) ? "Планка" : Lamp.ours(gun) && t == AttachmentType.EXTENDED_MAG ? "Фонарь" : Lamp.ours(gun) && t == AttachmentType.LASER ? "ЛЦУ" : NAME.get(t); }

    float yaw = 0, pitch = 0, zoom = 1, panX = 0, panY = 0;
    boolean dragging, panning; double lastX, lastY;
    AttachmentType selected;
    final Map<AttachmentType, float[]> marks = new EnumMap<>(AttachmentType.class);
    final Map<AttachmentType, int[]> boxes = new EnumMap<>(AttachmentType.class);
    static final int BOX = 44;
    final List<int[]> rows = new ArrayList<>();            // строки списка: {слот инвентаря или -1 «снять», x, y, w, h}
    float fitScale = -1, cx0, cy0, cz0;

    public RefitScreen() { super(Component.literal("Модификация оружия")); }

    ItemStack gun() { return Minecraft.getInstance().player.getMainHandItem(); }
    int gunSlot() { return Minecraft.getInstance().player.getInventory().selected; }

    @Override public boolean isPauseScreen() { return false; }

    @Override
    public void render(GuiGraphics g, int mx, int my, float pt) {
        g.fillGradient(0, 0, width, height, 0xF2101214, 0xFA050607);
        ItemStack gun = gun(); IGun ig = IGun.getIGunOrNull(gun);
        if (ig == null) { onClose(); return; }
        Optional<GunDisplayInstance> disp = TimelessAPI.getGunDisplay(gun);
        marks.clear();
        if (disp.isPresent() && disp.get().getGunModel() != null) {
            BedrockGunModel model = disp.get().getGunModel();
            if (fitScale < 0) fit(model);
            PoseStack ps = g.pose(); ps.pushPose();
            base(ps);
            MultiBufferSource.BufferSource buf = Minecraft.getInstance().renderBuffers().bufferSource();
            RenderSystem.enableDepthTest(); RenderSystem.setShaderLights(new org.joml.Vector3f(-0.45f, 0.8f, -0.6f).normalize(), new org.joml.Vector3f(0.5f, 0.35f, -0.8f).normalize());   // свет спереди и сверху; у пушек пака одна сторона граней — наружная (guns/tools/backs.py)
            RenderType rt = RenderType.entityCutout(disp.get().getModelTexture());
            boolean tube = model.getNode("shell_port") != null;                       // ружья: патроны для перезарядки видны только в анимации, здесь они висели бы в воздухе
            if (tube) for (String n : SHELLS) { BedrockPart p = model.getNode(n); if (p != null) p.xScale = p.yScale = p.zScale = 0; }
            model.render(ps, gun, ItemDisplayContext.FIXED, rt, LightTexture.FULL_BRIGHT, OverlayTexture.NO_OVERLAY, buf);
            buf.endBatch();
            if (tube) for (String n : SHELLS) { BedrockPart p = model.getNode(n); if (p != null) p.xScale = p.yScale = p.zScale = 1; }
            for (AttachmentType t : TYPES) {
                if (!ig.allowAttachmentType(gun, t)) continue;
                BedrockPart p = null; for (String n : Rail.slot(gun, t) ? RAIL : BONE.get(t)) { p = model.getNode(n); if (p != null) break; }
                if (p == null) continue;
                float[] s = project(ps, p); if (s != null) marks.put(t, s);
            }
            ps.popPose();
            Lighting.setupForFlatItems();
        }
        RenderSystem.disableDepthTest();
        // рамки мест для обвеса (как в Таркове): сверху и снизу от пушки, от рамки — линия к месту установки
        boxes.clear();
        List<AttachmentType> top = new ArrayList<>(), bot = new ArrayList<>();
        for (AttachmentType t : marks.keySet()) (marks.get(t)[1] < height / 2f + panY ? top : bot).add(t);
        layout(top, 46); layout(bot, height - 46 - BOX - 14);
        for (Map.Entry<AttachmentType, int[]> e : boxes.entrySet()) {
            AttachmentType t = e.getKey(); int[] r = e.getValue(); float[] m = marks.get(t);
            boolean hov = mx >= r[0] && mx < r[0] + BOX && my >= r[1] && my < r[1] + BOX;
            int frame = t == selected ? 0xFFFFD040 : hov ? 0xFFFFFFFF : 0xFFA8ACB0;
            int ex = r[0] + BOX / 2, ey = r[1] < m[1] ? r[1] + BOX : r[1];
            line(g, ex, ey, (int) m[0], (int) m[1], frame & 0xC0FFFFFF);
            g.fill((int) m[0] - 2, (int) m[1] - 2, (int) m[0] + 2, (int) m[1] + 2, frame);
            g.fill(r[0], r[1], r[0] + BOX, r[1] + BOX, frame);
            g.fill(r[0] + 1, r[1] + 1, r[0] + BOX - 1, r[1] + BOX - 1, 0xE0202326);
            ItemStack at = ig.getAttachment(gun, t);
            if (!at.isEmpty()) { PoseStack ps2 = g.pose(); ps2.pushPose(); ps2.translate(r[0] + BOX / 2f - 16, r[1] + BOX / 2f - 16, 0); ps2.scale(2, 2, 1); g.renderItem(at, 0, 0); ps2.popPose(); }
            else g.drawCenteredString(font, "+", r[0] + BOX / 2, r[1] + BOX / 2 - 4, 0xFF70757A);
            String nm = font.plainSubstrByWidth(name(gun, t), BOX + 30);
            int nw = font.width(nm) / 2 + 2; g.fill(r[0] + BOX / 2 - nw, r[1] + BOX + 1, r[0] + BOX / 2 + nw, r[1] + BOX + 13, 0xD0101214); g.drawCenteredString(font, nm, r[0] + BOX / 2, r[1] + BOX + 3, frame);
        }
        if (marks.isEmpty()) g.drawCenteredString(font, "У этой пушки нет мест для обвеса", width / 2, 40, 0xFFB0B0B0);
        // список деталей для выбранного места
        rows.clear();
        if (selected != null && marks.containsKey(selected)) {
            int px = width - 170, py = 30, w = 160;
            g.fill(px - 4, py - 4, px + w + 4, height - 30, 0xC0000000);
            g.drawString(font, name(gun, selected), px, py, 0xFFFFD040, false); py += 14;
            ItemStack cur = ig.getAttachment(gun, selected);
            if (!cur.isEmpty()) { row(g, px, py, w, -1, ItemStack.EMPTY, "Снять: " + cur.getHoverName().getString(), mx, my); py += 22; }
            Inventory inv = Minecraft.getInstance().player.getInventory(); int found = 0;
            for (int i = 0; i < inv.getContainerSize() && py < height - 50; i++) {
                ItemStack st = inv.getItem(i); IAttachment ia = IAttachment.getIAttachmentOrNull(st);
                if (ia == null || ia.getType(st) != selected || !ig.allowAttachment(gun, st)) continue;
                row(g, px, py, w, i, st, st.getHoverName().getString(), mx, my); py += 22; found++;
            }
            if (Rail.missing(gun, selected)) for (String l : new String[]{"Прицел ставится на планку.", "Сначала поставь её: «Планка»."}) { g.drawString(font, l, px, py + 4, 0xFFE0B060, false); py += 11; }
            else if (found == 0) g.drawString(font, "В инвентаре нет подходящих", px, py + 4, 0xFF909090, false);
        }
        g.drawString(font, gun.getHoverName().getString(), 12, 12, 0xFFFFFFFF, false);
        g.drawString(font, "ЛКМ — вращать, колесо — приблизить, клик по рамке — обвес, R — сброс вида, Tab — стандартный экран", 12, height - 14, 0xFF9AA0A6, false);
        super.render(g, mx, my, pt);
    }

    /** рамки одного ряда: по x метки, без наложений, в пределах экрана (справа — место под список) */
    void layout(List<AttachmentType> ts, int y) {
        ts.sort(Comparator.comparingDouble(t -> marks.get(t)[0]));
        int right = (selected != null ? width - 180 : width - 10) - BOX, gap = BOX + 22, prev = -10000;
        List<int[]> rs = new ArrayList<>();
        for (AttachmentType t : ts) { int x = Math.max(10, Math.max(prev + gap, (int) marks.get(t)[0] - BOX / 2)); rs.add(new int[]{x, y}); prev = x; }
        for (int i = rs.size() - 1; i >= 0; i--) {                     // не вылезать вправо — сдвинуть ряд влево
            int lim = right - (rs.size() - 1 - i) * gap; if (rs.get(i)[0] > lim) rs.get(i)[0] = lim;
        }
        for (int i = 0; i < ts.size(); i++) boxes.put(ts.get(i), rs.get(i));
    }

    static void line(GuiGraphics g, int x0, int y0, int x1, int y1, int col) {
        int n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
        for (int i = 0; i <= n; i++) { int x = x0 + (x1 - x0) * i / Math.max(1, n), y = y0 + (y1 - y0) * i / Math.max(1, n); g.fill(x, y, x + 1, y + 1, col); }
    }

    void row(GuiGraphics g, int x, int y, int w, int slot, ItemStack st, String text, int mx, int my) {
        boolean hov = mx >= x && mx < x + w && my >= y && my < y + 20;
        g.fill(x, y, x + w, y + 20, hov ? 0xFF3A4048 : 0xFF22262B);
        if (!st.isEmpty()) g.renderItem(st, x + 2, y + 2);
        String s = font.plainSubstrByWidth(text, w - 24); g.drawString(font, s, x + 22, y + 6, slot < 0 ? 0xFFFF8080 : 0xFFE0E0E0, false);
        rows.add(new int[]{slot, x, y, w, 20});
    }

    /** вписать пушку: по крайним точкам дула и приклада */
    void fit(BedrockGunModel m) {
        float[] a = local(m, "muzzle_pos"), b = local(m, "stock_pos");
        if (b == null) b = local(m, "stock_default");
        if (a == null || b == null) { fitScale = 6; cx0 = 0; cy0 = 0.4f; cz0 = 0; return; }
        float len = Math.max(0.3f, Math.abs(a[2] - b[2]));
        fitScale = 0.48f * width / len; cx0 = (a[0] + b[0]) / 2; cy0 = (a[1] + b[1]) / 2; cz0 = (a[2] + b[2]) / 2;
    }

    float[] local(BedrockGunModel m, String n) {
        BedrockPart p = m.getNode(n); if (p == null) return null;
        PoseStack ps = new PoseStack(); chain(ps, p);
        Vector4f v = new Vector4f(0, 0, 0, 1).mul(ps.last().pose()); return new float[]{v.x, v.y, v.z};
    }

    static void chain(PoseStack ps, BedrockPart p) {
        Deque<BedrockPart> path = new ArrayDeque<>(); for (BedrockPart q = p; q != null; q = q.getParent()) path.push(q);
        for (BedrockPart q : path) q.translateAndRotateAndScale(ps);
    }

    void base(PoseStack ps) {
        ps.translate(width / 2f + panX, height / 2f + panY, 400);
        float s = fitScale * zoom; Fix.scale(ps, s, -s, s);       // не ps.scale: портит нормали
        ps.mulPose(Axis.ZP.rotationDegrees(180));                 // модель TACZ «вверх ногами» относительно экрана
        ps.mulPose(Axis.XP.rotationDegrees(-pitch)); ps.mulPose(Axis.YP.rotationDegrees(-90 - yaw));
        ps.translate(-cx0, -cy0, -cz0);
    }

    float[] project(PoseStack base, BedrockPart p) {
        base.pushPose(); chain(base, p);
        Matrix4f mt = base.last().pose(); Vector4f v = new Vector4f(0, 0, 0, 1).mul(mt); base.popPose();
        return new float[]{v.x, v.y};
    }

    @Override
    public boolean mouseClicked(double x, double y, int b) {
        if (b == 0) {
            for (int[] r : rows) if (x >= r[1] && x < r[1] + r[3] && y >= r[2] && y < r[2] + r[4]) { apply(r[0]); return true; }
            for (Map.Entry<AttachmentType, int[]> m : boxes.entrySet()) { int[] r = m.getValue();
                if (x >= r[0] && x < r[0] + BOX && y >= r[1] && y < r[1] + BOX) { selected = m.getKey() == selected ? null : m.getKey(); return true; } }
            dragging = true;
        }
        lastX = x; lastY = y; return true;
    }

    void apply(int slot) {
        if (selected == null) return;
        ItemStack gun = gun(); IGun ig = IGun.getIGunOrNull(gun);
        if (slot < 0 && ig != null && Rail.slot(gun, selected) && !ig.getAttachment(gun, AttachmentType.SCOPE).isEmpty())      // планку снимают вместе с прицелом
            NetworkHandler.CHANNEL.sendToServer(new ClientMessageUnloadAttachment(gunSlot(), AttachmentType.SCOPE));
        if (slot < 0) NetworkHandler.CHANNEL.sendToServer(new ClientMessageUnloadAttachment(gunSlot(), selected));
        else NetworkHandler.CHANNEL.sendToServer(new ClientMessageRefitGun(slot, gunSlot(), selected));
    }

    @Override public boolean mouseReleased(double x, double y, int b) { dragging = false; panning = false; return true; }

    @Override
    public boolean mouseDragged(double x, double y, int b, double dx, double dy) {
        if (dragging) { yaw += (float) dx * 0.6f; pitch = Math.max(-80, Math.min(80, pitch + (float) dy * 0.6f)); }
        if (panning) { panX += (float) dx; panY += (float) dy; }
        return true;
    }

    @Override
    public boolean mouseScrolled(double x, double y, double d) { zoom = Math.max(0.5f, Math.min(4f, zoom * (d > 0 ? 1.12f : 1 / 1.12f))); return true; }

    @Override
    public boolean keyPressed(int key, int sc, int mod) {
        if (key == 82) { yaw = pitch = panX = panY = 0; zoom = 1; return true; }                // R
        if (key >= 49 && key <= 52) {                                                            // 1/2 — бока, 3/4 — вдоль ствола (прицел, мушка)
            panX = panY = 0; zoom = key >= 51 ? 3 : 1; pitch = 0; yaw = new float[]{0, 180, 90, -90}[key - 49]; return true; }
        if (key == 258) { StalRefit.Client.passThrough = true; Minecraft.getInstance().setScreen(new GunRefitScreen()); return true; }   // Tab
        if (Minecraft.getInstance().options.keyInventory.matches(key, sc) || key == 90) { onClose(); return true; }               // E / Z — закрыть
        return super.keyPressed(key, sc, mod);
    }

    @Override protected void init() { fitScale = -1; }
}
