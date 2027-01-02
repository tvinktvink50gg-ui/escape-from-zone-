package ru.tvink.stalrays;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.*;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.fml.loading.FMLPaths;

import java.nio.file.*;
import java.util.Properties;

/** «Лучи Зоны» — только клиент: объёмный солнечный свет поверх готового кадра. Шейдеры мира (Embeddium) не трогает; со сборкой шейдеров (Oculus) выключается сам. */
@Mod("stalrays")
public final class StalRays {
    public static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("stalrays");
    /** 0 — выключено, 1 — слабый компьютер, 2 — обычно, 3 — красиво; остальное — сила, 1 = как задумано */
    static int quality = Boolean.getBoolean("zone.lowpc") ? 1 : 3; static float rays = 1, shadows = 1, glow = 1, grade = 1; /** проверка: 1 — солнце и небо в точке, 2 — наклон поверхности, 3 — одни лучи */ static int view;

    public StalRays() {
        if (FMLEnvironment.dist != Dist.CLIENT) return; load();
        MinecraftForge.EVENT_BUS.addListener((RenderLevelStageEvent e) -> { if (e.getStage() == RenderLevelStageEvent.Stage.AFTER_LEVEL) Post.draw(e); else if (e.getStage() == RenderLevelStageEvent.Stage.AFTER_PARTICLES) Post.view(e); });
        MinecraftForge.EVENT_BUS.addListener((CustomizeGuiOverlayEvent.DebugText e) -> { if (net.minecraft.client.Minecraft.getInstance().options.renderDebug) e.getRight().add("Лучи: качество " + quality + ", расчёт " + Volume.ms + " мс"); });
        MinecraftForge.EVENT_BUS.addListener((ClientPlayerNetworkEvent.LoggingOut e) -> Volume.reset());
        MinecraftForge.EVENT_BUS.addListener((RegisterClientCommandsEvent e) -> e.getDispatcher().register(Commands.literal("rays").then(Commands.argument("качество", IntegerArgumentType.integer(0, 3)).executes(c -> {
            quality = IntegerArgumentType.getInteger(c, "качество"); save(); Volume.reset(); Post.free(); c.getSource().sendSystemMessage(Component.literal(new String[]{"Лучи выключены", "Лучи: лёгкие", "Лучи: обычные", "Лучи: красивые"}[quality])); return 1; }))
            .then(Commands.literal("reload").executes(c -> { Post.reload(); return 1; }))
            .then(Commands.literal("view").then(Commands.argument("n", IntegerArgumentType.integer(0, 3)).executes(c -> { view = IntegerArgumentType.getInteger(c, "n"); return 1; })))
            .then(Commands.literal("сила").then(Commands.argument("лучи", IntegerArgumentType.integer(0, 300)).then(Commands.argument("тени", IntegerArgumentType.integer(0, 200)).then(Commands.argument("свечение", IntegerArgumentType.integer(0, 300)).executes(c -> {
                rays = IntegerArgumentType.getInteger(c, "лучи") / 100f; shadows = IntegerArgumentType.getInteger(c, "тени") / 100f; glow = IntegerArgumentType.getInteger(c, "свечение") / 100f; save(); c.getSource().sendSystemMessage(Component.literal("Сила лучей, теней и свечения изменена, %")); return 1; })))))));
    }
    private static Path file() { return FMLPaths.CONFIGDIR.get().resolve("stalrays.properties"); }
    private static float f(Properties p, String k, float d) { try { return Float.parseFloat(p.getProperty(k, "" + d)); } catch (NumberFormatException e) { return d; } }
    static void load() { Properties p = new Properties(); try (var r = Files.newBufferedReader(file())) { p.load(r); quality = (int) f(p, "quality", quality); rays = f(p, "rays", 1); shadows = f(p, "shadows", 1); glow = f(p, "glow", 1); grade = f(p, "grade", 1); } catch (Exception e) { save(); } }
    static void save() { Properties p = new Properties(); p.setProperty("quality", "" + quality); p.setProperty("rays", "" + rays); p.setProperty("shadows", "" + shadows); p.setProperty("glow", "" + glow); p.setProperty("grade", "" + grade); try (var w = Files.newBufferedWriter(file())) { p.store(w, "quality 0..3; rays, shadows, glow, grade - strength, 1 = default"); } catch (Exception e) { LOG.warn("настройки", e); } }
}
