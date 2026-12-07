package ru.tvink.stalload;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.ConnectScreen;
import net.minecraft.client.gui.screens.DisconnectedScreen;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.multiplayer.ServerData;
import net.minecraft.client.multiplayer.resolver.ServerAddress;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ScreenEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/** Подключение к серверу Зоны прямо при запуске и долгая загрузка в стиле S.T.A.L.K.E.R., пока сервер недоступен. */
@Mod("stalload")
public class StalLoad {
    static final String SERVER = System.getProperty("zone.server", "").trim();
    static boolean started, active;
    static Loading LOADING;

    public StalLoad() {
        if (FMLEnvironment.dist != Dist.CLIENT || SERVER.isEmpty()) return;
        MinecraftForge.EVENT_BUS.addListener(StalLoad::opening);
        MinecraftForge.EVENT_BUS.addListener(StalLoad::render);
        MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.client.event.ClientPlayerNetworkEvent.LoggingIn e) -> { if (LOADING != null) { LOADING.attempt = 0; LOADING.waitStart = 0; } });
    }

    static void opening(ScreenEvent.Opening e) {
        Screen s = e.getNewScreen();
        if (s instanceof TitleScreen) {
            if (!started) { started = true; active = true; LOADING = new Loading(); LOADING.next = 0; e.setNewScreen(LOADING); }
            else active = false;                       // игрок сам вышел в меню — не мешаем
        } else if (s instanceof DisconnectedScreen d && active && LOADING != null) {
            String r = d.getNarrationMessage().getString();
            LOADING.fail(r);
            e.setNewScreen(LOADING);
        }
    }

    /** Поверх стандартного «Подключение…» рисуем свою загрузку. */
    static void render(ScreenEvent.Render.Post e) {
        if (e.getScreen() instanceof ConnectScreen && active && LOADING != null)
            draw(e.getGuiGraphics(), e.getScreen().width, e.getScreen().height, LOADING.status(true), LOADING.progress(), LOADING.attempt, LOADING.reason);
    }

    static final String[] HINTS = {
            "Аномалии видно по искажению воздуха. Брось болт, прежде чем идти.",
            "Не задерживайся в радиационных зонах: дозиметр не врёт.",
            "Артефакты меняют свойства костюма. Подбирай их под задачу.",
            "Ночью в Зоне опаснее. Найди укрытие до темноты.",
            "Выброс приближается — ищи подвал или бункер.",
            "Пей воду: жажда в Зоне убивает медленно, но верно.",
            "Мутанты слышат шаги. Двигайся тише, если не готов к бою.",
            "Торговец на базе купит артефакты дороже, чем случайный сталкер.",
            "Береги патроны: в Зоне их не валяется под каждым кустом.",
            "Чем глубже в Зону, тем ценнее хабар — и тем меньше шансов вернуться."};
    static final Random RND = new Random();
    static List<ResourceLocation> pics;
    static ResourceLocation pic;
    static int hint = RND.nextInt(HINTS.length);
    static long hintAt;

    static void pickPic() {
        if (pics == null) {
            pics = new ArrayList<>();
            try { pics.addAll(Minecraft.getInstance().getResourceManager().listResources("textures/gui/loading", rl -> rl.getPath().endsWith(".png")).keySet()); }
            catch (Exception ignored) {}
        }
        pic = pics.isEmpty() ? null : pics.get(RND.nextInt(pics.size()));
    }

    /** progress < 0 — бегущая полоса. */
    static void draw(GuiGraphics g, int w, int h, String status, float progress, int attempt, String reason) {
        Minecraft mc = Minecraft.getInstance();
        long now = System.currentTimeMillis();
        if (pic == null && pics == null) pickPic();
        if (now - hintAt > 7000) { hintAt = now; hint = (hint + 1) % HINTS.length; }
        g.fill(0, 0, w, h, 0xFF0C0D0A);
        if (pic != null) g.blit(pic, 0, 0, w, h, 0f, 0f, w, h, w, h);
        // затемнение по краям и снизу
        g.fillGradient(0, 0, w, h / 3, 0xB0000000, 0x00000000);
        g.fillGradient(0, h / 2, w, h, 0x00000000, 0xE0000000);
        int x0 = w / 12, barY = h - h / 9, barW = w - 2 * x0;
        g.drawString(mc.font, "ESCAPE FROM ZONE", x0, h / 14, 0xC4A03C, true);
        g.drawString(mc.font, "§7" + HINTS[hint], x0, barY - 34, 0xD6CEAA, true);
        g.drawString(mc.font, status, x0, barY - 18, 0xE8E0C0, true);
        if (attempt > 1) { String a = "попытка " + attempt; g.drawString(mc.font, a, x0 + barW - mc.font.width(a), barY - 18, 0x8A8670, true); }
        g.fill(x0 - 1, barY - 1, x0 + barW + 1, barY + 6, 0xFF2A2B22);
        g.fill(x0, barY, x0 + barW, barY + 5, 0xFF141510);
        if (progress >= 0) g.fill(x0, barY, x0 + (int) (barW * Mth.clamp(progress, 0f, 1f)), barY + 5, 0xFFC4A03C);
        else { int seg = barW / 5, p = (int) ((now / 6) % (barW + seg)) - seg; g.fill(x0 + Math.max(0, p), barY, x0 + Math.min(barW, p + seg), barY + 5, 0xFFC4A03C); }
        if (!reason.isEmpty()) g.drawString(mc.font, "§8" + (reason.length() > 120 ? reason.substring(0, 120) + "…" : reason), x0, barY + 12, 0x6A6858, false);
    }

    /** Экран ожидания: сам переподключается, пока сервер не ответит. */
    static class Loading extends Screen {
        long next, waitStart; int attempt; String reason = "";
        Loading() { super(Component.literal("Зона")); }

        void fail(String r) {
            reason = r == null ? "" : r.replace('\n', ' ');
            long now = System.currentTimeMillis();
            if (waitStart == 0) waitStart = now;
            next = now + (attempt < 40 ? 8_000 : 20_000); pickPic();
        }

        boolean starting() {
            String r = reason.toLowerCase(java.util.Locale.ROOT);
            return r.contains("start") || r.contains("запуск") || r.contains("включ") || r.contains("gestartet");
        }

        /** Одна общая полоса на всё время запуска сервера (≈2,5 мин), а не на каждую попытку. */
        float progress() { return waitStart == 0 ? -1 : Math.min(0.97f, (System.currentTimeMillis() - waitStart) / 150_000f); }

        String status(boolean connecting) {
            if (waitStart == 0) return "Установка связи с сервером Зоны…";
            long s = (System.currentTimeMillis() - waitStart) / 1000;
            String t = String.format("%d:%02d", s / 60, s % 60);
            if (starting() || attempt <= 30) return (connecting ? "Проверка связи… " : "Сервер Зоны запускается… ") + t;
            return "Сервер Зоны не отвечает. Ожидание связи… " + t;
        }

        @Override protected void init() {
            addRenderableWidget(Button.builder(Component.literal("В главное меню"), b -> { active = false; minecraft.setScreen(new TitleScreen()); })
                    .bounds(width - 110, 8, 100, 18).build());
        }

        @Override public void tick() {
            if (active && System.currentTimeMillis() >= next) {
                attempt++; next = Long.MAX_VALUE;
                ConnectScreen.startConnecting(this, minecraft, ServerAddress.parseString(SERVER), new ServerData("Зона", SERVER, false), false);
            }
        }

        @Override public boolean shouldCloseOnEsc() { return false; }
        @Override public boolean isPauseScreen() { return false; }

        @Override public void render(GuiGraphics g, int mx, int my, float pt) {
            draw(g, width, height, status(next == Long.MAX_VALUE), progress(), attempt, reason);
            super.render(g, mx, my, pt);
        }
    }
}
