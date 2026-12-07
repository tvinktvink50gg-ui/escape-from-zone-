package ru.tvink.stalwind;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.client.event.ViewportEvent;
import net.minecraftforge.client.event.sound.PlaySoundEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * Клиент погоды:
 *  - плотность ванильного дождя (капли, брызги, затемнение) следует интенсивности с сервера: морось редкая, ливень плотный;
 *  - звук: морось / ливень / дробь по крыше смешиваются по интенсивности и укрытию; ванильный звук дождя заглушён;
 *  - в ливень лёгкая дымка (туман ближе);
 *  - капель с листвы — только 3–4 минуты после дождя, только под/у деревьев, редкие капли-частицы рядом с камерой.
 * Укрытие — раз в 20 тиков, поиск листвы — раз в 10 тиков по 32 случайным точкам, кэш до 16 позиций.
 */
public final class RainAudio {
    private RainAudio() {}
    private static final RandomSource R = RandomSource.create();
    private static final SoundEvent LIGHT = ev("rain.light"), WIND = ev("rain.wind"), HEAVY = ev("rain.heavy"), ROOF = ev("rain.roof"), DRIP = ev("rain.drip");
    private static SoundEvent ev(String n) { return SoundEvent.createVariableRangeEvent(new ResourceLocation("stalwind", n)); }
    private static final ResourceLocation V_RAIN = new ResourceLocation("minecraft", "weather.rain"), V_ABOVE = new ResourceLocation("minecraft", "weather.rain.above");

    // с сервера
    private static float sInten = 0.4f, sRain, sThunder; private static int sDripLeft, sDripTotal; private static boolean synced;
    // сглаженное на клиенте
    static float density = 1f;
    private static float aRain;
    private static float intensity = 0.4f, open = 1f, openT = 1f, roof, roofT, rawRain, haze;
    private static int scanT, leafT, dripCd, leafN;
    private static final long[] LEAVES = new long[16];
    static float lightV, heavyV, roofV, windV;
    private static Loop light, heavy, roofL, wind;

    static void onServer(Weather.Msg m) { sInten = m.inten(); sRain = m.rain(); sThunder = m.thunder(); sDripLeft = m.dripLeft(); sDripTotal = m.dripTotal(); synced = true; }

    public static void mute(PlaySoundEvent e) {
        if (e.getSound() == null) return;
        ResourceLocation id = e.getSound().getLocation();
        if (V_RAIN.equals(id) || V_ABOVE.equals(id)) e.setSound(null);
        else if ("particlerain".equals(id.getNamespace()) || "primalwinter".equals(id.getNamespace())) e.setSound(null);   // звуки погоды — только наши
    }

    /** ливень — лёгкая дымка */
    public static void fog(ViewportEvent.RenderFog e) {
        if (haze < 0.01f) return;
        e.setFarPlaneDistance(e.getFarPlaneDistance() * (1f - 0.35f * haze));
        e.setNearPlaneDistance(e.getNearPlaneDistance() * (1f - 0.5f * haze));
        e.setCanceled(true);
    }

    public static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.player == null) { light = heavy = roofL = wind = null; synced = false; return; }
        if (mc.isPaused()) return;
        ClientLevel lv = mc.level;
        BlockPos pp = mc.player.blockPosition();

        float rain = synced ? sRain : lv.getRainLevel(1f);
        rawRain = rain;
        intensity += (sInten - intensity) * 0.05f;
        float i = intensity * intensity * (3 - 2 * intensity);
        boolean wetBiome = lv.getBiome(pp).value().getPrecipitationAt(pp) == Biome.Precipitation.RAIN;

        density = 0.3f + 0.7f * i;   // плотность струй — в нашем рендере дождя (WeatherFx), rainLevel не трогаем
        haze += ((wetBiome ? rain * Math.max(0, i - 0.5f) * 2f : 0f) - haze) * 0.02f;

        if (!wetBiome) rain = 0f;
        aRain += Mth.clamp(rain - aRain, -0.004f, 0.004f);   // звук входит и уходит плавно, ~12 секунд
        if (--scanT <= 0) { scanT = 20; shelter(lv, pp); }
        open += (openT - open) * 0.08f; roof += (roofT - roof) * 0.08f;

        float out = 0.12f + 0.88f * open;
        lightV = aRain * (1f - i) * 0.26f * out;
        heavyV = aRain * i * 0.31f * out;
        roofV = aRain * (0.25f + 0.75f * intensity) * roof * 0.31f;
        // ветер с дождём: наклон струй и вой ветра, когда сильно дует
        WeatherFx.tick(lv, rain, i, Gusts.gust());
        windV = aRain * Mth.clamp((WeatherFx.slant - 0.15f) / 0.55f, 0f, 1f) * (0.25f + 0.75f * open) * 0.27f;


        // звуки заново запускаются сами, если «Погоду»/общую громкость выключали и включили обратно
        boolean audible = mc.options.getSoundSourceVolume(SoundSource.WEATHER) > 0f && mc.options.getSoundSourceVolume(SoundSource.MASTER) > 0f;
        if (!audible) { stopAll(mc); return; }
        if (aRain > 0.001f || lightV > 0.002f || roofV > 0.002f || windV > 0.002f) {
            light = keep(mc, light, LIGHT, 0); heavy = keep(mc, heavy, HEAVY, 1); roofL = keep(mc, roofL, ROOF, 2); wind = keep(mc, wind, WIND, 3);
        }
    }

    private static Loop keep(Minecraft mc, Loop l, SoundEvent ev, int kind) {
        if (l != null && !l.isStopped() && mc.getSoundManager().isActive(l)) return l;
        if (l != null) mc.getSoundManager().stop(l);
        Loop n = new Loop(ev, kind); mc.getSoundManager().play(n); return n;
    }
    private static void stopAll(Minecraft mc) {
        for (Loop l : new Loop[]{light, heavy, roofL, wind}) if (l != null) mc.getSoundManager().stop(l);
        light = heavy = roofL = wind = null;
    }

    private static void shelter(Level lv, BlockPos pp) {
        BlockPos head = pp.above();
        boolean sky = lv.canSeeSky(head);
        int openCols = 0;
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        for (int k = 0; k < 8; k++) {
            double a = k * Math.PI / 4;
            m.set(head.getX() + Math.round(Math.cos(a) * 4), head.getY(), head.getZ() + Math.round(Math.sin(a) * 4));
            if (lv.canSeeSky(m)) openCols++;
        }
        openT = sky ? 1f : openCols / 8f * 0.6f;
        int h = 0;
        if (!sky) for (h = 1; h < 12; h++) if (!lv.getBlockState(m.set(head.getX(), head.getY() + h, head.getZ())).isAir()) break;
        roofT = sky ? 0f : Mth.clamp(1.2f - h / 10f, 0.2f, 1f) * (lv.canSeeSky(m.set(head.getX(), head.getY() + h + 1, head.getZ())) ? 1f : 0.45f);
    }

    private static boolean leafy(BlockState s) {
        if (s.isAir()) return false;
        if (s.getBlock() instanceof LeavesBlock) return true;
        ResourceLocation id = ForgeRegistries.BLOCKS.getKey(s.getBlock());
        return id != null && id.getNamespace().equals("stalflora") && id.getPath().startsWith("tree_");
    }

    /** листва над игроком и рядом: 32 случайные точки, радиус 6, высота 1–9 */
    private static void findLeaves(Level lv, BlockPos pp) {
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        int n = 0;
        for (int k = 0; k < 32 && n < LEAVES.length; k++) {
            m.set(pp.getX() + R.nextInt(13) - 6, pp.getY() + 1 + R.nextInt(9), pp.getZ() + R.nextInt(13) - 6);
            if (leafy(lv.getBlockState(m))) LEAVES[n++] = m.asLong();
        }
        // старые находки держим, если новых мало — капель не «мигает»
        if (n > 0 || leafN == 0) leafN = n;
    }

    private static void drip(Minecraft mc, ClientLevel lv, BlockPos pp, float left) {
        BlockPos lp = BlockPos.of(LEAVES[R.nextInt(leafN)]);
        // точка падения: под листвой, на земле
        int y = lp.getY();
        while (y > lp.getY() - 12 && lv.getBlockState(new BlockPos(lp.getX(), y - 1, lp.getZ())).getCollisionShape(lv, lp).isEmpty()) y--;
        double x = lp.getX() + R.nextDouble(), z = lp.getZ() + R.nextDouble();
        float vol = (0.09f + R.nextFloat() * 0.15f) * (0.4f + 0.6f * left);
        mc.getSoundManager().play(new SimpleSoundInstance(DRIP, SoundSource.WEATHER, vol, 0.85f + R.nextFloat() * 0.35f, R, x, y + 0.05, z));
        // редкая видимая капля, только рядом с камерой
        if (mc.player.distanceToSqr(x, lp.getY(), z) < 144 && R.nextInt(3) == 0)
            lv.addParticle(ParticleTypes.FALLING_WATER, x, lp.getY() - 0.05, z, 0, 0, 0);
    }

    static final class Loop extends AbstractTickableSoundInstance {
        private final int kind;
        Loop(SoundEvent ev, int kind) {
            super(ev, SoundSource.WEATHER, SoundInstance.createUnseededRandom());
            this.kind = kind; looping = true; delay = 0; volume = 0.001f; relative = true; attenuation = Attenuation.NONE;
        }
        @Override public boolean canStartSilent() { return true; }
        @Override public void tick() {
            if (Minecraft.getInstance().level == null) { stop(); return; }
            volume = Math.max(0.001f, kind == 0 ? lightV : kind == 1 ? heavyV : kind == 2 ? roofV : windV);
        }
    }
}
