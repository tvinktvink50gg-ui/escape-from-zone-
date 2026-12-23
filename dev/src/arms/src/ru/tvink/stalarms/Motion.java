package ru.tvink.stalarms;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ViewportEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.common.Mod;
import org.joml.Matrix4f;

/**
 * Движения от первого лица: одно состояние на кадр (бег, шаг, присед, лёжа, ползком, прыжок, наклон) на пружинах —
 * из него берут позу и пушка (GunMotion), и пустые руки (ArmsAnim), и камера.
 *
 * Веса 0…1 плавные; phase — шаги (π на шаг, синхронно со звуком шагов), crawlPhase — гребки ползком (2π на пару рук).
 * prone — ход «лечь/встать» 0…1 по времени (не пружина): по нему идут ключи позы, камеры и высоты глаз.
 */
@Mod.EventBusSubscriber(modid = "stalarms", value = Dist.CLIENT)
public final class Motion {
    private Motion() {}

    /** пружина: частота Гц, затухание (1 — без перелёта) */
    static final class Sp {
        float x, v;
        float to(float t, float hz, float z, float dt) {
            float w = Mth.TWO_PI * hz;
            for (float left = dt; left > 1e-5f; ) {                              // шаг не длиннее 1/120 с — устойчиво при низком FPS
                float h = Math.min(left, 1 / 120f); left -= h;
                v += ((t - x) * w * w - 2 * z * w * v) * h; x += v * h;
            }
            return x;
        }
        void set(float a) { x = a; v = 0; }
    }

    // ---- состояние (читают остальные)
    public static float sprint, walk, crouch, prone, crawl, air, aim, busy, lean;
    /** перемещение относительно взгляда: вбок и вперёд, −1…1 */
    public static float side, fwd;
    /** приседание «в движении»: скорость пружины (вниз +), удар о землю, вертикальная скорость, поворот взгляда */
    public static float crouchV, land, fall, turn;
    public static float phase, crawlPhase, time;
    public static boolean goingDown;                                             // ложится (true) или встаёт
    static final Sp sSprint = new Sp(), sWalk = new Sp(), sCrouch = new Sp(), sCrawl = new Sp(), sAir = new Sp(), sSide = new Sp(), sFwd = new Sp(),
            sLand = new Sp(), sFall = new Sp(), sTurn = new Sp(), sAim = new Sp(), sBusy = new Sp(), sEye = new Sp();
    static float lastYaw, lastDist, lastCrawl = Float.NaN, eyeFrom = 1.62f, eye = -1;
    static double lastX, lastZ;
    static boolean wasGround = true, wasProne, wasMoving;
    static float fallMax;
    static long lastNano;
    public static long shotAt;                                                   // мс последнего выстрела (Tacz)
    /** наклон (мод stallean) — −1 влево … 1 вправо; ставит сам stallean */
    public static float leanIn;

    static final float DOWN = 0.80f, UP = 0.75f;                                 // сколько секунд ложится и встаёт

    static boolean tacz() { return ModList.get().isLoaded("tacz"); }
    static float smooth(float x) { x = Mth.clamp(x, 0, 1); return x * x * (3 - 2 * x); }
    static float bump(float x, float a, float b, float c, float d) { return smooth((x - a) / (b - a)) * (1 - smooth((x - c) / (d - c))); }

    @SubscribeEvent
    public static void frame(TickEvent.RenderTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return;
        ArmsRender.config();
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer p = mc.player;
        long now = System.nanoTime();
        float dt = Mth.clamp((now - lastNano) / 1e9f, 0, 0.1f); lastNano = now;
        if (p == null) { eye = -1; return; }
        if (mc.isPaused()) return;
        update(p, mc.getFrameTime(), dt);
    }

    static void update(LocalPlayer p, float pt, float dt) {
        time += dt;
        double mx = p.getX() - p.xo, mz = p.getZ() - p.zo;                        // сдвиг за тик
        float sp = (float) Math.sqrt(mx * mx + mz * mz);
        float yaw = p.getViewYRot(pt) * Mth.DEG_TO_RAD, sn = Mth.sin(yaw), cs = Mth.cos(yaw);
        float f = (float) (-mx * sn + mz * cs), s = (float) (-mx * cs - mz * sn);
        boolean ride = p.isPassenger(), ground = p.onGround() || ride || p.isInWater() || p.onClimbable() || p.getAbilities().flying;
        boolean lying = p.getPose() == Pose.SWIMMING && !p.isInWater() && !ride;
        boolean run = p.isSprinting() && sp > 0.12f && !lying && !ride;
        aim = tacz() ? sAim.to(Tacz.aim(p, pt), 6, 1, dt) : 0; aim = Mth.clamp(aim, 0, 1);
        busy = Mth.clamp(sBusy.to(tacz() && Tacz.busy(p) ? 1 : 0, 3.2f, 1, dt), 0, 1);
        boolean firing = System.currentTimeMillis() - shotAt < 320;

        sprint = clamp1(sSprint.to(run && !firing ? 1 : 0, run ? 2.3f : 3.4f, 0.82f, dt));
        walk = Mth.clamp(sWalk.to(ground && !lying ? Mth.clamp(sp / 0.2f, 0, 1) : 0, 2.6f, 1, dt), 0, 1);
        crouch = sCrouch.to(p.getPose() == Pose.CROUCHING && !lying ? 1 : 0, 2.3f, 0.78f, dt); crouchV = sCrouch.v;
        air = Mth.clamp(sAir.to(ground ? 0 : 1, 2.8f, 0.9f, dt), 0, 1);
        side = sSide.to(Mth.clamp(s / 0.2f, -1, 1), 2.0f, 0.72f, dt); fwd = sFwd.to(Mth.clamp(f / 0.2f, -1, 1), 2.0f, 0.72f, dt);

        // --- прыжок и приземление
        float vy = ground ? 0 : (float) (p.getY() - p.yo);
        fall = sFall.to(Mth.clamp(vy, -0.9f, 0.5f), 2.6f, 0.75f, dt);
        if (!ground) fallMax = Math.min(fallMax, vy);
        else { if (!wasGround) sLand.v += Mth.clamp(-fallMax, 0.1f, 1.0f) * 16; fallMax = 0; }
        wasGround = ground;
        land = sLand.to(0, 2.2f, 0.6f, dt);

        // --- поворот взгляда
        float y = p.getViewYRot(pt), dy = Mth.wrapDegrees(y - lastYaw); lastYaw = y;
        turn = sTurn.to(dt > 1e-4f ? Mth.clamp(dy / dt / 220f, -1, 1) : 0, 1.9f, 0.7f, dt);

        // --- шаги
        float dist = Mth.lerp(pt, p.walkDistO, p.walkDist);
        phase = dist * Mth.PI;

        // --- лечь / встать
        goingDown = lying;
        if (lying && !wasProne || !lying && wasProne) eyeFrom = eye;
        wasProne = lying;
        prone = Mth.clamp(prone + (lying ? dt / DOWN : -dt / UP), 0, 1);
        boolean moving = lying && sp > 0.015f && prone > 0.6f && !firing;
        crawl = Mth.clamp(sCrawl.to(moving ? 1 : 0, moving ? 1.9f : 2.6f, 0.95f, dt), 0, 1);
        if (moving && !wasMoving && crawl < 0.15f) crawlPhase = Mth.HALF_PI * 3;    // первой вперёд идёт левая рука
        wasMoving = moving;
        double ddx = Mth.lerp(pt, p.xo, p.getX()) - lastX, ddz = Mth.lerp(pt, p.zo, p.getZ()) - lastZ;
        lastX += ddx; lastZ += ddz;
        float step = (float) Math.min(0.3, Math.sqrt(ddx * ddx + ddz * ddz));
        if (lying) crawlPhase += (f < -0.005f ? -1 : 1) * step / CRAWL_STRIDE * Mth.TWO_PI;
        if (crawlPhase > 1000) crawlPhase -= Mth.TWO_PI * 150;

        lean = leanIn;
        eye(p, dt);
        dev();
    }
    static final float CRAWL_STRIDE = 1.15f;                                     // блоков на полный гребок двумя руками
    static float clamp1(float v) { return Mth.clamp(v, -0.05f, 1.08f); }

    // ------------------------------------------------------------------ высота глаз
    /** своя высота глаз: присед мягче ванильного рывка, лечь — по ключам (присел → упор → на живот) */
    static void eye(LocalPlayer p, float dt) {
        float t = p.getEyeHeight();
        if (eye < 0 || p.isPassenger() || p.isSleeping() || p.isDeadOrDying()) { eye = t; sEye.set(t); eyeFrom = t; return; }
        if (prone > 0 && prone < 1) {
            float k = goingDown ? prone : 1 - prone;
            // вниз: сел (к 45%), потом корпус вперёд, мягкая посадка; вверх: на колено, потом в рост
            float c = goingDown ? 0.52f * smooth(k / 0.42f) + 0.48f * smooth((k - 0.34f) / 0.56f) : 0.45f * smooth(k / 0.5f) + 0.55f * smooth((k - 0.4f) / 0.6f);
            eye = Mth.lerp(c, eyeFrom, t);
            sEye.set(eye);
        } else eye = sEye.to(t, 2.7f, 0.9f, dt);
    }
    /** поправка к высоте камеры относительно ванильной (Camera.eyeHeight) */
    public static float cameraDy(float vanilla) { return on() && eye > 0 ? eye - vanilla : 0; }
    /** движения сейчас наши: с пушкой в руках — только если включено weaponMotion */
    static boolean on() {
        var p = Minecraft.getInstance().player;
        return ArmsRender.motion && p != null && (ArmsRender.weaponMotion || !gun(p.getMainHandItem()));
    }

    /** не залезть камерой в потолок: вверх от настоящих глаз — только до блока */
    public static double room(net.minecraft.world.entity.Entity e, net.minecraft.world.phys.Vec3 from, float dy) {
        if (dy <= 0.02f) return dy;
        var h = e.level().clip(new net.minecraft.world.level.ClipContext(from, from.add(0, dy + 0.12, 0), net.minecraft.world.level.ClipContext.Block.VISUAL,
                net.minecraft.world.level.ClipContext.Fluid.NONE, e));
        return h.getType() == net.minecraft.world.phys.HitResult.Type.MISS ? dy : Math.max(0, h.getLocation().y - from.y - 0.12);
    }

    // ------------------------------------------------------------------ камера: крен, кивок
    @SubscribeEvent(priority = EventPriority.LOW)
    public static void camera(ViewportEvent.ComputeCameraAngles e) {
        Minecraft mc = Minecraft.getInstance();
        if (!on() || e.getCamera().isDetached() || e.getCamera().getEntity() != mc.player) return;
        float k = ArmsRender.cameraMotion * (1 - 0.75f * aim);
        if (k <= 0) return;
        float s1 = Mth.sin(phase), c2 = Mth.cos(2 * phase);
        float roll = -side * 0.9f * (1 - prone) + sprint * 0.75f * s1, pitch = sprint * 0.35f * c2 + land * 2.6f, yaw = sprint * 0.25f * s1;
        roll += crawl * 1.5f * Mth.sin(crawlPhase); pitch += crawl * 0.7f * Mth.cos(2 * crawlPhase); yaw += crawl * 0.8f * Mth.cos(crawlPhase);
        pitch += Mth.clamp(crouchV, -4, 4) * 0.35f;
        if (prone > 0 && prone < 1) {
            float q = goingDown ? prone : 1 - prone;
            if (goingDown) { pitch += 9f * bump(q, 0.05f, 0.42f, 0.55f, 0.95f); roll += 4.5f * bump(q, 0.1f, 0.45f, 0.5f, 0.95f); pitch += 2.2f * bump(q, 0.80f, 0.88f, 0.88f, 1f); }
            else { pitch += 6f * bump(q, 0f, 0.35f, 0.45f, 0.95f); roll -= 4f * bump(q, 0.05f, 0.4f, 0.5f, 0.95f); }
        }
        e.setRoll(e.getRoll() + roll * k); e.setPitch(e.getPitch() + pitch * k); e.setYaw(e.getYaw() + yaw * k);
    }

    // ------------------------------------------------------------------ разработка: застыть в нужном состоянии
    static void dev() {
        Dev.poll();
        if (Dev.P == null) return;
        sprint = Dev.f("force.sprint", sprint); walk = Dev.f("force.walk", walk); crouch = Dev.f("force.crouch", crouch); prone = Dev.f("force.prone", prone);
        crawl = Dev.f("force.crawl", crawl); air = Dev.f("force.air", air); lean = Dev.f("force.lean", lean); side = Dev.f("force.side", side); fwd = Dev.f("force.fwd", fwd);
        phase = Dev.f("force.phase", phase); crawlPhase = Dev.f("force.crawlPhase", crawlPhase); goingDown = Dev.f("force.down", goingDown ? 1 : 0) > 0.5f;
        land = Dev.f("force.land", land); fall = Dev.f("force.fall", fall); aim = Dev.f("force.aim", aim); crouchV = Dev.f("force.crouchV", crouchV);
    }

    /** предмет в руке — пушка TACZ */
    static boolean gun(ItemStack st) { return ArmsRender.isGun(st); }

    // ---- передаётся рукам на время отрисовки пушки
    /** движение пушки в системе камеры (как она сдвинута от спокойной позы) — чтобы плечи оставались на месте; null — не пушка */
    static Matrix4f gunInv;
}
