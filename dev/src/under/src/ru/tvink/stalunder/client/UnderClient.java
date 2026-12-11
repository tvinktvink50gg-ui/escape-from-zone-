package ru.tvink.stalunder.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.core.BlockPos;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import net.minecraftforge.common.MinecraftForge;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import ru.tvink.stalunder.StalUnder;
import ru.tvink.stalunder.StalUnder.EmitterBE;
import java.util.*;

/** Клиент: проигрывание звуков источников (громкость падает с расстоянием до нуля на границе радиуса),
 *  показ источников и их радиуса, когда источник в руке, окно настройки. */
public class UnderClient {
    static final Set<EmitterBE> LIVE = Collections.newSetFromMap(new WeakHashMap<>());
    static final Map<EmitterBE, Snd> LOOPS = new WeakHashMap<>();
    static final Map<EmitterBE, Integer> TIMER = new WeakHashMap<>();
    static final Random RND = new Random();
    static boolean init;

    static Vec3 cam() { return Minecraft.getInstance().gameRenderer.getMainCamera().getPosition(); }

    public static void initClient() {
        if (init) return; init = true;
        MinecraftForge.EVENT_BUS.addListener(UnderClient::render);
        MinecraftForge.EVENT_BUS.addListener(UnderClient::ambient);
        loadCfg();
    }

    // ================= фон поверхности: вороны, собаки вдали, далёкие выстрелы =================
    // настройки: config/stalunder-ambient.properties (enabled, crows, dogs, shots — множители частоты, 0 — выключить)
    static boolean ambOn = true; static double kCrow = 1, kDog = 1, kShot = 1;
    static int tCrow = 400, tDog = 900, tShot = 1200;
    static void loadCfg() {
        java.nio.file.Path f = net.minecraftforge.fml.loading.FMLPaths.CONFIGDIR.get().resolve("stalunder-ambient.properties");
        java.util.Properties p = new java.util.Properties();
        try {
            if (java.nio.file.Files.exists(f)) try (var in = java.nio.file.Files.newBufferedReader(f)) { p.load(in); }
            else {
                p.setProperty("enabled", "true"); p.setProperty("crows", "1.0"); p.setProperty("dogs", "1.0"); p.setProperty("shots", "1.0");
                try (var out = java.nio.file.Files.newBufferedWriter(f)) { p.store(out, "Fon poverkhnosti: vorony, sobaki, vystrely. Mnozhiteli chastoty (0 = vykl)"); }
            }
            ambOn = Boolean.parseBoolean(p.getProperty("enabled", "true"));
            kCrow = Double.parseDouble(p.getProperty("crows", "1")); kDog = Double.parseDouble(p.getProperty("dogs", "1")); kShot = Double.parseDouble(p.getProperty("shots", "1"));
        } catch (Exception ignored) {}
    }
    static int next(double avgSec, double k) { return k <= 0 ? Integer.MAX_VALUE : (int) (20 * avgSec / k * (0.4 + RND.nextDouble() * 1.2)); }
    static void ambient(net.minecraftforge.event.TickEvent.ClientTickEvent e) {
        if (e.phase != net.minecraftforge.event.TickEvent.Phase.END || !ambOn) return;
        Minecraft mc = Minecraft.getInstance(); if (mc.level == null || mc.player == null || mc.isPaused()) return;
        BlockPos bp = BlockPos.containing(cam());
        boolean outside = mc.level.getBrightness(net.minecraft.world.level.LightLayer.SKY, bp) >= 8;   // под открытым небом или у окна
        long day = mc.level.getDayTime() % 24000; boolean night = day > 13000 && day < 23000; boolean rain = mc.level.isRaining();
        if (--tCrow <= 0) { tCrow = next(night ? 400 : 45, kCrow * (rain ? .3 : 1)); if (outside && !night) amb(15, 0.55f, 20, 45); }
        if (--tDog <= 0) { tDog = next(night ? 50 : 110, kDog); if (outside) amb(16, 0.35f, 60, 160); }
        if (--tShot <= 0) { tShot = next(150, kShot); amb(17, outside ? 0.55f : 0.18f, 150, 400); }
    }
    /** звук «издалека»: случайное направление, громкость по удалённости, тон чуть плавает */
    static void amb(int snd, float vol, double dMin, double dMax) {
        Minecraft mc = Minecraft.getInstance(); Vec3 c = cam();
        double ang = RND.nextDouble() * Math.PI * 2, dist = dMin + RND.nextDouble() * (dMax - dMin);
        float v = (float) (vol * (1.15 - 0.55 * (dist - dMin) / Math.max(1, dMax - dMin)));
        mc.getSoundManager().play(new net.minecraft.client.resources.sounds.SimpleSoundInstance(StalUnder.SEV.get(snd).get().getLocation(),
                SoundSource.AMBIENT, v, 0.92f + RND.nextFloat() * 0.16f, SoundInstance.createUnseededRandom(), false, 0, SoundInstance.Attenuation.NONE,
                c.x + Math.cos(ang) * 12, c.y + 3 + RND.nextDouble() * 4, c.z + Math.sin(ang) * 12, false));
    }

    public static void tick(EmitterBE be) {
        initClient();
        LIVE.add(be);
        Minecraft mc = Minecraft.getInstance(); if (mc.player == null) return;
        double d = cam().distanceTo(Vec3.atCenterOf(be.getBlockPos()));
        Snd cur = LOOPS.get(be);
        if (cur != null && (cur.isStopped() || !mc.getSoundManager().isActive(cur))) { LOOPS.remove(be); cur = null; }
        if (!be.on) return;
        if (StalUnder.LOOP[be.snd]) {
            if (cur == null && d < be.radius + 2) { Snd s = new Snd(be, true); LOOPS.put(be, s); mc.getSoundManager().play(s); }
        } else {
            Integer tm = TIMER.get(be);
            if (tm == null) tm = (int) (20 * be.minD + RND.nextFloat() * 20 * (be.maxD - be.minD + 1));
            if (--tm <= 0) {
                tm = Math.max(4, (int) (20 * (be.minD + RND.nextFloat() * (be.maxD - be.minD))));
                if (d < be.radius) mc.getSoundManager().play(new Snd(be, false));
            }
            TIMER.put(be, tm);
        }
    }

    static class Snd extends AbstractTickableSoundInstance {
        final EmitterBE be; final int snd;
        Snd(EmitterBE be, boolean loop) {
            super(StalUnder.SEV.get(be.snd).get(), SoundSource.AMBIENT, SoundInstance.createUnseededRandom());
            this.be = be; snd = be.snd; looping = loop; delay = 0; attenuation = SoundInstance.Attenuation.NONE; relative = false;
            BlockPos p = be.getBlockPos(); x = p.getX() + .5; y = p.getY() + .5; z = p.getZ() + .5;
            pitch = be.pitch * (1 + (random.nextFloat() * 2 - 1) * be.pvar); volume = vol();
        }
        float vol() {
            double d = cam().distanceTo(new Vec3(x, y, z)); double f = Math.max(0, 1 - d / Math.max(1, be.radius));
            return (float) (be.volume * Math.pow(f, 1.6));
        }
        @Override public void tick() {
            if (be.isRemoved() || !be.on || be.snd != snd) { stop(); return; }
            volume = vol();
            if (looping && volume <= 0 && cam().distanceTo(new Vec3(x, y, z)) > be.radius + 4) stop();
        }
        @Override public boolean canStartSilent() { return true; }
    }

    // ---- показ источников и радиуса, когда источник в руке
    static void render(RenderLevelStageEvent e) {
        if (e.getStage() != RenderLevelStageEvent.Stage.AFTER_TRANSLUCENT_BLOCKS) return;
        Minecraft mc = Minecraft.getInstance(); if (mc.player == null) return;
        Item it = StalUnder.EMITTER.get().asItem();
        if (!mc.player.getMainHandItem().is(it) && !mc.player.getOffhandItem().is(it)) return;
        PoseStack ps = e.getPoseStack(); Vec3 c = e.getCamera().getPosition();
        MultiBufferSource.BufferSource buf = mc.renderBuffers().bufferSource();
        List<EmitterBE> list = new ArrayList<>();
        for (EmitterBE be : new ArrayList<>(LIVE)) if (!be.isRemoved() && be.getLevel() == mc.level && Vec3.atCenterOf(be.getBlockPos()).distanceTo(c) < 128) list.add(be);
        VertexConsumer vc = buf.getBuffer(RenderType.lines());
        ps.pushPose(); ps.translate(-c.x, -c.y, -c.z);
        for (EmitterBE be : list) {
            BlockPos p = be.getBlockPos(); float[] col = color(be.snd); float a = be.on ? 1f : .35f;
            LevelRenderer.renderLineBox(ps, vc, p.getX() + .3, p.getY() + .3, p.getZ() + .3, p.getX() + .7, p.getY() + .7, p.getZ() + .7, col[0], col[1], col[2], a);
            double cx = p.getX() + .5, cy = p.getY() + .5, cz = p.getZ() + .5, r = be.radius;
            for (int k = 0; k < 3; k++) circle(ps, vc, cx, cy, cz, r, k, col, a * (k == 0 ? .9f : .45f));
        }
        ps.popPose(); buf.endBatch(RenderType.lines());
        for (EmitterBE be : list) {
            BlockPos p = be.getBlockPos();
            ps.pushPose(); ps.translate(p.getX() + .5 - c.x, p.getY() + 1.05 - c.y, p.getZ() + .5 - c.z);
            ps.mulPose(e.getCamera().rotation()); ps.scale(-0.025f, -0.025f, 0.025f);
            String s = StalUnder.SND_RU[be.snd] + " · " + Math.round(be.radius) + " бл" + (be.on ? "" : " (выкл)");
            mc.font.drawInBatch(s, -mc.font.width(s) / 2f, 0, 0xFFFFFFFF, false, ps.last().pose(), buf, Font.DisplayMode.SEE_THROUGH, 0x66000000, 0xF000F0);
            ps.popPose();
        }
        buf.endBatch();
    }
    static void circle(PoseStack ps, VertexConsumer vc, double cx, double cy, double cz, double r, int plane, float[] col, float a) {
        Matrix4f m = ps.last().pose(); Matrix3f n = ps.last().normal(); int seg = 64;
        for (int i = 0; i < seg; i++) {
            double a0 = i * 2 * Math.PI / seg, a1 = (i + 1) * 2 * Math.PI / seg;
            double[] p0 = pt(cx, cy, cz, r, a0, plane), p1 = pt(cx, cy, cz, r, a1, plane);
            float dx = (float) (p1[0] - p0[0]), dy = (float) (p1[1] - p0[1]), dz = (float) (p1[2] - p0[2]); float l = (float) Math.sqrt(dx * dx + dy * dy + dz * dz);
            vc.vertex(m, (float) p0[0], (float) p0[1], (float) p0[2]).color(col[0], col[1], col[2], a).normal(n, dx / l, dy / l, dz / l).endVertex();
            vc.vertex(m, (float) p1[0], (float) p1[1], (float) p1[2]).color(col[0], col[1], col[2], a).normal(n, dx / l, dy / l, dz / l).endVertex();
        }
    }
    static double[] pt(double cx, double cy, double cz, double r, double an, int plane) {
        double u = Math.cos(an) * r, v = Math.sin(an) * r;
        return plane == 0 ? new double[]{cx + u, cy, cz + v} : plane == 1 ? new double[]{cx + u, cy + v, cz} : new double[]{cx, cy + v, cz + u};
    }
    static float[] color(int i) {
        float h = (i * 0.137f) % 1f; int rgb = java.awt.Color.HSBtoRGB(h, .65f, 1f);
        return new float[]{((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f};
    }

    public static void open(BlockPos p) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level != null && mc.level.getBlockEntity(p) instanceof EmitterBE be) mc.setScreen(new EmitterScreen(be));
    }
}
