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

    /** цвет подложки — что это за вещь */
    static int tint(ItemStack t) {
        Item i = t.getItem(); if (Sizes.isGun(t)) return 0xFF47545C; if (Grid.vital(t)) return Money.of(t) > 0 ? 0xFF5A5C32 : 0xFF63502E; if (t.hasTag() && t.getTag().contains("AttachmentId")) return 0xFF454C66; if (ArtBelt.isArtifact(t)) return 0xFF5A4570; if (Sizes.key(t)) return 0xFF6A5526; if (i instanceof ArmorItem || !Wear.key(t).isEmpty()) return 0xFF57503F;
        String n = String.valueOf(net.minecraftforge.registries.ForgeRegistries.ITEMS.getKey(i)); if (n.matches(".*(medkit|bandage|bint|splint|antirad|medpack|syring|inject|filter).*")) return 0xFF35595A; if (i.isEdible() || i instanceof PotionItem) return 0xFF43593A; return 0xFF454B4D;
    }
    /** ещё не осмотренный предмет; если его осматривают — крутится кружок */
    static void unknown(GuiGraphics g, int x, int y, int w, int h, boolean now) {
        Ui.tile(g, x, y, w, h, 0xFF2A2F31); Ui.hatch(g, x + 1, y + 1, w - 2, h - 2, 0xB0FFFFFF); if (now) Ui.hover(g, x, y, w, h, Ui.ACCENT);
        int cx = x + w / 2, cy = y + h / 2; double t = System.currentTimeMillis() / 110.0; for (int i = 0; i < (now ? 10 : 0); i++) { double a = t - i * .42; int c = (int) (255 * (1 - i / 10.0)); g.fill(cx + (int) Math.round(Math.cos(a) * 6) - 1, cy + (int) Math.round(Math.sin(a) * 6) - 1, cx + (int) Math.round(Math.cos(a) * 6) + 1, cy + (int) Math.round(Math.sin(a) * 6) + 1, c << 24 | 0xD2A94E); } if (!now) { var f = Minecraft.getInstance().font; Component q = Component.literal("?").withStyle(EquipScreen.TITLE); g.drawString(f, q, cx - f.width(q) / 2, cy - 5, 0xFF4B5357, false); }
    }
    static void tile(GuiGraphics g, ItemStack t, int x, int y, int w, int h, boolean rot, boolean hov) {
        int c = tint(t); Ui.tile(g, x, y, w, h, c); if (hov) Ui.hover(g, x, y, w, h, 0xFFE8C07A); boolean big = w * h > 24 * 24; item(g, t, x + 2, y + (big && h > 24 ? 4 : 2), w - 4, h - (big && h > 24 ? 6 : 4), rot);
        g.pose().pushPose(); g.pose().translate(0, 0, 200); if (big && w >= 48) { String n = Ui.fit(name(t), EquipScreen.SMALL, w - 6); int nw = Ui.width(n, EquipScreen.SMALL); g.fill(x + w - nw - 5, y + 2, x + w - 2, y + 10, 0x60080A0B); Ui.text(g, n, EquipScreen.SMALL, x + w - nw - 3, y + 2, hov ? 0xFFF0EEE4 : 0xFFC3C8C2); } if (Packs.filled(t)) Ui.icon(g, "box", x + 3, y + h - 11, 8, Ui.ACCENT); g.pose().popPose(); count(g, t, x + w, y + h);
    }
    /** короткое имя без «Бронежилет», «Рюкзак»… */
    static String name(ItemStack t) { String s = net.minecraft.ChatFormatting.stripFormatting(t.getHoverName().getString()); return s == null ? "" : s.replaceFirst("^(Бронежилет|Броня|Разгрузка|Рюкзак|Шлем|Противогаз|Респиратор|Штурмовой шлем|Чехол:) (?=[«А-Я])", ""); }
    /** количество и прочность — в правом нижнем углу (x, y) */
    public static void count(GuiGraphics g, ItemStack t, int x, int y) { g.renderItemDecorations(Ui.nice(true), t, x - 18, y - 18); }
    public static void item(GuiGraphics g, ItemStack t, int x, int y, int w, int h, boolean rot) {
        var p = g.pose(); p.pushPose(); p.translate(x + w / 2f, y + h / 2f, 0); if (rot) { p.mulPose(Axis.ZP.rotationDegrees(-90)); int k = w; w = h; h = k; }
        Optional<ResourceLocation> r = Sizes.isGun(t) ? gun(Sizes.gunId(t)) : Optional.empty();
        if (r.isPresent()) { int[] v = Sizes.of(t); float k = Math.min(w / (v[0] * 48f), h / (v[1] * 48f)); int tw = v[0] * 48, th = v[1] * 48; p.scale(k, k, 1); p.translate(-tw / 2f, -th / 2f, 100); com.mojang.blaze3d.systems.RenderSystem.enableBlend(); g.blit(r.get(), 0, 0, 0, 0, tw, th, tw, th); }
        else { int m = Math.min(w, h); float k = m <= 24 ? Math.min(1, m / 16f) : (m - 6) / 16f; if (t.getItem() instanceof Sized z) { int[] v = z.cells(); k = Math.min(w / (v[0] * 16f), h / (v[1] * 16f)) * z.fit(); } p.scale(k, k, 1); g.renderItem(t, -8, -8); }
        p.popPose();
    }
}
