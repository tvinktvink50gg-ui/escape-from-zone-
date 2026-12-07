package ru.tvink.stalwind;

import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.MissingTextureAtlasSprite;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import net.minecraftforge.common.MinecraftForge;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL20;

import java.util.ArrayList;
import java.util.List;

/** Передаёт в шейдер чанков Embeddium время, силу ветра и спрайты листвы/травы. */
public final class WindClient {
    private WindClient() {}

    private static final int GL_CURRENT_PROGRAM = 0x8B8D;
    private static final int SCAN_MAX = 4096, SCAN_STEP = 96;
    private static int cursor = 1;
    private static final java.util.Map<Integer, int[]> FOUND = new java.util.HashMap<>();
    /** текстура -> тип: 0 листва, 1 трава, 2 низ высокой травы, 3 верх высокой травы */
    private static final Object[][] SPRITES = {
            {"stalflora:block/birch_leaves", 0f}, {"stalflora:block/pine_leaves", 0f},
            {"stalflora:block/spruce_leaves", 0f}, {"stalflora:block/bush_leaves", 0f},
            {"stalflora:block/zone_grass_1", 1f}, {"stalflora:block/zone_grass_2", 1f},
            {"stalflora:block/zone_grass_3", 1f}, {"stalflora:block/dry_grass", 1f},
            {"stalflora:block/fern", 1f}, {"stalflora:block/sedge", 1f}, {"stalflora:block/weeds", 1f},
            {"stalflora:block/zone_tall_grass_bottom", 2f}, {"stalflora:block/zone_tall_grass_top", 3f},
            {"stalflora:block/reeds_bottom", 2f}, {"stalflora:block/reeds_top", 3f},
            {"stalflora:block/linden_leaves", 0f},
    };
    private static final List<int[]> PROGRAMS = new ArrayList<>(); // id, wind, spr, sprT
    private static final float[] RECTS = new float[64];
    private static final float[] TYPES = new float[16];
    private static int count;
    private static long nextScan;
    private static float strength = 1f;
    private static boolean broken;
    private static int lastFound = -1;

    public static void init() {
        MinecraftForge.EVENT_BUS.addListener(WindClient::frame);
        MinecraftForge.EVENT_BUS.addListener(ZoneView::frame);
        MinecraftForge.EVENT_BUS.addListener(Gusts::tick);
        MinecraftForge.EVENT_BUS.addListener(RainAudio::tick);
        MinecraftForge.EVENT_BUS.addListener(RainAudio::mute);
        MinecraftForge.EVENT_BUS.addListener(RainAudio::fog);
    }

    private static void sprites() {
        count = 0;
        TextureAtlas atlas = Minecraft.getInstance().getModelManager().getAtlas(TextureAtlas.LOCATION_BLOCKS);
        for (Object[] e : SPRITES) {
            if (count >= 16) break;
            TextureAtlasSprite s = atlas.getSprite(new ResourceLocation((String) e[0]));
            if (s == null || s.contents().name().equals(MissingTextureAtlasSprite.getLocation())) continue;
            // чуть внутрь спрайта: соседние текстуры атласа (лестницы и т.п.) делят с ним край и иначе тоже качались
            float du = (s.getU1() - s.getU0()) / Math.max(1, s.contents().width()) * 0.1f;
            float dv = (s.getV1() - s.getV0()) / Math.max(1, s.contents().height()) * 0.1f;
            RECTS[count * 4] = s.getU0() + du; RECTS[count * 4 + 1] = s.getV0() + dv;
            RECTS[count * 4 + 2] = s.getU1() - du; RECTS[count * 4 + 3] = s.getV1() - dv;
            TYPES[count] = (Float) e[1];
            count++;
        }
    }

    /** понемногу каждый кадр (раньше — 16 тыс. запросов к GL разом раз в 4 с, это давало подлагивания) */
    private static void scanStep() {
        for (int i = 0; i < SCAN_STEP; i++) {
            int id = cursor++;
            if (cursor > SCAN_MAX) { cursor = 1; sprites(); }
            if (!GL20.glIsProgram(id)) { if (FOUND.remove(id) != null) rebuild(); continue; }
            if (FOUND.containsKey(id)) continue;
            int w = GL20.glGetUniformLocation(id, "u_StalWind");
            if (w < 0) continue;
            FOUND.put(id, new int[]{id, w, GL20.glGetUniformLocation(id, "u_StalSpr"), GL20.glGetUniformLocation(id, "u_StalSprT")});
            rebuild();
        }
    }

    private static void rebuild() {
        PROGRAMS.clear(); PROGRAMS.addAll(FOUND.values());
        if (count == 0) sprites();
        if (PROGRAMS.size() != lastFound) {
            lastFound = PROGRAMS.size();
            StalWind.LOG.info("Ветер: шейдеров {}, текстур листвы и травы {}", lastFound, count);
        }
    }

    private static void frame(RenderLevelStageEvent e) {
        if (broken || e.getStage() != RenderLevelStageEvent.Stage.AFTER_SKY) return;
        try {
            Minecraft mc = Minecraft.getInstance();
            long now = Util.getMillis();
            scanStep();
            if (PROGRAMS.isEmpty()) return;

            strength = Gusts.strength(e.getPartialTick());
            float time = (float) ((now % 7_200_000L) / 1000.0);

            int prev = GL11.glGetInteger(GL_CURRENT_PROGRAM);
            boolean stale = false;
            for (int[] p : PROGRAMS) {
                if (!GL20.glIsProgram(p[0])) { FOUND.remove(p[0]); stale = true; continue; }
                GL20.glUseProgram(p[0]);
                GL20.glUniform4f(p[1], time, strength, count, 0f);
                if (p[2] >= 0) GL20.glUniform4fv(p[2], RECTS);
                if (p[3] >= 0) GL20.glUniform1fv(p[3], TYPES);
            }
            GL20.glUseProgram(prev);
            if (stale) rebuild();
        } catch (Throwable t) {
            broken = true;
            StalWind.LOG.error("Ветер отключён", t);
        }
    }
}
