package ru.tvink.stalloot.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.*;
import net.minecraft.client.gui.*;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.entity.*;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.network.chat.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.item.*;
import net.minecraft.world.phys.*;
import net.minecraftforge.client.gui.overlay.ForgeGui;
import ru.tvink.stalloot.*;

/** Предмет на земле или полке в натуральную величину; с раскладчиком в руке видно все точки */
public class LooseRenderer extends EntityRenderer<LootEntity> {
    static final Style UI = Style.EMPTY.withFont(new ResourceLocation("stalinv", "ui")), BOLD = Style.EMPTY.withFont(new ResourceLocation("stalinv", "bold"));
    LooseRenderer(EntityRendererProvider.Context c) { super(c); shadowRadius = 0; }
    @Override public ResourceLocation getTextureLocation(LootEntity e) { return InventoryMenu.BLOCK_ATLAS; }
    @Override public void render(LootEntity e, float yaw, float pt, PoseStack ps, MultiBufferSource bs, int light) {
        ItemStack t = e.item(); var mc = Minecraft.getInstance(); if (!t.isEmpty()) {
            ps.pushPose(); ps.mulPose(Axis.YP.rotationDegrees(180 - e.getYRot())); if (t.getItem() instanceof LootItem i) { float k = Math.max(i.dim[0], Math.max(i.dim[1], i.dim[2])); float q = k < .3f ? 1 + (.3f - k) * .35f / k : 1; ps.translate(0, i.dim[1] * q / 2, 0); ps.scale(k * q, k * q, k * q); mc.getItemRenderer().renderStatic(t, ItemDisplayContext.NONE, light, OverlayTexture.NO_OVERLAY, ps, bs, e.level(), e.getId()); }
            else { boolean gun = t.hasTag() && t.getTag().contains("GunId"), block = t.getItem() instanceof BlockItem; if (block) { ps.translate(0, .16, 0); ps.scale(.65f, .65f, .65f); } else { ps.translate(0, gun ? .05 : .03, 0); ps.mulPose(Axis.XP.rotationDegrees(90)); float q = gun ? .52f : t.getItem() instanceof ru.tvink.stalloot.GunPart gp ? new float[]{0, .22f, .36f, .56f}[gp.cells()[0]] : t.hasTag() && t.getTag().contains("AmmoId") ? .32f : .45f; ps.scale(q, q, q); } mc.getItemRenderer().renderStatic(t, ItemDisplayContext.FIXED, light, OverlayTexture.NO_OVERLAY, ps, bs, e.level(), e.getId()); } ps.popPose(); }
        if (ClientInit.tool() && !e.cat().isEmpty()) {
            var vc = bs.getBuffer(RenderType.lines()); AABB b = new AABB(-.16, 0, -.16, .16, .3, .16); LevelRenderer.renderLineBox(ps, vc, b, 1, .72f, .28f, 1); double d = e.distanceTo(mc.player); if (d < 24) { String n = Tables.NAMES.getOrDefault(e.cat(), e.cat()) + " · " + e.chance() + " %"; ps.pushPose(); ps.translate(0, .62, 0); ps.mulPose(entityRenderDispatcher.cameraOrientation()); float k = (float) (.018 * Math.max(.3, d / 7)); ps.scale(-k, -k, k); Component c = Component.literal(n).withStyle(BOLD); Font f = mc.font; f.drawInBatch(c, -f.width(c) / 2f, 0, 0xFFF2C866, false, ps.last().pose(), bs, Font.DisplayMode.SEE_THROUGH, 0xA00B0D0E, 15728880); ps.popPose(); } }
    }
    @Override protected boolean shouldShowName(LootEntity e) { return false; }

    static void hud(ForgeGui gui, GuiGraphics g, float pt, int W, int H) {
        var mc = Minecraft.getInstance(); if (mc.player == null || mc.screen != null || mc.options.hideGui) return; Font f = mc.font;
        if (mc.hitResult instanceof EntityHitResult h && h.getEntity() instanceof LootEntity e && !e.item().isEmpty() && !ClientInit.tool()) { Component a = Component.literal(e.item().getHoverName().getString() + (e.item().getCount() > 1 ? " ×" + e.item().getCount() : "")).withStyle(BOLD), b = Component.literal("ПКМ — взять").withStyle(UI); int w = Math.max(f.width(a), f.width(b)) + 14, x = W / 2 - w / 2, y = H / 2 + 14; g.fill(x, y, x + w, y + 27, 0xB0101415); g.fill(x, y, x + 2, y + 27, 0xFFD2A94E); g.drawString(f, a, W / 2 - f.width(a) / 2 + 1, y + 4, 0xFFE4E1D6, false); g.drawString(f, b, W / 2 - f.width(b) / 2 + 1, y + 15, 0xFF8B8F88, false); }
        if (ClientInit.tool()) { ItemStack s = mc.player.getMainHandItem(); String[] l = {"Добыча: " + (s.hasTag() && s.getTag().contains("name") ? s.getTag().getString("name") : "Быт (полки)"), "Вероятность: " + Placer.chance(s) + " %", "Shift+колесо — что лежит", "Ctrl+колесо — вероятность", "ПКМ — поставить, ЛКМ — убрать"}; int y = H / 2 - 32; g.fill(8, y, 176, y + 66, 0xC0101415); g.fill(8, y, 10, y + 66, 0xFFD2A94E); for (int i = 0; i < l.length; i++) g.drawString(f, Component.literal(l[i]).withStyle(i < 2 ? BOLD : UI), 17, y + 5 + i * 12, i < 2 ? 0xFFE4E1D6 : 0xFF8B8F88, false); }
    }
}
