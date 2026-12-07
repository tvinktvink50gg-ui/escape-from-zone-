package ru.tvink.stalzone.client;

import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import net.minecraftforge.common.MinecraftForge;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL20;

import java.util.ArrayList;
import java.util.List;

/**
 * Ветер для деревьев stalflora: каждый кадр передаёт время и силу ветра
 * в шейдер чанков Embeddium (uniform u_StalWind), сама анимация — в шейдере.
 */
public final class WindClient {
    private WindClient() {}

    private static final int GL_CURRENT_PROGRAM = 0x8B8D;
    private static final int SCAN_MAX = 16384;
    private static final List<int[]> PROGRAMS = new ArrayList<>();
    private static long nextScan;
    private static float strength = 1f;
    private static boolean broken;

    public static void init() {
        MinecraftForge.EVENT_BUS.addListener(WindClient::frame);
    }

    private static int lastFound = -1;
    private static boolean announced;

    private static void scan() {
        PROGRAMS.clear();
        int maxId = 0, total = 0;
        for (int id = 1; id <= SCAN_MAX; id++) {
            if (!GL20.glIsProgram(id)) continue;
            maxId = id; total++;
            int loc = GL20.glGetUniformLocation(id, "u_StalWind");
            if (loc >= 0) PROGRAMS.add(new int[]{id, loc});
        }
        if (PROGRAMS.size() != lastFound) {
            lastFound = PROGRAMS.size();
            ru.tvink.stalzone.StalZone.LOG.info("Ветер: программ с u_StalWind = {}, всего программ = {}, макс. id = {}", lastFound, total, maxId);
        }
    }

    private static void frame(RenderLevelStageEvent e) {
        if (broken || e.getStage() != RenderLevelStageEvent.Stage.AFTER_SKY) return;
        try {
            if (!announced) { announced = true; ru.tvink.stalzone.StalZone.LOG.info("Ветер: кадры идут"); }
            Minecraft mc = Minecraft.getInstance();
            long now = Util.getMillis();
            // программы Embeddium создаются лениво и пересоздаются при перезагрузке ресурсов
            if (now >= nextScan) { scan(); nextScan = now + (PROGRAMS.isEmpty() ? 1000 : 4000); }
            if (PROGRAMS.isEmpty()) return;

            float pt = e.getPartialTick();
            float target = 1f;
            if (mc.level != null) target += 0.7f * mc.level.getRainLevel(pt) + 0.8f * mc.level.getThunderLevel(pt);
            strength += (target - strength) * 0.02f;
            float time = (float) ((now % 7_200_000L) / 1000.0);

            int prev = GL11.glGetInteger(GL_CURRENT_PROGRAM);
            boolean stale = false;
            for (int[] p : PROGRAMS) {
                if (!GL20.glIsProgram(p[0])) { stale = true; continue; }
                GL20.glUseProgram(p[0]);
                GL20.glUniform4f(p[1], time, strength, 0f, 0f);
            }
            GL20.glUseProgram(prev);
            if (stale) nextScan = 0;
        } catch (Throwable t) {
            broken = true;
            ru.tvink.stalzone.StalZone.LOG.error("Ветер для деревьев отключён", t);
        }
    }
}
