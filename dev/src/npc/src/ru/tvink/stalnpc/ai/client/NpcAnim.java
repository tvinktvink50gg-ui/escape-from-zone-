package ru.tvink.stalnpc.ai.client;

import net.minecraft.client.Minecraft;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.ClientPlayerNetworkEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.Event;
import net.minecraftforge.eventbus.api.EventPriority;
import ru.tvink.stalnpc.NpcEntity;
import ru.tvink.stalnpc.TaczBridge;
import ru.tvink.stalnpc.ai.WeaponProfile;
import ru.tvink.stalnpc.ai.ZoneNet;

import java.util.Map;
import java.util.WeakHashMap;
import java.util.concurrent.ConcurrentHashMap;

/** Анимация одного НПС на клиенте: что делает (пришло с сервера, ZoneNet.AnimPkt) + как движется → NpcPose. */
public final class NpcAnim {
    private static final Map<NpcEntity, NpcAnim> ALL = new WeakHashMap<>();
    private static final Map<Integer, ZoneNet.AnimPkt> NET = new ConcurrentHashMap<>();
    public static NpcAnim of(NpcEntity e) { return ALL.computeIfAbsent(e, k -> new NpcAnim()); }
    public static void receive(ZoneNet.AnimPkt k) { NET.put(k.id(), k); }

    public final NpcPose pose = new NpcPose();
    public int gone;                            // deathTime у людей stalface: падают сами
    public int pain;                            // hurtTime (тоже прячет)
    public int fall;                            // deathTime (NpcRenderer прячет его от ванили)
    private float last = Float.NaN, yaw, yawV;
    private int hurt;
    private ItemStack held = ItemStack.EMPTY;

    private static boolean inited;
    /** выстрел НПС (событие TACZ на клиенте) — отдача в руках */
    @SuppressWarnings({"unchecked", "rawtypes"})
    public static void init() {
        if (inited) return;
        inited = true;
        MinecraftForge.EVENT_BUS.addListener((ClientPlayerNetworkEvent.LoggingOut e) -> NET.clear());
        if (!TaczBridge.present()) return;
        try {
            Class c = Class.forName("com.tacz.guns.api.event.common.GunFireEvent");
            var shooter = c.getMethod("getShooter");
            MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, c, (java.util.function.Consumer<Event>) ev -> {
                try { if (shooter.invoke(ev) instanceof NpcEntity n && n.level().isClientSide) of(n).pose.shot(); } catch (Exception ignored) {}
            });
        } catch (Throwable t) { org.slf4j.LoggerFactory.getLogger("stalnpc").warn("отдача НПС недоступна: {}", t.toString()); }
    }

    private final float[] spin = new float[2];
    private float look, lookV;
    /** поворот к углу to: пружина с пределом скорости max, градусов в секунду */
    private void turn(float to, float w, float max, float dt) {
        for (int n = Math.max(1, (int) Math.ceil(dt / .02f)); n > 0; n--) {
            float h = dt / Math.max(1, (int) Math.ceil(dt / .02f)), x = Mth.wrapDegrees(spin[0] - to), q = (spin[1] + w * x) * h, ex = (float) Math.exp(-w * h), v = (spin[1] - w * q) * ex, d = Mth.wrapDegrees((x + q) * ex - x);
            if (Math.abs(d) > max * h) { d = Math.signum(d) * max * h; v = Math.signum(d) * max; }
            spin[0] = Mth.wrapDegrees(spin[0] + d); spin[1] = v;
        }
    }
    private void hold(ItemStack it) {
        NpcPose p = pose;
        if (it != held) {
            held = it;
            p.gun = TaczBridge.isGun(it); p.item = !it.isEmpty() && !p.gun;
            WeaponProfile w = WeaponProfile.of(it);
            p.pistol = p.gun && w == WeaponProfile.PISTOL;
            p.longGun = w == WeaponProfile.SNIPER || w == WeaponProfile.SHOTGUN || w == WeaponProfile.LMG;
            String id = it.getTag() == null ? "" : it.getTag().getString("GunId");
            p.gunId = id;
            p.shells = w == WeaponProfile.SHOTGUN && !has(id, "saiga", "aa12", "usas", "db_");
            p.pump = p.shells && !has(id, "m1014", "ithaca_auto");
            p.bolt = w == WeaponProfile.SNIPER && has(id, "awp", "l96", "m700", "kar98", "mosin", "m24", "sv98", "sv_98", "m95");
            p.support = switch (w) { case SMG -> 6f; case LMG, SNIPER -> 9f; case SHOTGUN -> 8.5f; default -> 8f; };
        }
    }
    // ---- блоки вокруг: раз в тик лучами от оси тела (она всегда в свободном месте)
    private int sawTick = -1; private float gxV, gzV, tx, tz; float shX, shZ; private float fallTurn = Float.NaN;
    private static boolean hits(NpcEntity e, Vec3 a, Vec3 b) { return cut(e, a, b) < 1; }
    /** какая доля отрезка свободна */
    private static float cut(NpcEntity e, Vec3 a, Vec3 b) {
        var h = e.level().clip(new net.minecraft.world.level.ClipContext(a, b, net.minecraft.world.level.ClipContext.Block.COLLIDER, net.minecraft.world.level.ClipContext.Fluid.NONE, e));
        return h.getType() == net.minecraft.world.phys.HitResult.Type.MISS ? 1 : (float) (h.getLocation().distanceTo(a) / Math.max(1e-4, a.distanceTo(b)));
    }
    /** точка модели (пиксели) → мир */
    private Vec3 world(NpcEntity e, org.joml.Vector3f p) { return world(e, p, shX, shZ); }
    private Vec3 world(NpcEntity e, org.joml.Vector3f p, float shX, float shZ) {
        float k = .9375f / 16 * NpcBody.size(e), s = Mth.sin(yaw * Mth.DEG_TO_RAD), c = Mth.cos(yaw * Mth.DEG_TO_RAD), l = p.x * k, f = -p.z * k;
        return new Vec3(e.getX() + shX + c * l - s * f, e.getY() + (24 - p.y) * k, e.getZ() + shZ + s * l + c * f);
    }
    /** на сколько блоков ствол вошёл бы в стену (модель уже сдвинута на tx, tz) */
    private float into(NpcEntity e, org.joml.Vector3f m, org.joml.Vector3f r) {
        Vec3 mz = world(e, m, tx, tz), gr = world(e, r, tx, tz); float len = (float) gr.distanceTo(mz);
        return cut(e, new Vec3(e.getX(), gr.y, e.getZ()), gr) < 1 ? len : (1 - cut(e, gr, mz)) * len;
    }
    private void look(NpcEntity e, NpcPose p) {
        if (e.tickCount == sawTick) return; sawTick = e.tickCount;
        if (distSqr(e) > 40 * 40) { p.wall = p.squeeze = tx = tz = 0; return; }
        // корпус с руками шире хитбокса: у стены отодвинуть модель, но не в другую стену
        float[] d = {.57f, .57f, .57f, .57f};
        for (int i = 0; i < 4; i++) for (float y : new float[] { .45f, 1.25f }) { Vec3 a = e.position().add(0, y, 0); d[i] = Math.min(d[i], .57f * cut(e, a, a.add(i == 0 ? .57 : i == 1 ? -.57 : 0, 0, i == 2 ? .57 : i == 3 ? -.57 : 0))); }
        tx = Mth.clamp(d[0] - d[1], -.27f, .27f); tz = Mth.clamp(d[2] - d[3], -.27f, .27f);
        if (!p.gun) { p.wall = p.squeeze = 0; return; }
        GunShape g = GunShape.of(p.gunId, p.pistol, p.longGun); org.joml.Vector3f m = p.freeM.transformPosition(new org.joml.Vector3f(0, -1, g.z0 - 1)), r = p.freeM.transformPosition(new org.joml.Vector3f(0, -1, 0));
        float in = into(e, m, r), len = p.freeM.transformDirection(new org.joml.Vector3f(0, 0, g.z0 - 1)).length() * .9375f / 16;
        if (in > .04f && p.state == NpcPose.AIM) {                              // из-за угла: глазам видно, а ствол (он правее) упёрся бы в угол — сместиться так, чтобы и ствол вышел
            float ox = tx, oz = tz, s = Mth.sin(yaw * Mth.DEG_TO_RAD), c = Mth.cos(yaw * Mth.DEG_TO_RAD), best = in, bx = tx, bz = tz;
            for (float k : new float[] { .14f, .26f, .38f, -.14f, -.26f }) {
                float nx = c * k, nz = s * k; Vec3 a = e.position().add(0, 1, 0); if (cut(e, a, a.add(nx + Math.signum(nx) * .24, 0, nz + Math.signum(nz) * .24)) < 1) continue;
                tx = nx; tz = nz; float q = into(e, m, r); if (q < best - .05f) { best = q; bx = nx; bz = nz; if (q < .04f) break; }
            }
            tx = bx; tz = bz; in = best;
        }
        boolean fires = p.state == NpcPose.AIM && p.shT < 1.2f;
        p.squeeze = p.state == NpcPose.AIM ? Mth.clamp(in / .2f, 0, 1) : 0;
        p.wall = in < .04f ? 0 : fires ? Mth.clamp((in - .45f) / .3f, 0, .5f) : Mth.clamp((in - (p.state == NpcPose.AIM ? .12f : .02f)) / .22f, 0, 1);
        if (p.wall > 0) { Vec3 up = new Vec3(e.getX(), e.getY() + 1, e.getZ()); p.wallDown = hits(e, up, up.add(0, .15 + len + .1, 0)); }
    }
    /** куда упасть: на спину, а если там стена — повернуться туда, где есть место */
    private float fallTo(NpcEntity e) {
        float best = 0, room = -1;
        for (int a : new int[] { 0, 35, -35, 70, -70, 105, -105, 140, -140, 180 }) {
            float y = (yaw + a) * Mth.DEG_TO_RAD, f = 1; Vec3 back = new Vec3(Mth.sin(y), 0, -Mth.cos(y)), side = new Vec3(back.z, 0, -back.x).scale(.33);
            for (int s = -1; s < 2; s++) { Vec3 o = e.position().add(0, .25, 0), t = o.add(back.scale(1.95)).add(side.scale(s)); f = Math.min(f, cut(e, o, t)); Vec3 q = o.add(back.scale(-.75)).add(side.scale(s)); f = Math.min(f, .55f + .45f * cut(e, o, q)); }
            if (f > room + .02f) { room = f; best = a; } if (f >= 1) break;
        }
        return best;
    }
    /** сдвиг модели от стен, блоков */
    public Vec3 shift() { return new Vec3(shX, 0, shZ); }

    /** тело, которое не видели живым: сразу лежит */
    void lie(float y, int seed) { yaw = y; pose.seed = seed; }
    float yaw() { return yaw; }

    /** посчитать позу на этот кадр; возвращает поворот корпуса, градусы */
    public float prepare(NpcEntity e, float bodyYaw, float partial) {
        float age = e.tickCount + partial, dt = Float.isNaN(last) ? 5 : (age - last) / 20f;
        if (dt < 0) dt = 0;
        if (gone > 0 && fall == 0) { last = age; if (NpcBody.human(e)) p0(e, partial); return yaw; }                            // упал — поза застывает
        if (fall > 0) {                                                       // убит: обмяк и падает (NpcRenderer.setupRotations кладёт тело)
            last = age; if (fall > 20) hold(e.getMainHandItem());
            pose.dead = (fall + partial - 1) / 20f; pose.speed = 0; pose.turn = 0; pose.crouch = false; pose.flags = 0; pose.state = NpcPose.RELAX;
            pose.wall = pose.squeeze = 0; pose.update(dt);
            if (Float.isNaN(fallTurn)) fallTurn = fallTo(e);
            float ft = Mth.clamp((fall + partial - 1) / 11f, 0, 1); return yaw + fallTurn * ft * ft * (3 - 2 * ft);
        }
        pose.dead = -1; pose.idle = true; fallTurn = Float.NaN;
        last = age;
        NpcPose p = pose;
        ZoneNet.AnimPkt k = NET.get(e.getId());
        p.state = e.isPassenger() ? NpcPose.SIT : k == null ? NpcPose.RELAX : k.state();
        p.flags = k == null ? 0 : k.flags();
        p.reloadLen = k == null || k.len() <= 0 ? 2.5f : k.len() / 20f;
        p.crouch = e.getPose() == Pose.CROUCHING;
        p.seed = e.getId(); p.human(NpcBody.human(e)); p.air = !e.onGround() && !e.isInWater() && !e.isPassenger() && !e.isNoAi(); p.vy = (float) (e.getY() - e.yo);
        ItemStack it = e.getMainHandItem();
        hold(it);
        // куда смотрит: при прицеливании — точно в цель, иначе — куда повёрнута голова
        float hy = Mth.rotLerp(partial, e.yHeadRotO, e.yHeadRot), hp = Mth.lerp(partial, e.xRotO, e.getXRot());
        boolean aims = p.state == NpcPose.AIM || p.state == NpcPose.THROW;
        if (p.state == NpcPose.AIM && k.target() >= 0) {
            Entity t = e.level().getEntity(k.target());
            if (t instanceof LivingEntity le && le.isAlive()) {
                Vec3 d = le.getEyePosition(partial).subtract(0, 0.3, 0).subtract(e.getEyePosition(partial));
                hy = (float) Math.toDegrees(Math.atan2(-d.x, d.z)); hp = (float) -Math.toDegrees(Math.atan2(d.y, d.horizontalDistance()));
            }
        }
        // взгляд переходит на новую цель не мгновенно; корпус — следом
        if (dt > 1) { look = hy; lookV = 0; }
        else { spin[0] = look; spin[1] = lookV; turn(hy, aims ? 30 : 24, 820, dt); look = spin[0]; lookV = spin[1]; }
        hy = look;
        float was = yaw;
        float want = aims || p.state == NpcPose.RELOAD ? hy : bodyYaw;
        // поворот корпуса — с разгоном и торможением
        if (dt > 1) { yaw = want; yawV = 0; }
        else { spin[0] = yaw; spin[1] = yawV; turn(want, aims ? 22 : 20, 560, dt); yaw = spin[0]; yawV = spin[1]; }
        float rel = Mth.wrapDegrees(hy - yaw);
        if (Math.abs(rel) > 72) { yaw = hy - Math.signum(rel) * 72; rel = Math.signum(rel) * 72; }
        yaw = Mth.wrapDegrees(yaw);
        p.turn = dt > 1 ? 0 : Mth.wrapDegrees(yaw - was) * Mth.DEG_TO_RAD;
        p.headYaw = rel * Mth.DEG_TO_RAD; p.headPitch = Mth.clamp(hp, -70, 70) * Mth.DEG_TO_RAD;
        double dx = e.getX() - e.xo, dz = e.getZ() - e.zo;
        p.speed = e.isPassenger() ? 0 : (float) Math.min(0.5, Math.sqrt(dx * dx + dz * dz));
        if (p.speed > 0.01f) p.moveYaw = Mth.wrapDegrees((float) Math.toDegrees(Math.atan2(-dx, dz)) - yaw) * Mth.DEG_TO_RAD;
        p.attack = p.gun ? 0 : e.getAttackAnim(partial);
        if (pain > hurt) p.hit();
        hurt = pain;
        look(e, p);
        if (dt > 1) { shX = tx; shZ = tz; gxV = gzV = 0; }
        else { float w = 11, ex = (float) Math.exp(-w * dt), x = shX - tx, q = (gxV + w * x) * dt; gxV = (gxV - w * q) * ex; shX = tx + (x + q) * ex; x = shZ - tz; q = (gzV + w * x) * dt; gzV = (gzV - w * q) * ex; shZ = tz + (x + q) * ex; }
        p.update(dt);
        if (METER && dt > 0) meter(e, p);
        return yaw;
    }
    /** -Dstalnpc.clip=true: раз в 10 с в журнал — как глубоко и как часто ствол оказывается в блоках */
    private static final boolean METER = Boolean.getBoolean("stalnpc.clip"); private static final java.util.TreeMap<String, float[]> SUM = new java.util.TreeMap<>(); private static long told;
    private void meter(NpcEntity e, NpcPose p) {
        if (!p.gun || distSqr(e) > 1600) return; GunShape g = GunShape.of(p.gunId, p.pistol, p.longGun); Vec3 a = world(e, p.gunM.transformPosition(new org.joml.Vector3f(0, -1, 0))), m = world(e, p.gunM.transformPosition(new org.joml.Vector3f(0, -1, g.z0))), c = new Vec3(e.getX(), a.y, e.getZ());
        if (e.level().getBlockState(net.minecraft.core.BlockPos.containing(e.getX(), a.y, e.getZ())).isSuffocating(e.level(), e.blockPosition())) return;
        float len = (float) a.distanceTo(m), in = cut(e, c, a) < 1 ? len : (1 - cut(e, a, m)) * len; float[] q = SUM.computeIfAbsent(p.state + (p.shT < .5f ? " стреляет" : ""), k -> new float[4]); q[0]++; if (in > .06f) { q[1]++; q[2] += in; q[3] = Math.max(q[3], in); }
        if (System.currentTimeMillis() - told > 10000) { told = System.currentTimeMillis(); StringBuilder b = new StringBuilder(); SUM.forEach((k, v) -> b.append(String.format(" | %s: %.1f%% кадров, ср %.2f, макс %.2f", k, 100 * v[1] / v[0], v[1] > 0 ? v[2] / v[1] : 0, v[3]))); ru.tvink.stalnpc.ai.Log.info("[СТЕНЫ]" + b); SUM.clear(); }
    }

    private void p0(NpcEntity e, float partial) { pose.human(true); pose.die((gone - 1 + partial) / 20f, e.getUUID().hashCode() & 0x7FFFFFFF); }
    private static boolean has(String id, String... k) { for (String s : k) if (id.contains(s)) return true; return false; }

    static double distSqr(Entity e) {
        var cam = Minecraft.getInstance().gameRenderer.getMainCamera();
        return cam == null || !cam.isInitialized() ? 0 : e.distanceToSqr(cam.getPosition());
    }
}
