package ru.tvink.stalhud;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.NonNullList;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.event.RenderGuiOverlayEvent;
import net.minecraftforge.client.gui.overlay.VanillaGuiOverlay;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.loading.FMLPaths;

import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;
import java.util.Set;

/** HUD в духе STALCRAFT. Данные о заражениях берёт у мода аномалий (stalarts), жажду — у Thirst. */
public final class Hud {
    private Hud() {}
    static boolean enabled = true, compass = true;
    static final Set<String> HIDE = Set.of("minecraft:player_health", "minecraft:food_level", "minecraft:armor_level", "minecraft:air_level",
            "minecraft:experience_bar", "stalarts:artifact_hud", "thirst:thirst_level");
    static final String[] KIND = {"Радиация", "Биозаражение", "Термо", "Пси"};
    static final ResourceLocation[] ICON = {
            new ResourceLocation("stalarts", "textures/gui/radiation.png"), new ResourceLocation("stalarts", "textures/gui/bio.png"),
            new ResourceLocation("stalarts", "textures/gui/thermo.png"), new ResourceLocation("stalarts", "textures/gui/psy.png")};
    static final ResourceLocation BLEED = new ResourceLocation("stalarts", "textures/gui/bleeding.png");
    static net.minecraft.world.effect.MobEffect bleedFx; static boolean bleedTried;
    static net.minecraft.world.effect.MobEffectInstance bleeding(Player p) {
        if (!bleedTried) { bleedTried = true; bleedFx = net.minecraftforge.registries.ForgeRegistries.MOB_EFFECTS.getValue(new ResourceLocation("stalbleed", "bleeding")); }
        return bleedFx == null || p == null ? null : p.getEffect(bleedFx);
    }
    static final int[] DEF_COL = {0xE8D84A, 0x7BD04A, 0xF07A2A, 0xB070F0};
    static final float RAD_MAX = 120f, STEP = 20f;   // 20 единиц заражения = один уровень
    static final int MAX_LV = 6;
    static float hpShown = -1, hpLag = -1;
    static final float[] smooth = new float[4];

    static void init() {
        load();
        MinecraftForge.EVENT_BUS.addListener(Hud::pre);
        MinecraftForge.EVENT_BUS.addListener(Hud::post);
        MinecraftForge.EVENT_BUS.addListener(Hud::tick);
    }

    static void load() {
        try {
            Path p = FMLPaths.CONFIGDIR.get().resolve("stalhud.properties");
            Properties pr = new Properties();
            if (Files.exists(p)) try (var r = Files.newBufferedReader(p)) { pr.load(r); }
            else Files.writeString(p, "# HUD Зоны\nenabled=true\ncompass=true\n");
            enabled = !"false".equals(pr.getProperty("enabled")); compass = !"false".equals(pr.getProperty("compass"));
        } catch (Exception ignored) {}
    }

    // ---------------- выносливость: тратится на бег и прыжки, без неё бежать нельзя
    static float stamina = 1f; static boolean exhausted, wasOnGround = true;
    static void tick(net.minecraftforge.event.TickEvent.ClientTickEvent e) {
        if (e.phase != net.minecraftforge.event.TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance(); Player p = mc.player;
        if (p == null || mc.isPaused()) return;
        if (p.isCreative() || p.isSpectator()) { stamina = 1f; exhausted = false; return; }
        boolean moving = p.getDeltaMovement().horizontalDistanceSqr() > 0.001;
        if (p.isSprinting()) stamina -= 1f / (9 * 20);                    // ~9 секунд бега
        else stamina += (moving ? 1f / (12 * 20) : 1f / (5 * 20));        // отдых быстрее стоя
        if (wasOnGround && !p.onGround() && p.getDeltaMovement().y > 0.2) stamina -= 0.06f;   // прыжок
        wasOnGround = p.onGround();
        stamina = Mth.clamp(stamina, 0f, 1f);
        if (stamina <= 0f) exhausted = true; else if (stamina > 0.3f) exhausted = false;
        if (exhausted && p.isSprinting()) p.setSprinting(false);
    }

    static void pre(RenderGuiOverlayEvent.Pre e) {
        if (enabled && HIDE.contains(e.getOverlay().id().toString())) e.setCanceled(true);
    }

    static void post(RenderGuiOverlayEvent.Post e) {
        if (!enabled || !e.getOverlay().id().equals(VanillaGuiOverlay.HOTBAR.id())) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.options.hideGui || mc.player.isSpectator()) return;
        GuiGraphics g = e.getGuiGraphics();
        int w = g.guiWidth(), h = g.guiHeight();
        Player p = mc.player;
        if (compass) compass(g, mc.font, w, p.getYRot());
        if (mc.gameMode != null && !mc.gameMode.canHurtPlayer()) { hazards(g, mc, 8, h - 28); return; }
        vitals(g, mc, p, 8, h - 8);
        float food = p.getFoodData().getFoodLevel() / 20f, th = thirst();
        int rows = ((food < LOW || p.hasEffect(MobEffects.HUNGER)) ? 1 : 0) + ((th >= 0 && th < LOW) ? 1 : 0);
        hazards(g, mc, 8, h - 59 - rows * 9);
    }

    // ---------------- здоровье и прочее
    static final float LOW = 0.6f;   // ниже этого уровня показываем голод/жажду

    static void vitals(GuiGraphics g, Minecraft mc, Player p, int x, int bottom) {
        Font f = mc.font;
        float hp = p.getHealth(), max = p.getMaxHealth(), abs = p.getAbsorptionAmount();
        if (hpShown < 0) { hpShown = hp; hpLag = hp; }
        hpShown = hp; hpLag = hpLag > hp ? Math.max(hp, hpLag - max * 0.01f) : hp;
        float food = p.getFoodData().getFoodLevel() / 20f, th = thirst();
        boolean showFood = food < LOW || p.hasEffect(MobEffects.HUNGER), showTh = th >= 0 && th < LOW;
        int rows = (showFood ? 1 : 0) + (showTh ? 1 : 0);
        int bw = 118;
        int y = bottom - 17 - rows * 9;
        g.fill(x - 3, y - 4, x + bw + 34, bottom + 2, 0x70000000);
        // здоровье
        int col = p.hasEffect(MobEffects.POISON) ? 0xFF6E9E3A : p.hasEffect(MobEffects.WITHER) ? 0xFF555555 : 0xFFC23B30;
        bar(g, x + 12, y, bw, 7, hpLag / max, 0xFFE8C8B0, 0x40FFFFFF);
        bar(g, x + 12, y, bw, 7, hp / max, col, 0);
        if (abs > 0) bar(g, x + 12, y, bw, 2, Math.min(1, abs / max), 0xFFE8C040, 0);
        if (hp / max < 0.25f && (System.currentTimeMillis() / 300) % 2 == 0) g.fill(x + 12, y, x + 12 + bw, y + 7, 0x40FF0000);
        cross(g, x + 1, y - 1, 0xFFE04838);
        String hs = String.valueOf((int) Math.ceil(hp * 5));
        g.drawString(f, hs, x + 14 + bw + 3, y - 1, 0xFFFFFFFF, true);
        int arm = p.getArmorValue();
        if (arm > 0) g.drawString(f, "⛨" + arm, x + 14 + bw + 3 + f.width(hs) + 4, y - 1, 0xFFB8C4CC, true);
        // выносливость — тонкая полоса под здоровьем
        y += 9;
        int sc = exhausted ? ((System.currentTimeMillis() / 250) % 2 == 0 ? 0xFFB04020 : 0xFF702818) : stamina < 0.3f ? 0xFFD0A030 : 0xFFB8C860;
        bar(g, x + 12, y, bw, 3, stamina, sc, 0x30FFFFFF);
        y += 6;
        if (showFood) {   // голод — только когда пора есть
            bar(g, x + 12, y, bw, 4, food, food < 0.3f ? 0xFFD07020 : 0xFFC8A050, 0x30FFFFFF);
            g.drawString(f, "ед", x - 1, y - 2, 0xFFC8A050, false);
            y += 9;
        }
        if (showTh) {     // жажда — только когда пора пить
            bar(g, x + 12, y, bw, 4, th, th < 0.3f ? 0xFF2050D0 : 0xFF4A9AE0, 0x30FFFFFF);
            g.drawString(f, "вд", x - 1, y - 2, 0xFF4A9AE0, false);
        }
        // воздух
        if (p.getAirSupply() < p.getMaxAirSupply()) {
            bar(g, x + 12, bottom - 27 - rows * 9, bw, 3, Math.max(0, p.getAirSupply()) / (float) p.getMaxAirSupply(), 0xFF80E0FF, 0x30FFFFFF);
        }
    }

    static void bar(GuiGraphics g, int x, int y, int w, int h, float v, int col, int bg) {
        if (bg != 0) g.fill(x, y, x + w, y + h, bg);
        int fw = Math.round(w * Mth.clamp(v, 0, 1));
        if (fw > 0) {
            g.fill(x, y, x + fw, y + h, col);
            g.fill(x, y, x + fw, y + 1, (col & 0x00FFFFFF) | 0x50FFFFFF & 0xFFFFFFFF);
        }
        g.fill(x, y + h, x + w, y + h + 1, 0x60000000);
    }

    static void cross(GuiGraphics g, int x, int y, int col) {
        g.fill(x + 3, y, x + 6, y + 9, col); g.fill(x, y + 3, x + 9, y + 6, col);
    }

    // ---------------- заражения + пояс
    static void hazards(GuiGraphics g, Minecraft mc, int x, int y) {
        float[] val = arr("val"), rate = arr("rate");
        int[] cols = colors();
        Font f = mc.font;
        int cx = x;
        // кровотечение (мод stalbleed) — только когда оно есть
        net.minecraft.world.effect.MobEffectInstance bl = bleeding(mc.player);
        if (bl != null) {
            boolean blink = (System.currentTimeMillis() / (bl.getAmplifier() >= 2 ? 200 : 400)) % 2 == 0;
            g.fill(cx - 1, y - 1, cx + 23, y + 25, 0x90000000);
            g.setColor(blink ? 1f : 0.6f, blink ? 0.25f : 0.1f, blink ? 0.2f : 0.1f, 1f);
            g.blit(BLEED, cx + 3, y + 1, 0, 0, 16, 16, 16, 16);
            g.setColor(1, 1, 1, 1);
            String t = bl.getAmplifier() == 0 ? "I" : bl.getAmplifier() == 1 ? "II" : "III";
            g.drawString(f, t, cx + 22 - f.width(t), y + 13, 0xFFFF5040, true);
            cx += 26;
        }
        for (int i = 0; i < 4; i++) {
            float v = val != null && val.length > i ? val[i] : 0, r = rate != null && rate.length > i ? rate[i] : 0;
            smooth[i] += (v - smooth[i]) * 0.15f;
            float k = smooth[i] / RAD_MAX;
            boolean active = v > 0.5f || r > 0.01f;
            if (!active) continue;     // заражение показываем только когда оно есть
            int c = cols[i];
            int a = active ? 0xFF : 0x50;
            g.fill(cx - 1, y - 1, cx + 23, y + 25, active ? 0x90000000 : 0x50000000);
            g.setColor(((c >> 16) & 255) / 255f, ((c >> 8) & 255) / 255f, (c & 255) / 255f, 1f);
            g.blit(ICON[i], cx + 3, y + 1, 0, 0, 16, 16, 16, 16);
            g.setColor(1, 1, 1, 1);
            // уровень заражения: цифра + полоска до следующего уровня
            float lv = smooth[i] / STEP;
            int level = Math.min(MAX_LV, (int) lv + 1);
            float part = level >= MAX_LV ? 1f : lv - (int) lv;
            g.fill(cx, y + 20, cx + 22, y + 23, 0x40FFFFFF);
            int fw = Math.round(22 * Mth.clamp(part, 0, 1));
            if (fw > 0) g.fill(cx, y + 20, cx + fw, y + 23, 0xFF000000 | c);
            String t = String.valueOf(level);
            g.drawString(f, t, cx + 22 - f.width(t), y + 11, 0xFFFFFFFF, true);
            if (r > 0.01f) g.drawString(f, "▲", cx, y - 9, 0xFF000000 | c, true);
            cx += 26;
        }
        // пояс артефактов
        NonNullList<ItemStack> belt = belt();
        if (belt != null) {
            int bx = cx + 4;
            for (ItemStack s : belt) {
                if (s.isEmpty()) continue;
                g.fill(bx - 1, y + 3, bx + 17, y + 21, 0x60000000);
                g.renderItem(s, bx, y + 4);
                bx += 19;
            }
        }
    }

    // ---------------- компас
    static void compass(GuiGraphics g, Font f, int w, float yaw) {
        int cw = 180, cx = w / 2, y = 6;
        g.fill(cx - cw / 2, y, cx + cw / 2, y + 12, 0x60000000);
        float dir = Mth.wrapDegrees(yaw + 180f);   // 0 = север
        String[] nm = {"С", "СВ", "В", "ЮВ", "Ю", "ЮЗ", "З", "СЗ"};
        for (int d = -180; d <= 180; d += 15) {
            float a = Mth.wrapDegrees(d - dir);
            int px = cx + Math.round(a / 90f * (cw / 2f));
            if (px < cx - cw / 2 + 2 || px > cx + cw / 2 - 2) continue;
            int deg = Math.floorMod(d, 360);
            if (deg % 45 == 0) {
                String s = nm[deg / 45];
                int col = deg == 0 ? 0xFFE05040 : deg % 90 == 0 ? 0xFFFFFFFF : 0xFFB0B0B0;
                g.drawString(f, s, px - f.width(s) / 2, y + 2, col, true);
            } else g.fill(px, y + 4, px + 1, y + 8, 0x90FFFFFF);
        }
        g.fill(cx, y + 11, cx + 1, y + 15, 0xFFFFD060);
        String deg = String.valueOf(Math.floorMod(Math.round(dir), 360));
        g.drawString(f, deg, cx - f.width(deg) / 2, y + 15, 0xFFCCCCCC, true);
    }

    // ---------------- данные других модов (через отражение, без жёсткой зависимости)
    static Field fVal, fRate, fBelt, fCol, fThirst;
    static boolean artTried, thirstTried;

    static void art() {
        if (artTried) return; artTried = true;
        try {
            Class<?> c = Class.forName("ru.tvink.stalarts.client.ArtClient");
            fVal = c.getDeclaredField("val"); fVal.setAccessible(true);
            fRate = c.getDeclaredField("rate"); fRate.setAccessible(true);
            fBelt = c.getDeclaredField("belt"); fBelt.setAccessible(true);
            fCol = c.getDeclaredField("KIND_COL"); fCol.setAccessible(true);
        } catch (Throwable ignored) {}
    }

    static float[] arr(String n) {
        art();
        try { Field fl = n.equals("val") ? fVal : fRate; return fl == null ? null : (float[]) fl.get(null); } catch (Throwable t) { return null; }
    }

    @SuppressWarnings("unchecked")
    static NonNullList<ItemStack> belt() {
        art();
        try { return fBelt == null ? null : (NonNullList<ItemStack>) fBelt.get(null); } catch (Throwable t) { return null; }
    }

    static int[] colors() {
        art();
        try { int[] c = fCol == null ? null : (int[]) fCol.get(null); if (c != null && c.length >= 4) return c; } catch (Throwable ignored) {}
        return DEF_COL;
    }

    static float thirst() {
        if (!thirstTried) {
            thirstTried = true;
            try { fThirst = Class.forName("dev.ghen.thirst.foundation.gui.ThirstBarRenderer").getDeclaredField("PLAYER_THIRST"); fThirst.setAccessible(true); }
            catch (Throwable ignored) {}
        }
        try {
            Object o = fThirst == null ? null : fThirst.get(null);
            if (o == null) return -1;
            return (Integer) o.getClass().getMethod("getThirst").invoke(o) / 20f;
        } catch (Throwable t) { return -1; }
    }
}
