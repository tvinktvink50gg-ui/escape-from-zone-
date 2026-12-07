package ru.tvink.stalwind;

import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * Порывы ветра: затишье сменяется порывом, деревья и трава плавно раскачиваются
 * вместе со звуком шелеста, а потом так же плавно успокаиваются.
 */
public final class Gusts {
    private Gusts() {}

    private static final RandomSource R = RandomSource.create();
    private static final SoundEvent GRASS = SoundEvent.createVariableRangeEvent(new ResourceLocation("stalwind", "gust.grass"));
    private static final SoundEvent LEAVES = SoundEvent.createVariableRangeEvent(new ResourceLocation("stalwind", "gust.leaves"));

    private static float env, prevEnv, peak;
    private static boolean gust;
    private static int phase = 100;
    private static float grassAmt, leafAmt, grassTarget, leafTarget, weather;
    private static int scanT;
    private static float night = 1f;
    static float grassVol, leafVol, pitch = 1f;
    public static float leafAmount() { return leafAmt; }
    public static float gust() { return env; }
    private static Loop grassSnd, leafSnd;

    /** сила ветра для шейдера */
    public static float strength(float pt) {
        float e = Mth.lerp(pt, prevEnv, env);
        return 0.3f + 1.25f * e + weather;
    }

    public static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        prevEnv = env;
        if (mc.level == null || mc.player == null) { grassSnd = leafSnd = null; return; }
        if (mc.isPaused()) return;

        // смена затишья и порыва
        if (--phase <= 0) {
            gust = !gust;
            if (gust) { phase = 100 + R.nextInt(120); peak = 0.5f + R.nextFloat() * 0.5f; }
            else phase = 400 + R.nextInt(700);
        }
        float target = gust ? peak : 0f;
        env += (target - env) * (target > env ? 0.03f : 0.018f);

        Level lv = mc.level;
        float w = 0.6f * lv.getRainLevel(1f) + 0.6f * lv.getThunderLevel(1f);
        weather += (w - weather) * 0.02f;

        if (--scanT <= 0) { scanT = 30; scan(lv, mc.player.blockPosition()); }
        grassAmt += (grassTarget - grassAmt) * 0.05f;
        leafAmt += (leafTarget - leafAmt) * 0.05f;

        // ночью шелест в 2 раза тише (плавно на закате и рассвете)
        float sun = Mth.clamp(Mth.cos(lv.getTimeOfDay(1f) * ((float) Math.PI * 2f)) * 2f + 0.5f, 0f, 1f);
        float nt = 0.5f + 0.5f * sun;
        night += (nt - night) * 0.02f;
        float g = Math.min(1f, env + weather * 0.5f);
        grassVol = g * g * grassAmt * 0.18f * night;
        leafVol = g * leafAmt * 0.056f * night;   // в 3 раза тише прежнего
        pitch = 0.92f + 0.16f * g;

        if (grassSnd == null || !mc.getSoundManager().isActive(grassSnd)) { grassSnd = new Loop(GRASS, true); mc.getSoundManager().play(grassSnd); }
        if (leafSnd == null || !mc.getSoundManager().isActive(leafSnd)) { leafSnd = new Loop(LEAVES, false); mc.getSoundManager().play(leafSnd); }
    }

    /** сколько травы и деревьев вокруг игрока */
    private static void scan(Level lv, BlockPos c) {
        int grass = 0, trees = 0;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int i = 0; i < 220; i++) {
            int r = i < 120 ? 6 : 12;
            p.set(c.getX() + R.nextInt(r * 2 + 1) - r, c.getY() + R.nextInt(7) - 3, c.getZ() + R.nextInt(r * 2 + 1) - r);
            BlockState s = lv.getBlockState(p);
            if (s.isAir()) continue;
            Block b = s.getBlock();
            if (b == Blocks.GRASS || b == Blocks.TALL_GRASS || b == Blocks.FERN || b == Blocks.LARGE_FERN) { if (i < 120) grass++; continue; }
            ResourceLocation id = ForgeRegistries.BLOCKS.getKey(b);
            if (id == null || !id.getNamespace().equals("stalflora")) continue;
            if (id.getPath().startsWith("tree_")) { if (i >= 120) trees++; }
            else if (i < 120) grass++;
        }
        grassTarget = Math.min(1f, grass / 14f);
        leafTarget = Math.min(1f, trees / 6f);
    }

    static final class Loop extends AbstractTickableSoundInstance {
        private final boolean grass;
        Loop(SoundEvent ev, boolean grass) {
            super(ev, SoundSource.AMBIENT, SoundInstance.createUnseededRandom());
            this.grass = grass;
            this.looping = true;
            this.delay = 0;
            this.volume = 0.001f;
            this.relative = true;
            this.attenuation = SoundInstance.Attenuation.NONE;
        }
        @Override public boolean canStartSilent() { return true; }
        @Override public void tick() {
            if (Minecraft.getInstance().level == null) { stop(); return; }
            volume = Math.max(0.001f, grass ? grassVol : leafVol);
            pitch = Gusts.pitch;
        }
    }
}
