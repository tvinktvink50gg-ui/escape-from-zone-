package ru.tvink.stalwind;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.Tesselator;
import com.mojang.blaze3d.vertex.VertexFormat;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.DimensionSpecialEffects;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.extensions.IForgeDimensionSpecialEffects;
import net.minecraftforge.fml.util.ObfuscationReflectionHelper;
import org.joml.Matrix4f;
import org.joml.Vector3f;

import java.util.Map;

/**
 * Наклонный дождь от ветра: обёртка над эффектами Верхнего мира (облака Зоны и всё прочее — от исходного объекта),
 * свой renderSnowAndRain — ванильная отрисовка, но струи наклонены по ветру: верх смещён против ветра, низ — по ветру.
 */
public final class WeatherFx extends DimensionSpecialEffects {
    private static final ResourceLocation RAIN = new ResourceLocation("textures/environment/rain.png"), SNOW = new ResourceLocation("textures/environment/snow.png");
    private static final float[] SX = new float[1024], SZ = new float[1024];
    static {
        for (int i = 0; i < 32; i++) for (int j = 0; j < 32; j++) {
            float f = j - 16, f1 = i - 16, f2 = Mth.sqrt(f * f + f1 * f1);
            SX[i << 5 | j] = f2 == 0 ? 0 : -f1 / f2; SZ[i << 5 | j] = f2 == 0 ? 0 : f / f2;
        }
    }
    /** наклон: смещение по горизонтали на блок высоты, и направление ветра (единичный вектор) */
    public static float slant, windX = 1f, windZ = 0f;
    private static float angle = (float) (Math.random() * Math.PI * 2);
    private static boolean installed;

    private final DimensionSpecialEffects orig;
    private WeatherFx(DimensionSpecialEffects o) {
        super(o.getCloudHeight(), o.hasGround(), o.skyType(), o.forceBrightLightmap(), o.constantAmbientLight());
        orig = o;
    }

    /** подмена эффектов Верхнего мира (раз, когда есть уровень) */
    @SuppressWarnings("unchecked")
    static void install(ClientLevel lv) {
        try {
            Map<ResourceLocation, DimensionSpecialEffects> map = ObfuscationReflectionHelper.getPrivateValue(DimensionSpecialEffects.class, null, "f_108857_");
            ResourceLocation key = new ResourceLocation("overworld");
            DimensionSpecialEffects cur = map.get(key);
            if (cur != null && !(cur instanceof WeatherFx)) map.put(key, cur = new WeatherFx(cur));
            if (lv.effects() != cur && cur instanceof WeatherFx && lv.dimensionTypeId().location().equals(key)) {
                java.lang.reflect.Field f = ObfuscationReflectionHelper.findField(ClientLevel.class, "f_104564_");
                f.set(lv, cur);
            }
            installed = true;
        } catch (Throwable t) { StalWind.LOG.warn("weather fx", t); installed = true; }
    }

    /** ветер: направление медленно гуляет, наклон растёт с силой ливня и порывами */
    static void tick(ClientLevel lv, float rain, float inten, float gust) {
        // отрисовку дождя/снега теперь делает Pretty Rain; здесь только ветер для звука
        angle += 0.0008f * (float) Math.sin(lv.getGameTime() * 0.0007);
        windX = Mth.cos(angle); windZ = Mth.sin(angle);
        float target = rain <= 0.01f ? 0 : Mth.clamp(0.08f + 0.35f * inten + 0.45f * gust, 0f, 0.85f);
        slant += (target - slant) * 0.03f;
    }

    // ---- делегирование
    @Override public Vec3 getBrightnessDependentFogColor(Vec3 c, float f) { return orig.getBrightnessDependentFogColor(c, f); }
    @Override public boolean isFoggyAt(int x, int y) { return orig.isFoggyAt(x, y); }
    @Override public float[] getSunriseColor(float a, float b) { return orig.getSunriseColor(a, b); }
    public boolean renderClouds(ClientLevel l, int t, float pt, PoseStack ps, double x, double y, double z, Matrix4f pm) { return ((IForgeDimensionSpecialEffects) orig).renderClouds(l, t, pt, ps, x, y, z, pm); }
    public boolean renderSky(ClientLevel l, int t, float pt, PoseStack ps, Camera c, Matrix4f pm, boolean fog, Runnable setup) { return ((IForgeDimensionSpecialEffects) orig).renderSky(l, t, pt, ps, c, pm, fog, setup); }
    public boolean tickRain(ClientLevel l, int t, Camera c) { return ((IForgeDimensionSpecialEffects) orig).tickRain(l, t, c); }
    public void adjustLightmapColors(ClientLevel l, float pt, float sky, float block, float sun, int bx, int by, Vector3f col) { ((IForgeDimensionSpecialEffects) orig).adjustLightmapColors(l, pt, sky, block, sun, bx, by, col); }

    /** ванильный дождь/снег + наклон по ветру */
    public boolean renderSnowAndRain(ClientLevel level, int ticks, float pt, LightTexture lt, double camX, double camY, double camZ) {
        if (((IForgeDimensionSpecialEffects) orig).renderSnowAndRain(level, ticks, pt, lt, camX, camY, camZ)) return true;
        float f = level.getRainLevel(pt) * RainAudio.density;
        if (f <= 0f) return true;
        lt.turnOnLightLayer();
        int i = Mth.floor(camX), j = Mth.floor(camY), k = Mth.floor(camZ);
        Tesselator tess = Tesselator.getInstance(); BufferBuilder bb = tess.getBuilder();
        RenderSystem.disableCull(); RenderSystem.enableBlend(); RenderSystem.defaultBlendFunc(); RenderSystem.enableDepthTest();
        int l = Minecraft.useFancyGraphics() ? 10 : 5;
        RenderSystem.depthMask(Minecraft.useShaderTransparency());
        int mode = -1; float f1 = ticks + pt;
        RenderSystem.setShader(GameRenderer::getParticleShader);
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        float sx = slant * windX, sz = slant * windZ;
        int reach = l + (int) Math.ceil(slant * l);       // с наклоном струи приходят из соседних колонн — расширяем обход
        for (int z = k - reach; z <= k + reach; z++) for (int x = i - reach; x <= i + reach; x++) {
            int idx = (Mth.clamp(z - k, -16, 15) + 16) * 32 + Mth.clamp(x - i, -16, 15) + 16;
            double d0 = SX[idx] * 0.5, d1 = SZ[idx] * 0.5;
            pos.set(x, camY, z);
            Biome biome = level.getBiome(pos).value();
            if (!biome.hasPrecipitation()) continue;
            int top = level.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z);
            int k1 = Math.max(j - l, top), l1 = Math.max(j + l, top), i2 = Math.max(top, j);
            if (k1 == l1) continue;
            RandomSource rnd = RandomSource.create((long) x * x * 3121 + x * 45238971L ^ (long) z * z * 418711 + z * 13761L);
            pos.set(x, k1, z);
            Biome.Precipitation pr = biome.getPrecipitationAt(pos);
            double dx = x + 0.5 - camX, dz = z + 0.5 - camZ;
            float dist = (float) Math.sqrt(dx * dx + dz * dz) / l;
            if (dist > 1.25f) continue;
            // наклон: на высоте y колонна смещена на -(y - низ) * наклон (сверху — против ветра)
            float topOff = (float) (l1 - k1);
            float ox1 = -sx * topOff, oz1 = -sz * topOff;       // верх
            pos.set(x, i2, z); int light = LevelRenderer.getLightColor(level, pos);
            double bx = x - camX + 0.5, bz = z - camZ + 0.5, yT = l1 - camY, yB = k1 - camY;
            if (pr == Biome.Precipitation.RAIN) {
                if (mode != 0) { if (mode >= 0) tess.end(); mode = 0; RenderSystem.setShaderTexture(0, RAIN); bb.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.PARTICLE); }
                int i3 = ticks + x * x * 3121 + x * 45238971 + z * z * 418711 + z * 13761 & 31;
                float f2 = -((float) i3 + pt) / 32.0F * (3.0F + rnd.nextFloat());
                float a = ((1.0F - dist * dist) * 0.5F + 0.5F) * f;
                if (a <= 0) continue;
                // смещение низа не нужно — низ стоит на земле; верх уходит против ветра
                bb.vertex(bx - d0 + ox1 + sx * topOff * 0.5, yT, bz - d1 + oz1 + sz * topOff * 0.5).uv(0.0F, k1 * 0.25F + f2).color(1.0F, 1.0F, 1.0F, a).uv2(light).endVertex();
                bb.vertex(bx + d0 + ox1 + sx * topOff * 0.5, yT, bz + d1 + oz1 + sz * topOff * 0.5).uv(1.0F, k1 * 0.25F + f2).color(1.0F, 1.0F, 1.0F, a).uv2(light).endVertex();
                bb.vertex(bx + d0 + sx * topOff * 0.5, yB, bz + d1 + sz * topOff * 0.5).uv(1.0F, l1 * 0.25F + f2).color(1.0F, 1.0F, 1.0F, a).uv2(light).endVertex();
                bb.vertex(bx - d0 + sx * topOff * 0.5, yB, bz - d1 + sz * topOff * 0.5).uv(0.0F, l1 * 0.25F + f2).color(1.0F, 1.0F, 1.0F, a).uv2(light).endVertex();
            } else if (pr == Biome.Precipitation.SNOW) {
                if (mode != 1) { if (mode >= 0) tess.end(); mode = 1; RenderSystem.setShaderTexture(0, SNOW); bb.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.PARTICLE); }
                float f5 = -((float) (ticks & 511) + pt) / 512.0F;
                float f6 = (float) (rnd.nextDouble() + f1 * 0.01D * (float) rnd.nextGaussian());
                float f7 = (float) (rnd.nextDouble() + (f1 * (float) rnd.nextGaussian()) * 0.001D);
                float a = ((1.0F - dist * dist) * 0.3F + 0.5F) * f;
                if (a <= 0) continue;
                int bl = light >> 16 & 65535, sl = light & 65535, j4 = (bl * 3 + 240) / 4, k4 = (sl * 3 + 240) / 4;
                float h = topOff * 0.5f;
                bb.vertex(bx - d0 - sx * h, yT, bz - d1 - sz * h).uv(0.0F + f6, k1 * 0.25F + f5 + f7).color(1.0F, 1.0F, 1.0F, a).uv2(k4, j4).endVertex();
                bb.vertex(bx + d0 - sx * h, yT, bz + d1 - sz * h).uv(1.0F + f6, k1 * 0.25F + f5 + f7).color(1.0F, 1.0F, 1.0F, a).uv2(k4, j4).endVertex();
                bb.vertex(bx + d0 + sx * h, yB, bz + d1 + sz * h).uv(1.0F + f6, l1 * 0.25F + f5 + f7).color(1.0F, 1.0F, 1.0F, a).uv2(k4, j4).endVertex();
                bb.vertex(bx - d0 + sx * h, yB, bz - d1 + sz * h).uv(0.0F + f6, l1 * 0.25F + f5 + f7).color(1.0F, 1.0F, 1.0F, a).uv2(k4, j4).endVertex();
            }
        }
        if (mode >= 0) tess.end();
        RenderSystem.enableCull(); RenderSystem.disableBlend(); lt.turnOffLightLayer();
        RenderSystem.depthMask(true);
        return true;
    }
}
