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
            pose.update(dt);
            return yaw;
        }
        pose.dead = -1; pose.idle = true;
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
        p.update(dt);
        return yaw;
    }

    private void p0(NpcEntity e, float partial) { pose.human(true); pose.die((gone - 1 + partial) / 20f, e.getUUID().hashCode() & 0x7FFFFFFF); }
    private static boolean has(String id, String... k) { for (String s : k) if (id.contains(s)) return true; return false; }

    static double distSqr(Entity e) {
        var cam = Minecraft.getInstance().gameRenderer.getMainCamera();
        return cam == null || !cam.isInitialized() ? 0 : e.distanceToSqr(cam.getPosition());
    }
}
