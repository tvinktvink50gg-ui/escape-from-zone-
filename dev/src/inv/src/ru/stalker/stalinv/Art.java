package ru.stalker.stalinv;

import com.mojang.math.Axis;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.*;

/** Рисует предмет на несколько клеток: пушки — большой картинкой, остальное — увеличенным значком. */
public final class Art {
    private static final Map<String, Optional<ResourceLocation>> TEX = new HashMap<>();
    static Optional<ResourceLocation> gun(String id) { return TEX.computeIfAbsent(id, k -> { ResourceLocation r = new ResourceLocation("stalinv", "textures/gun/" + k + ".png"); if (Minecraft.getInstance().getResourceManager().getResource(r).isEmpty()) return Optional.empty(); Minecraft.getInstance().getTextureManager().getTexture(r).setFilter(true, false); return Optional.of(r); }); }

    static int tint(ItemStack t) { Item i = t.getItem(); if (Sizes.isGun(t)) return 0xFF22292D; if (Grid.vital(t)) return Money.of(t) > 0 ? 0xFF2A2C1B : 0xFF2E261A; if (t.hasTag() && t.getTag().contains("AttachmentId")) return 0xFF23262E; if (i instanceof ArmorItem) return 0xFF2B2620; if (ArtBelt.isArtifact(t)) return 0xFF2A2030; if (i.isEdible()) return 0xFF20291E; return 0xFF212527; }
    /** ещё не осмотренный предмет; если его осматривают — крутится кружок */
    static void unknown(GuiGraphics g, int x, int y, int w, int h, boolean now) {
        g.fill(x + 1, y + 1, x + w, y + h, 0xFF181B1C); g.renderOutline(x, y, w + 1, h + 1, now ? 0xFFD2A94E : 0xFF30363A); for (int i = -h; i < w; i += 7) for (int k = 0; k < h - 2; k++) { int a = x + 1 + i + k; if (a > x && a < x + w) g.fill(a, y + 1 + k, a + 1, y + 2 + k, 0xFF202527); }
        int cx = x + w / 2, cy = y + h / 2; double t = System.currentTimeMillis() / 110.0; for (int i = 0; i < (now ? 10 : 0); i++) { double a = t - i * .42; int c = (int) (255 * (1 - i / 10.0)); g.fill(cx + (int) Math.round(Math.cos(a) * 6) - 1, cy + (int) Math.round(Math.sin(a) * 6) - 1, cx + (int) Math.round(Math.cos(a) * 6) + 1, cy + (int) Math.round(Math.sin(a) * 6) + 1, c << 24 | 0xD2A94E); } if (!now) { var f = Minecraft.getInstance().font; Component q = Component.literal("?").withStyle(EquipScreen.TITLE); g.drawString(f, q, cx - f.width(q) / 2, cy - 5, 0xFF4B5357, false); }
    }
    static void tile(GuiGraphics g, ItemStack t, int x, int y, int w, int h, boolean rot, boolean hov) {
        g.fill(x + 1, y + 1, x + w, y + h, tint(t)); g.renderOutline(x, y, w + 1, h + 1, hov ? 0xFFD2A94E : 0xFF454D50); if (hov) g.fill(x + 1, y + 1, x + w, y + h, 0x18FFFFFF); boolean big = w * h > 24 * 24; item(g, t, x + 2, y + 2, w - 3, h - 3, rot);
        g.pose().pushPose(); g.pose().translate(0, 0, 200); if (big && w >= 48) { var f = Minecraft.getInstance().font; String n = f.plainSubstrByWidth(ChatFormatting(t), w); while (n.length() > 1 && f.width(st(n)) > w - 6) n = n.substring(0, n.length() - 1); g.drawString(f, st(n), x + 4, y + 3, 0xFFA9ADA3, false); } g.pose().popPose(); count(g, t, x + w, y + h);
    }
    private static String ChatFormatting(ItemStack t) { String s = net.minecraft.ChatFormatting.stripFormatting(t.getHoverName().getString()); return s == null ? "" : s.replaceFirst("^(Бронежилет|Броня|Разгрузка|Шлем|Противогаз|Респиратор|Штурмовой шлем|Чехол:) (?=[«А-Я])", ""); }
    private static Component st(String s) { return Component.literal(s).withStyle(EquipScreen.SMALL); }
    /** количество и прочность — в правом нижнем углу (x, y) */
    public static void count(GuiGraphics g, ItemStack t, int x, int y) { g.renderItemDecorations(Minecraft.getInstance().font, t, x - 18, y - 18); }
    public static void item(GuiGraphics g, ItemStack t, int x, int y, int w, int h, boolean rot) {
        var p = g.pose(); p.pushPose(); p.translate(x + w / 2f, y + h / 2f, 0); if (rot) { p.mulPose(Axis.ZP.rotationDegrees(-90)); int k = w; w = h; h = k; }
        Optional<ResourceLocation> r = Sizes.isGun(t) ? gun(Sizes.gunId(t)) : Optional.empty();
        if (r.isPresent()) { int[] v = Sizes.of(t); float k = Math.min(w / (v[0] * 48f), h / (v[1] * 48f)); int tw = v[0] * 48, th = v[1] * 48; p.scale(k, k, 1); p.translate(-tw / 2f, -th / 2f, 100); com.mojang.blaze3d.systems.RenderSystem.enableBlend(); g.blit(r.get(), 0, 0, 0, 0, tw, th, tw, th); }
        else { int m = Math.min(w, h); float k = m <= 24 ? Math.min(1, m / 16f) : (m - 6) / 16f; if (t.getItem() instanceof Sized z) { int[] v = z.cells(); k = Math.min(w / (v[0] * 16f), h / (v[1] * 16f)) * z.fit(); } p.scale(k, k, 1); g.renderItem(t, -8, -8); }
        p.popPose();
    }
}
