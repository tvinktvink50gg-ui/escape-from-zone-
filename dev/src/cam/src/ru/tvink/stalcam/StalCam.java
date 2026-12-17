package ru.tvink.stalcam;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.client.CameraType;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.Comparator;
import java.util.stream.Stream;

/**
 * «Глаза» Claude в игре (только для разработки, в сборку для игроков не входит).
 *
 * Папка &lt;игра&gt;/stalcam/in — сюда кладутся задания (*.json): массив шагов, выполняются по очереди.
 *   {"cmd":"run","text":"give @s minecraft:stone"}      команда от имени игрока (без «/»)
 *   {"cmd":"look","yaw":90,"pitch":10}                   повернуть взгляд
 *   {"cmd":"view","mode":0}                              0 — от первого лица, 1 — сзади, 2 — спереди
 *   {"cmd":"gui","hide":true}                            спрятать/показать интерфейс
 *   {"cmd":"key","name":"key.swapOffhand","hold":5}      нажать клавишу по имени привязки (держать N тиков)
 *   {"cmd":"keyevent","name":"key.tacz.refit.desc"}       событие нажатия (для модов, что слушают InputEvent.Key)
 *   {"cmd":"screen","class":"com.tacz.guns.client.gui.GunRefitScreen"} / {"cmd":"screen"}   открыть экран / закрыть
 *   {"cmd":"slot","n":0}                                 выбрать слот хотбара
 *   {"cmd":"wait","ticks":20}                            подождать
 *   {"cmd":"shot","name":"val_fp"}                       снимок кадра → screenshots/name.png
 *   {"cmd":"burst","name":"reload","n":12,"every":3}     серия снимков name_00..name_11 через every тиков
 *   {"cmd":"reload"}                                     перезагрузить ресурсы (F3+T)
 * Готовое задание переименовывается в *.done, журнал — stalcam/out/&lt;имя&gt;.log.
 */
@Mod("stalcam")
public final class StalCam {
    public StalCam() {
        if (FMLEnvironment.dist == Dist.CLIENT) MinecraftForge.EVENT_BUS.register(Runner.class);
    }

    public static final class Runner {
        static final ArrayDeque<JsonObject> queue = new ArrayDeque<>();
        static StringBuilder log;
        static String job;
        static int wait, scan, burstLeft, burstEvery, burstIdx, holdLeft;
        static String burstName;
        static KeyMapping held;
        static boolean pendingShot;
        static String shotName;

        static Path dir(String sub) {
            Path p = Minecraft.getInstance().gameDirectory.toPath().resolve("stalcam").resolve(sub);
            try { Files.createDirectories(p); } catch (Exception ignored) {}
            return p;
        }

        @SubscribeEvent
        public static void tick(TickEvent.ClientTickEvent e) {
            if (e.phase != TickEvent.Phase.END) return;
            Minecraft mc = Minecraft.getInstance();
            if (holdLeft > 0 && --holdLeft == 0 && held != null) { held.setDown(false); held = null; }
            if (queue.isEmpty() && burstLeft == 0) {
                if (++scan < 10) return;
                scan = 0;
                pickJob();
                return;
            }
            if (mc.player == null) return;
            if (wait > 0) { wait--; return; }
            if (burstLeft > 0) {
                if (!pendingShot) { shotName = String.format("%s_%02d", burstName, burstIdx++); pendingShot = true; burstLeft--; wait = burstEvery - 1; }
                return;
            }
            if (pendingShot) return;
            JsonObject c = queue.poll();
            if (c == null) return;
            try { step(mc, c); } catch (Exception ex) { log("ошибка " + c + ": " + ex); }
            if (queue.isEmpty() && burstLeft == 0) finishSoon = true;
        }

        static boolean finishSoon, noHud;

        @SubscribeEvent
        public static void hud(net.minecraftforge.client.event.RenderGuiOverlayEvent.Pre e) { if (noHud) e.setCanceled(true); }

        /** снимок — после отрисовки кадра, чтобы попало всё (руки, оружие, шейдеры) */
        @SubscribeEvent
        public static void render(TickEvent.RenderTickEvent e) {
            if (e.phase != TickEvent.Phase.END) return;
            Minecraft mc = Minecraft.getInstance();
            if (pendingShot) {
                pendingShot = false;
                String n = shotName;
                Screenshot.grab(mc.gameDirectory, n + ".png", mc.getMainRenderTarget(), msg -> log("снимок " + n));
            }
            if (finishSoon && !pendingShot && queue.isEmpty() && burstLeft == 0 && wait == 0) { finishSoon = false; finish(); }
        }

        static void step(Minecraft mc, JsonObject c) {
            String cmd = c.get("cmd").getAsString();
            switch (cmd) {
                case "run" -> { mc.player.connection.sendCommand(c.get("text").getAsString()); log("run " + c.get("text").getAsString()); }
                case "look" -> {
                    if (c.has("yaw")) mc.player.setYRot(c.get("yaw").getAsFloat());
                    if (c.has("pitch")) mc.player.setXRot(c.get("pitch").getAsFloat());
                    mc.player.yRotO = mc.player.getYRot(); mc.player.xRotO = mc.player.getXRot();
                }
                case "view" -> mc.options.setCameraType(CameraType.values()[c.get("mode").getAsInt()]);
                case "gui" -> noHud = c.get("hide").getAsBoolean();          // прячем интерфейс, но не руки/оружие (F1 прятал бы и их)
                case "slot" -> mc.player.getInventory().selected = c.get("n").getAsInt();
                case "wait" -> wait = c.get("ticks").getAsInt();
                case "shot" -> { shotName = c.get("name").getAsString(); pendingShot = true; }
                case "burst" -> {
                    burstName = c.get("name").getAsString(); burstLeft = c.get("n").getAsInt();
                    burstEvery = c.has("every") ? c.get("every").getAsInt() : 2; burstIdx = 0;
                }
                case "reload" -> { mc.reloadResourcePacks(); wait = 60; log("перезагрузка ресурсов"); }
                case "key" -> {
                    String name = c.get("name").getAsString();
                    for (KeyMapping k : mc.options.keyMappings) {
                        if (k.getName().equals(name)) {
                            KeyMapping.click(com.mojang.blaze3d.platform.InputConstants.getKey(k.saveString()));
                            int hold = c.has("hold") ? c.get("hold").getAsInt() : 0;
                            if (hold > 0) { k.setDown(true); held = k; holdLeft = hold; }
                            log("клавиша " + name);
                            return;
                        }
                    }
                    log("нет клавиши " + name);
                }
                case "keyevent" -> {                                     // настоящее нажатие (событие клавиши), как от клавиатуры
                    String name = c.get("name").getAsString();
                    for (KeyMapping k : mc.options.keyMappings) {
                        if (k.getName().equals(name)) {
                            int code = com.mojang.blaze3d.platform.InputConstants.getKey(k.saveString()).getValue();
                            net.minecraftforge.common.MinecraftForge.EVENT_BUS.post(new net.minecraftforge.client.event.InputEvent.Key(code, 0, 1, 0));
                            net.minecraftforge.common.MinecraftForge.EVENT_BUS.post(new net.minecraftforge.client.event.InputEvent.Key(code, 0, 0, 0));
                            log("событие клавиши " + name); return;
                        }
                    }
                    log("нет клавиши " + name);
                }
                case "screenkey" -> {                                    // нажатие клавиши в открытом экране (код GLFW)
                    if (mc.screen != null) { int k = c.get("code").getAsInt(); mc.screen.keyPressed(k, 0, 0); log("клавиша экрана " + k); }
                    else log("screenkey: экран не открыт");
                }
                case "screen" -> {                                       // открыть экран по имени класса (конструктор без аргументов) или закрыть
                    try {
                        if (c.has("class")) mc.setScreen((net.minecraft.client.gui.screens.Screen) Class.forName(c.get("class").getAsString()).getConstructor().newInstance());
                        else mc.setScreen(null);
                        log("экран " + (c.has("class") ? c.get("class").getAsString() : "закрыт"));
                    } catch (Exception e) { log("экран: " + e); }
                }
                default -> log("неизвестная команда " + cmd);
            }
        }

        static void pickJob() {
            Path in = dir("in");
            try (Stream<Path> s = Files.list(in)) {
                Path f = s.filter(p -> p.toString().endsWith(".json")).min(Comparator.naturalOrder()).orElse(null);
                if (f == null) return;
                job = f.getFileName().toString().replace(".json", "");
                log = new StringBuilder();
                JsonElement el = JsonParser.parseString(Files.readString(f, StandardCharsets.UTF_8));
                JsonArray arr = el.isJsonArray() ? el.getAsJsonArray() : el.getAsJsonObject().getAsJsonArray("steps");
                for (JsonElement x : arr) queue.add(x.getAsJsonObject());
                Files.move(f, f.resolveSibling(job + ".done"), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
                log("задание " + job + ": шагов " + arr.size());
            } catch (Exception ex) {
                log = new StringBuilder("ошибка чтения задания: " + ex + "\n");
                finish();
            }
        }

        static void log(String s) { if (log != null) log.append(s).append('\n'); }

        static void finish() {
            if (job == null) return;
            try { Files.writeString(dir("out").resolve(job + ".log"), log == null ? "" : log.toString(), StandardCharsets.UTF_8); } catch (Exception ignored) {}
            job = null;
        }
    }
}
